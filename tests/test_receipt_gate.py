#!/usr/bin/env python3
"""Regression tests for hooks/receipt-gate.py (process-boundary behavior)."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(REPO_ROOT, "plugin", "hooks", "receipt-gate.py")


def run_hook(cwd, stdin_payload, extra_env=None):
    """Run receipt-gate.py with the given stdin (str or dict). Returns CompletedProcess."""
    if isinstance(stdin_payload, dict):
        stdin_text = json.dumps(stdin_payload)
    else:
        stdin_text = stdin_payload
    env = os.environ.copy()
    env.update(extra_env or {})
    with tempfile.TemporaryDirectory() as home:
        return subprocess.run(
            [sys.executable, HOOK],
            input=stdin_text,
            capture_output=True,
            encoding="utf-8",
            env={**env, "HOME": home, "USERPROFILE": home},
            cwd=cwd,
        )


def write_pending_spec(tmpdir, name, content):
    pending_dir = os.path.join(tmpdir, ".fable-advisor", "pending")
    os.makedirs(pending_dir, exist_ok=True)
    path = os.path.join(pending_dir, name)
    data = content if isinstance(content, bytes) else content.encode("utf-8")
    with open(path, "wb") as f:
        f.write(data)
    return path, data


def write_receipt(tmpdir, spec_bytes, receipt_obj):
    digest = hashlib.sha256(spec_bytes).hexdigest()
    receipts_dir = os.path.join(tmpdir, ".fable-advisor", "receipts")
    os.makedirs(receipts_dir, exist_ok=True)
    path = os.path.join(receipts_dir, digest + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(receipt_obj, f)
    return path


def write_running_marker(tmpdir, spec_bytes, age_sec=0):
    digest = hashlib.sha256(spec_bytes).hexdigest()
    running_dir = os.path.join(tmpdir, ".fable-advisor", "running")
    os.makedirs(running_dir, exist_ok=True)
    path = os.path.join(running_dir, digest + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"runner": "codex", "pid": 1}, f)
    stamp = time.time() - age_sec
    os.utime(path, (stamp, stamp))
    return path


def case_1_no_pending_dir():
    """pending dir missing, stop_hook_active absent → exit 0"""
    with tempfile.TemporaryDirectory() as tmp:
        r = run_hook(tmp, {"cwd": tmp})
        assert r.returncode == 0, "expected exit 0, got %s stderr=%r" % (
            r.returncode,
            r.stderr,
        )


def case_2_complete_receipt():
    """pending spec with complete receipt, stop_hook_active absent → exit 0"""
    with tempfile.TemporaryDirectory() as tmp:
        _, spec_bytes = write_pending_spec(tmp, "job.json", b'{"task":"x"}')
        write_receipt(tmp, spec_bytes, {"error_class": "complete"})
        r = run_hook(tmp, {"cwd": tmp})
        assert r.returncode == 0, "expected exit 0, got %s stderr=%r" % (
            r.returncode,
            r.stderr,
        )


def case_3_no_receipt_blocks():
    """pending spec without receipt, stop_hook_active absent → exit 2, stderr names spec"""
    with tempfile.TemporaryDirectory(prefix="receipt gate ") as tmp:
        write_pending_spec(tmp, "orphan.json", b'{"task":"orphan"}')
        r = run_hook(REPO_ROOT, {"cwd": tmp}, {"CLAUDE_PLUGIN_ROOT": "wrong root"})
        assert r.returncode == 2, "expected exit 2, got %s" % r.returncode
        assert r.stderr, "expected non-empty stderr"
        assert "orphan.json" in r.stderr, "stderr should name the spec: %r" % r.stderr
        runner = os.path.join(REPO_ROOT, "plugin", "scripts", "run-codex.mjs").replace("\\", "\\\\")
        cwd = tmp.replace("\\", "\\\\")
        assert r.stderr.split("`")[1::2] == [
            'node "%s" --spec .fable-advisor/pending/orphan.json --cwd "%s"' % (runner, cwd)
        ], r.stderr
        assert (
            "If you finish the contract yourself, delete the pending spec file, tell the user, "
            "and run the contract's Verification yourself."
        ) in r.stderr, r.stderr


def case_4_false_still_blocks():
    """pending spec without receipt, stop_hook_active false → exit 2, stderr non-empty"""
    with tempfile.TemporaryDirectory() as tmp:
        write_pending_spec(tmp, "still.json", b'{"task":"still"}')
        r = run_hook(tmp, {"cwd": tmp, "stop_hook_active": False})
        assert r.returncode == 2, "expected exit 2, got %s" % r.returncode
        assert r.stderr, "expected non-empty stderr"


def case_5_active_bypasses():
    """pending spec without receipt, stop_hook_active true → exit 0"""
    with tempfile.TemporaryDirectory() as tmp:
        write_pending_spec(tmp, "active.json", b'{"task":"active"}')
        r = run_hook(tmp, {"cwd": tmp, "stop_hook_active": True})
        assert r.returncode == 0, "expected exit 0 when stop_hook_active, got %s stderr=%r" % (
            r.returncode,
            r.stderr,
        )


def case_6_timeout_receipt_blocks():
    """pending spec with timeout receipt, stop_hook_active false → exit 2, stderr has timeout"""
    with tempfile.TemporaryDirectory() as tmp:
        _, spec_bytes = write_pending_spec(tmp, "slow.json", b'{"task":"slow"}')
        write_receipt(tmp, spec_bytes, {"error_class": "timeout"})
        r = run_hook(tmp, {"cwd": tmp, "stop_hook_active": False})
        assert r.returncode == 2, "expected exit 2, got %s" % r.returncode
        assert r.stderr, "expected non-empty stderr"
        assert "timeout" in r.stderr, "stderr should mention timeout: %r" % r.stderr


def case_7_invalid_json_fail_open():
    """invalid stdin JSON → exit 0 (fail-open)"""
    with tempfile.TemporaryDirectory() as tmp:
        r = run_hook(tmp, "not json")
        assert r.returncode == 0, "expected exit 0 on bad JSON, got %s stderr=%r" % (
            r.returncode,
            r.stderr,
        )


def case_8_report_pending_blocks():
    """Report pending specs require a complete receipt."""
    for error_class in (None, "unexpected_diff"):
        with tempfile.TemporaryDirectory() as tmp:
            _, spec_bytes = write_pending_spec(tmp, "report.json", b'{"mode":"report"}')
            if error_class is not None:
                write_receipt(tmp, spec_bytes, {"mode": "report", "error_class": error_class})
            r = run_hook(tmp, {"cwd": tmp})
            assert r.returncode == 2, r.stderr
            assert "report.json" in r.stderr, r.stderr


def case_9_fresh_marker_allows_stop():
    """pending spec whose runner is in flight (fresh marker) → exit 0, with or without an old receipt"""
    for error_class in (None, "verification_failed"):
        with tempfile.TemporaryDirectory() as tmp:
            _, spec_bytes = write_pending_spec(tmp, "inflight.json", b'{"task":"inflight"}')
            if error_class is not None:
                write_receipt(tmp, spec_bytes, {"error_class": error_class})
            write_running_marker(tmp, spec_bytes, age_sec=30)
            r = run_hook(tmp, {"cwd": tmp})
            assert r.returncode == 0, "expected exit 0, got %s stderr=%r" % (
                r.returncode,
                r.stderr,
            )


def case_10_stale_marker_blocks():
    """marker not refreshed for longer than the stale window → exit 2"""
    with tempfile.TemporaryDirectory() as tmp:
        _, spec_bytes = write_pending_spec(tmp, "killed.json", b'{"task":"killed"}')
        write_running_marker(tmp, spec_bytes, age_sec=200)
        r = run_hook(tmp, {"cwd": tmp})
        assert r.returncode == 2, "expected exit 2, got %s" % r.returncode
        assert "killed.json" in r.stderr, r.stderr


def case_11_marker_covers_only_its_spec():
    """one spec in flight, one orphan → exit 2 naming only the orphan"""
    with tempfile.TemporaryDirectory() as tmp:
        _, inflight = write_pending_spec(tmp, "inflight.json", b'{"task":"inflight"}')
        write_pending_spec(tmp, "orphan.json", b'{"task":"orphan"}')
        write_running_marker(tmp, inflight)
        r = run_hook(tmp, {"cwd": tmp})
        assert r.returncode == 2, "expected exit 2, got %s" % r.returncode
        assert "orphan.json" in r.stderr, r.stderr
        assert "inflight.json" not in r.stderr, r.stderr


def case_12_utf8_stdin_under_gbk_locale_blocks():
    """UTF-8 stdin with CJK text before an escaped quote, GBK locale → exit 2 naming the spec"""
    with tempfile.TemporaryDirectory() as tmp:
        write_pending_spec(tmp, "orphan.json", b'{"task":"orphan"}')
        payload = json.dumps({"cwd": tmp, "last_assistant_message": '中"x'}, ensure_ascii=False)
        r = run_hook(tmp, payload, {"PYTHONIOENCODING": "gbk:surrogateescape"})
        assert r.returncode == 2, "expected exit 2, got %s stdout=%r" % (r.returncode, r.stdout)
        assert "orphan.json" in r.stderr, r.stderr


def case_agy_pending_command():
    for spec in ('{"lane":"agy"}', '{"model":"gemini-4-neon"}'):
        with tempfile.TemporaryDirectory() as tmp:
            write_pending_spec(tmp, "agy.json", spec)
            r = run_hook(tmp, {"cwd": tmp})
            assert r.returncode == 2, r
            assert "run-agy.mjs" in r.stderr, r.stderr
            assert "run-codex.mjs" not in r.stderr, r.stderr


def assert_agy_failure(error_class, *expected, runner=False):
    with tempfile.TemporaryDirectory() as tmp:
        pending, spec_bytes = write_pending_spec(tmp, "agy.json", '{"lane":"agy"}')
        write_receipt(tmp, spec_bytes, {"error_class": error_class})
        r = run_hook(tmp, {"cwd": tmp})
        assert r.returncode == 2, r
        assert os.path.isfile(pending), r
        assert ("run-agy.mjs" in r.stderr) == runner, r.stderr
        assert "run-codex.mjs" not in r.stderr, r.stderr
        for text in expected:
            assert text in r.stderr, r.stderr


def case_agy_account_blocked():
    assert_agy_failure("account_blocked", "Do not retry or switch candidates", "Tell the user immediately", "delete the pending spec")


def case_agy_not_logged_in():
    assert_agy_failure("not_logged_in", "The user must sign in", "Do not retry", "delete the pending spec")


def case_agy_cooldown():
    assert_agy_failure("cooldown", "Wait for cooldown to end", "--force", runner=True)


def case_deeply_nested_spec_falls_back_to_codex():
    with tempfile.TemporaryDirectory() as tmp:
        write_pending_spec(tmp, "nested.json", '{"model":' + "[" * 10000 + "0" + "]" * 10000 + "}")
        r = run_hook(tmp, {"cwd": tmp})
        assert r.returncode == 2, r.stderr
        assert "run-codex.mjs" in r.stderr and "nested.json" in r.stderr, r.stderr
        assert "Traceback" not in r.stderr, r.stderr


def case_transcript_roots():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "session.jsonl")
        payload = {"cwd": tmp, "transcript_path": path}
        launch = os.path.join(tmp, "launch")
        base = os.path.join(tmp, "base")
        write_pending_spec(launch, "start.json", "{}")
        rows = [{"cwd": ""}, {"cwd": launch}]
        roots = [launch]
        for script, option, folder in (
            ("dispatch", '--cwd "job one"', "job one"),
            ("run-codex", "--cwd='job two'", "job two"),
            ("run-agy", "--cwd three", "three"),
            ("run-batch", "", ""),
        ):
            root = os.path.normpath(os.path.join(base, folder))
            roots.append(root)
            write_pending_spec(root, script + ".json", "{}")
            command = 'node "scripts/%s.mjs" %s' % (script, option)
            block = {"type": "tool_use", "name": "Bash", "input": {"command": command}}
            rows.append({"type": "assistant", "cwd": base, "message": {"content": [block]}})
        rows.append(dict(rows[-1], cwd=os.path.join(base, ".")))
        assert run_hook(tmp, payload).returncode == 0
        with open(path, "w", encoding="utf-8") as f:
            for row in rows:
                print(json.dumps(row), file=f)
        r = run_hook(tmp, payload)
        assert r.returncode == 2, r
        for root in roots:
            assert r.stderr.count('--cwd "%s"' % root.replace("\\", "\\\\")) == 1, r.stderr
        write_pending_spec(tmp, "local.json", "{}")
        assert "local.json" in run_hook(tmp, payload).stderr


def case_shell_expanded_cwd_uses_record_cwd():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "session.jsonl")
        launch = os.path.join(tmp, "launch")
        nested = os.path.join(launch, "nested")
        write_pending_spec(nested, "expanded.json", "{}")
        command = 'node "scripts/run-codex.mjs" --spec .fable-advisor/pending/expanded.json --cwd "$(pwd)"'
        block = {"type": "tool_use", "name": "Bash", "input": {"command": command}}
        rows = [{"cwd": launch}, {"type": "assistant", "cwd": nested, "message": {"content": [block]}}]
        with open(path, "w", encoding="utf-8") as f:
            for row in rows:
                print(json.dumps(row), file=f)
        r = run_hook(tmp, {"cwd": tmp, "transcript_path": path})
        assert r.returncode == 2, r
        assert '--cwd "%s"' % nested.replace("\\", "\\\\") in r.stderr, r.stderr


CASES = [
    ("launch and runner directories after cwd changes", case_transcript_roots),
    ("shell-expanded --cwd uses the record's cwd", case_shell_expanded_cwd_uses_record_cwd),
    ("1: no pending dir → exit 0", case_1_no_pending_dir),
    ("2: complete receipt → exit 0", case_2_complete_receipt),
    ("3: no receipt → exit 2 + stderr names spec", case_3_no_receipt_blocks),
    ("4: stop_hook_active false → exit 2", case_4_false_still_blocks),
    ("5: stop_hook_active true → exit 0", case_5_active_bypasses),
    ("6: timeout receipt → exit 2 + stderr has timeout", case_6_timeout_receipt_blocks),
    ("7: invalid JSON → exit 0 (fail-open)", case_7_invalid_json_fail_open),
    ("8: report pending without complete receipt → exit 2", case_8_report_pending_blocks),
    ("9: fresh running marker → exit 0", case_9_fresh_marker_allows_stop),
    ("10: stale running marker → exit 2", case_10_stale_marker_blocks),
    ("11: marker covers only its own spec → exit 2 naming the orphan", case_11_marker_covers_only_its_spec),
    ("12: UTF-8 stdin under a GBK locale → exit 2", case_12_utf8_stdin_under_gbk_locale_blocks),
    ("agy spec selects the agy runner", case_agy_pending_command),
    ("account blocked requires user notification", case_agy_account_blocked),
    ("not logged in requires user sign-in", case_agy_not_logged_in),
    ("cooldown requires waiting or explicit force", case_agy_cooldown),
    ("deeply nested pending spec falls back to Codex", case_deeply_nested_spec_falls_back_to_codex),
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
