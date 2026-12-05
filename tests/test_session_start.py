#!/usr/bin/env python3
"""Regression tests for hooks/session-start.py (process-boundary behavior)."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


PLUGIN_ROOT = Path(__file__).resolve().parents[1] / "plugin"
HOOK_PATH = Path("hooks/session-start.py")
CARD_PATH = Path("skills/orchestration/delegation-card.md")
STARTUP = b'{"hook_event_name":"SessionStart","source":"startup"}'


def run_hook(payload=STARTUP, entrypoint="cli", plugin_root=PLUGIN_ROOT, extra_env=None):
    env = os.environ.copy()
    env.update(extra_env or {})
    if entrypoint is None:
        env.pop("CLAUDE_CODE_ENTRYPOINT", None)
    else:
        env["CLAUDE_CODE_ENTRYPOINT"] = entrypoint
    return subprocess.run(
        [sys.executable, str(plugin_root / HOOK_PATH)],
        input=payload,
        capture_output=True,
        env=env,
    )


def assert_injected(result, plugin_root=PLUGIN_ROOT):
    assert result.returncode == 0, (result.returncode, result.stderr)
    assert result.stderr == b"", result.stderr
    output = json.loads(result.stdout.decode("ascii"))
    card = (plugin_root / CARD_PATH).read_text(encoding="utf-8")
    expected = card.replace("{plugin_root}", plugin_root.resolve().as_posix())
    assert output == {"hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": expected,
    }}, "expected the full delegation card in SessionStart output"
    return output["hookSpecificOutput"]["additionalContext"]


def assert_fail_open(result, diagnostic):
    assert result.returncode == 0, (result.returncode, result.stderr)
    assert json.loads(result.stdout) == {}, result.stdout
    lines = result.stderr.splitlines()
    assert len(lines) == 1 and diagnostic in lines[0], result.stderr


def case_injects_for_interactive_entrypoints():
    for entrypoint in (None, "", "cli", "IDE", "desktop", "sdk"):
        assert_injected(run_hook(entrypoint=entrypoint))


def case_utf8_stdin_under_gbk_locale():
    payload = json.dumps({"cwd": '中"x', "source": "startup"}, ensure_ascii=False)
    with tempfile.TemporaryDirectory() as tmp:
        plugin_root = Path(tmp) / "插件 𠮷"
        shutil.copytree(PLUGIN_ROOT, plugin_root)
        result = run_hook(payload.encode("utf-8"), plugin_root=plugin_root, extra_env={
            "CLAUDE_PLUGIN_ROOT": str(PLUGIN_ROOT),
            "PYTHONIOENCODING": "gbk:surrogateescape",
        })
        assert_injected(result, plugin_root)


def case_invalid_input():
    assert_fail_open(run_hook(b"not json"), b"JSONDecodeError")
    assert_fail_open(run_hook(b'"\xff"'), b"UnicodeDecodeError")


def case_missing_card():
    with tempfile.TemporaryDirectory() as tmp:
        plugin_root = Path(tmp) / "plugin"
        shutil.copytree(PLUGIN_ROOT, plugin_root)
        (plugin_root / CARD_PATH).unlink()
        assert_fail_open(run_hook(plugin_root=plugin_root), b"FileNotFoundError")


def case_skips_sdk_entrypoints():
    for entrypoint in ("sdk-cli", "sdk-ts", "sdk-other"):
        result = run_hook(entrypoint=entrypoint)
        assert result.returncode == 0, (entrypoint, result.returncode, result.stderr)
        assert json.loads(result.stdout) == {}, (entrypoint, result.stdout)
        assert result.stderr == b"", (entrypoint, result.stderr)


def case_card_length():
    length = len((PLUGIN_ROOT / CARD_PATH).read_text(encoding="utf-8"))
    assert length <= 3000, "delegation card has %d characters (limit: 3000)" % length


def case_report_preamble_path():
    context = assert_injected(run_hook())
    match = re.search(r"`Read ([^`]+/lane-preamble-report\.md) first\b", context)
    assert match, "missing lane-preamble-report.md instruction in hook output"
    path = Path(match.group(1))
    assert path.is_absolute() and path.is_file(), path


def case_card_route_matches_profile():
    profile = (PLUGIN_ROOT / "skills/orchestration/routing-profile.md").read_text(encoding="utf-8")
    _, heading, section = profile.partition("\n## Claude Code candidates\n")
    assert heading, "missing Claude Code candidates section"
    table = section.split("\n## ", 1)[0]
    row = re.search(r"^\|\s*explorer\s*\|([^|]+)\|", table, re.MULTILINE)
    assert row, "missing Claude Code explorer row"
    first_candidate = row.group(1).split("›", 1)[0].strip()
    candidate = re.fullmatch(r"([\w.-]+)\[([^\]]+)\]", first_candidate)
    assert candidate, "missing dial in first candidate: %r" % first_candidate
    model, efforts = candidate.groups()
    defaults = [effort.strip()[:-1] for effort in efforts.split(",") if effort.strip().endswith("*")]
    assert len(defaults) == 1, "expected one starred effort in %r" % first_candidate
    expected = "%s[%s]" % (model, defaults[0])
    card = (PLUGIN_ROOT / CARD_PATH).read_text(encoding="utf-8")
    route = re.search(r"`Route: role=explorer tier=mainstay dial=([^`]+)`", card)
    assert route, "missing mainstay explorer route in delegation card"
    assert route.group(1) == expected, "card dial %s differs from profile default %s" % (
        route.group(1), expected,
    )


CASES = [
    ("interactive entrypoints inject the full card", case_injects_for_interactive_entrypoints),
    ("UTF-8 stdin under a GBK locale yields ASCII JSON", case_utf8_stdin_under_gbk_locale),
    ("invalid input fails open with a diagnostic", case_invalid_input),
    ("missing card fails open with a diagnostic", case_missing_card),
    ("SDK entrypoints skip injection", case_skips_sdk_entrypoints),
    ("card stays within 3000 characters", case_card_length),
    ("report preamble path is absolute and exists", case_report_preamble_path),
    ("card route matches the default dial in the profile", case_card_route_matches_profile),
]


def main():
    passed = 0
    failed = 0
    for desc, fn in CASES:
        try:
            fn()
            print("PASS  %s" % desc)
            passed += 1
        except AssertionError as e:
            print("FAIL  %s — %s" % (desc, e))
            failed += 1
        except Exception as e:
            print("FAIL  %s — unexpected %s: %s" % (desc, type(e).__name__, e))
            failed += 1
    total = passed + failed
    print("%d/%d passed, %d failed" % (passed, total, failed))
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
