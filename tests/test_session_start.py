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


def run_hook(payload=STARTUP, entrypoint="cli", plugin_root=PLUGIN_ROOT, extra_env=None, cwd=None, home=None):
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
            env={**env, "HOME": home or tmp, "USERPROFILE": home or tmp},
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
    old = now - 30 * 86400 - 60
    fresh = now - 30 * 86400 + 60
    spec = b'{ "title": "pending" }\n'
    digest = hashlib.sha256(spec).hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "项目" / ".fable-advisor"
        kept = [
            write_file(root / "batches/expired.json", old),
            write_file(root / "pending/spec.json", old, spec),
            write_file(root / "receipts" / (digest + ".json"), old),
            write_file(root / "receipts" / (digest + ".verification-12.log"), old),
            write_file(root / "receipts/fresh.json", fresh),
            write_file(root / "running/fresh.json", fresh),
            write_file(root / "notes/old.json", old),
            write_file(root / "worktrees/old/file", old),
            write_file(root / "other/old.json", old),
            write_file(root / "old.json", old),
        ]
        expired = [
            write_file(root / "receipts/expired.json", old),
            write_file(root / "receipts" / (digest + ".verification-copy.log"), old),
            write_file(root / "running/expired.json", old),
        ]

        payload = json.dumps({"cwd": str(root.parent)}, ensure_ascii=False).encode("utf-8")
        assert_injected(run_hook(payload))
        assert all(path.exists() for path in kept), [path for path in kept if not path.exists()]
        assert all(not path.exists() for path in expired), [path for path in expired if path.exists()]


def case_prunes_sdk_with_process_cwd():
    with tempfile.TemporaryDirectory() as tmp:
        marker = write_file(Path(tmp) / ".fable-advisor/running/expired.json",
                            time.time() - 31 * 86400)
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
    old = time.time() - 31 * 86400
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / ".fable-advisor"
        kept = write_file(root / "notes/expired.json", old)
        (root / "running").symlink_to(kept.parent, target_is_directory=True)
        (root / "reminded").symlink_to(kept.parent, target_is_directory=True)
        assert_injected(run_hook(cwd=tmp, home=tmp))
        assert kept.is_file(), kept


def case_prunes_reminders():
    now = time.time()
    with tempfile.TemporaryDirectory() as home:
        root = Path(home) / ".fable-advisor/reminded"
        old = write_file(root / "session-output.json", now - 31 * 86400)
        fresh = write_file(root / "session-receipt-fresh", now - 29 * 86400)
        assert_injected(run_hook(home=home))
        assert not old.exists() and fresh.exists()


def case_card_names_what_exists():
    context = assert_injected(run_hook())
    agents = set(re.findall(r"`fable-advisor:([\w-]+)`", context)) - {"orchestration"}
    assert agents == {"worker"}, agents
    assert (PLUGIN_ROOT / "agents/worker.md").is_file(), "missing agents/worker.md"
    command, = re.findall(r'^`node "([^"]+)" (--scene .+)`$', context, re.M)
    assert Path(command[0]).is_file(), command
    usage = subprocess.run(["node", command[0], "--help"], capture_output=True, text=True, timeout=10).stdout
    for option in set(re.findall(r"--[a-z-]+", context)):
        assert option in usage, "%s is not in dispatch.mjs --help" % option


CASES = [
    ("home reminder markers expire after 30 days without project state", case_prunes_reminders),
    ("interactive entrypoints inject the full card", case_injects_for_interactive_entrypoints),
    ("UTF-8 stdin under a GBK locale yields ASCII JSON", case_utf8_stdin_under_gbk_locale),
    ("invalid input fails open with a diagnostic", case_invalid_input),
    ("missing card fails open with a diagnostic", case_missing_card),
    ("SDK entrypoints skip injection", case_skips_sdk_entrypoints),
    ("pruning uses payload cwd and honors age, pending specs, and directory scope", case_prunes_payload_cwd),
    ("SDK entrypoints prune using the process cwd when cwd is absent", case_prunes_sdk_with_process_cwd),
    ("a prune failure emits one ASCII diagnostic and keeps the card", case_prune_failure_keeps_card),
    ("the card's agent, command and options exist", case_card_names_what_exists),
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
