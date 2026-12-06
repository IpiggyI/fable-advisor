#!/usr/bin/env python3
"""Regression tests for hooks/session-start.py (process-boundary behavior)."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time


PLUGIN_ROOT = Path(__file__).resolve().parents[1] / "plugin"
HOOK_PATH = Path("hooks/session-start.py")
CARD_PATH = Path("skills/orchestration/delegation-card.md")
STARTUP = b'{"hook_event_name":"SessionStart","source":"startup"}'


def run_hook(payload=STARTUP, entrypoint="cli", plugin_root=PLUGIN_ROOT, extra_env=None, cwd=None):
    env = os.environ.copy()
    env.update(extra_env or {})
    if entrypoint is None:
        env.pop("CLAUDE_CODE_ENTRYPOINT", None)
    else:
        env["CLAUDE_CODE_ENTRYPOINT"] = entrypoint
    with tempfile.TemporaryDirectory() as tmp:
        return subprocess.run(
            [sys.executable, str(plugin_root / HOOK_PATH)],
            input=payload,
            capture_output=True,
            env={**env, "HOME": tmp, "USERPROFILE": tmp},
            cwd=tmp if cwd is None else cwd,
        )


def assert_injected(result, plugin_root=PLUGIN_ROOT, stderr=b""):
    assert result.returncode == 0, (result.returncode, result.stderr)
    assert result.stderr == stderr, result.stderr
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


def write_file(path, mtime, content=b""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    os.utime(path, (mtime, mtime))
    return path


def case_prunes_payload_cwd():
    now = time.time()
    old = now - 7 * 86400 - 60
    fresh = now - 7 * 86400 + 60
    spec = b'{ "title": "pending" }\n'
    digest = hashlib.sha256(spec).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "项目" / ".fable-advisor"
        kept = [
            write_file(root / "pending/spec.json", old, spec),
            write_file(root / "receipts" / (digest + ".json"), old),
            write_file(root / "receipts" / (digest + ".verification-12.log"), old),
            write_file(root / "receipts/fresh.json", fresh),
            write_file(root / "running/fresh.json", fresh),
            write_file(root / "handoff/old.json", old),
            write_file(root / "worktrees/old/file", old),
            write_file(root / "other/old.json", old),
            write_file(root / "old.json", old),
        ]
        expired = [
            write_file(root / "receipts/expired.json", old),
            write_file(root / "receipts" / (digest + ".verification-copy.log"), old),
            write_file(root / "running/expired.json", old),
            write_file(root / "batches/expired.json", old),
        ]

        batches = root / "batches"
        for name in ("expired", "fresh-file", "fresh-directory", "fresh-top"):
            batch = batches / name
            child = write_file(batch / "nested/file", fresh if name == "fresh-file" else old)
            nested_mtime = fresh if name == "fresh-directory" else old
            os.utime(child.parent, (nested_mtime, nested_mtime))
            batch_mtime = fresh if name == "fresh-top" else old
            os.utime(batch, (batch_mtime, batch_mtime))
            (expired if name == "expired" else kept).append(batch)

        payload = json.dumps({"cwd": str(root.parent)}, ensure_ascii=False).encode("utf-8")
        assert_injected(run_hook(payload))
        assert all(path.exists() for path in kept), [path for path in kept if not path.exists()]
        assert all(not path.exists() for path in expired), [path for path in expired if path.exists()]


def case_prunes_sdk_with_process_cwd():
    with tempfile.TemporaryDirectory() as tmp:
        marker = write_file(Path(tmp) / ".fable-advisor/running/expired.json",
                            time.time() - 8 * 86400)
        result = run_hook(entrypoint="sdk-ts", cwd=tmp)
        assert result.returncode == 0, (result.returncode, result.stderr)
        assert json.loads(result.stdout) == {}, result.stdout
        assert result.stderr == b"", result.stderr
        assert not marker.exists(), marker


def case_prune_failure_keeps_card():
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp) / "项目"
        write_file(cwd / ".fable-advisor/receipts", time.time())
        result = run_hook(cwd=cwd)
        lines = result.stderr.decode("ascii").splitlines()
        assert len(lines) == 1, result.stderr
        assert lines[0].startswith("fable-advisor SessionStart prune skipped: "), result.stderr
        assert_injected(result, stderr=result.stderr)


def case_prune_does_not_follow_cleanup_links():
    old = time.time() - 8 * 86400
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / ".fable-advisor"
        kept = write_file(root / "handoff/expired.json", old)
        (root / "running").symlink_to(kept.parent, target_is_directory=True)
        batch = root / "batches/expired"
        batch.mkdir(parents=True)
        link = batch / "handoff"
        link.symlink_to(kept.parent, target_is_directory=True)
        os.utime(link, (old, old), follow_symlinks=False)
        os.utime(batch, (old, old))
        assert_injected(run_hook(cwd=tmp))
        assert kept.is_file(), kept
        assert not batch.exists(), batch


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
    ("pruning uses payload cwd and honors age, pending specs, and directory scope", case_prunes_payload_cwd),
    ("SDK entrypoints prune using the process cwd when cwd is absent", case_prunes_sdk_with_process_cwd),
    ("a prune failure emits one ASCII diagnostic and keeps the card", case_prune_failure_keeps_card),
    ("card stays within 3000 characters", case_card_length),
    ("report preamble path is absolute and exists", case_report_preamble_path),
    ("card route matches the default dial in the profile", case_card_route_matches_profile),
]
# Creating symlinks can require privileges on Windows.
if os.name != "nt":
    CASES.append(("pruning does not follow links outside the cleanup directories",
                  case_prune_does_not_follow_cleanup_links))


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
