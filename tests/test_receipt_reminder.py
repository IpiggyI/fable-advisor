#!/usr/bin/env python3
"""Regression tests for hooks/receipt-reminder.py (process-boundary behavior)."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(REPO_ROOT, "plugin", "hooks", "receipt-reminder.py")


def run_hook(cwd, stdin_payload, extra_env=None, *, home=None, diagnostic=None):
    if isinstance(stdin_payload, dict):
        stdin_payload = json.dumps({"session_id": "session-1", **stdin_payload})
    with tempfile.TemporaryDirectory() as tmp:
        result = subprocess.run(
            [sys.executable, HOOK], input=stdin_payload, capture_output=True, encoding="utf-8",
            env={**os.environ, **(extra_env or {}), "HOME": home or tmp, "USERPROFILE": home or tmp},
            cwd=cwd, timeout=10,
        )
    assert result.returncode == 0, result
    assert '"permissionDecision"' not in result.stdout and '"decision"' not in result.stdout, result
    if diagnostic:
        assert diagnostic in result.stderr, result
    else:
        assert not result.stderr, result
    output = json.loads(result.stdout)
    if output == {}:
        return ""
    message = output["hookSpecificOutput"]["additionalContext"]
    assert output == {"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": message}}, result
    assert message.startswith("fable-advisor receipt reminder: pending spec(s) without a complete "
                              "receipt and with no runner in flight: "), message
    assert message.endswith("If the work was re-routed or abandoned, delete the pending spec file "
                            "and tell the user. If this session did not queue a listed spec, leave it "
                            "as it is and tell the user. This reminder appears once for each spec in "
                            "this session."), message
    return message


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


def case_no_pending_or_complete():
    with tempfile.TemporaryDirectory() as tmp:
        assert not run_hook(tmp, {"cwd": tmp})
        _, spec = write_pending_spec(tmp, "job.json", b'{"task":"x"}')
        write_receipt(tmp, spec, {"error_class": "complete"})
        assert not run_hook(tmp, {"cwd": tmp})


def case_spec_and_state():
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as home:
        _, spec = write_pending_spec(tmp, "job.json", "{}")
        payload = {"cwd": tmp, "stop_hook_active": False}
        assert not run_hook(tmp, dict(payload, stop_hook_active=True), home=home)
        assert "job.json (no receipt)" in run_hook(tmp, payload, home=home)
        assert not run_hook(tmp, payload, home=home)
        assert "job.json" in run_hook(tmp, dict(payload, session_id="other"), home=home)
        write_receipt(tmp, spec, {"error_class": "timeout"})
        assert "job.json (receipt: timeout)" in run_hook(tmp, payload, home=home)
        assert not run_hook(tmp, payload, home=home)
        write_pending_spec(tmp, "new.json", '{"task":"new"}')
        message = run_hook(tmp, payload, home=home)
        assert "new.json" in message and "job.json" not in message, message
        write_pending_spec(tmp, "job.json", '{"task":"replacement"}')
        assert "job.json (no receipt)" in run_hook(tmp, payload, home=home)


def case_bad_input_and_marker_failure():
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as home:
        write_pending_spec(tmp, "job.json", "{}")
        assert not run_hook(tmp, "not json", diagnostic="JSONDecodeError")
        assert not run_hook(tmp, "{}", home=home, diagnostic="session_id")
        os.mkdir(os.path.join(home, ".fable-advisor"))
        with open(os.path.join(home, ".fable-advisor", "reminded"), "w"):
            pass
        assert not run_hook(tmp, {"cwd": tmp}, home=home, diagnostic="reminded")


def case_no_receipt_command():
    with tempfile.TemporaryDirectory(prefix="receipt reminder ") as tmp:
        write_pending_spec(tmp, "orphan.json", b'{"task":"orphan"}')
        message = run_hook(REPO_ROOT, {"cwd": tmp}, {"CLAUDE_PLUGIN_ROOT": "wrong root"})
        runner = os.path.join(REPO_ROOT, "plugin", "scripts", "run-codex.mjs").replace("\\", "\\\\")
        cwd = tmp.replace("\\", "\\\\")
        assert message.split("`")[1::2] == [
            'node "%s" --spec .fable-advisor/pending/orphan.json --cwd "%s"' % (runner, cwd)
        ], message


def case_8_report_pending():
    """Report pending specs require a complete receipt."""
    for error_class in (None, "unexpected_diff"):
        with tempfile.TemporaryDirectory() as tmp:
            _, spec_bytes = write_pending_spec(tmp, "report.json", b'{"mode":"report"}')
            if error_class is not None:
                write_receipt(tmp, spec_bytes, {"mode": "report", "error_class": error_class})
            message = run_hook(tmp, {"cwd": tmp})
            assert "report.json" in message, message


def case_9_fresh_marker_allows_stop():
    for error_class in (None, "verification_failed"):
        with tempfile.TemporaryDirectory() as tmp:
            _, spec_bytes = write_pending_spec(tmp, "inflight.json", b'{"task":"inflight"}')
            if error_class is not None:
                write_receipt(tmp, spec_bytes, {"error_class": error_class})
            write_running_marker(tmp, spec_bytes, age_sec=30)
            message = run_hook(tmp, {"cwd": tmp})
            assert not message, message


def case_10_stale_marker():
    with tempfile.TemporaryDirectory() as tmp:
        _, spec_bytes = write_pending_spec(tmp, "killed.json", b'{"task":"killed"}')
        write_running_marker(tmp, spec_bytes, age_sec=200)
        message = run_hook(tmp, {"cwd": tmp})
        assert "killed.json" in message, message


def case_11_marker_covers_only_its_spec():
    with tempfile.TemporaryDirectory() as tmp:
        _, inflight = write_pending_spec(tmp, "inflight.json", b'{"task":"inflight"}')
        write_pending_spec(tmp, "orphan.json", b'{"task":"orphan"}')
        write_running_marker(tmp, inflight)
        message = run_hook(tmp, {"cwd": tmp})
        assert "orphan.json" in message, message
        assert "inflight.json" not in message, message


def case_12_utf8_stdin_under_gbk_locale():
    with tempfile.TemporaryDirectory() as tmp:
        write_pending_spec(tmp, "orphan.json", b'{"task":"orphan"}')
        payload = json.dumps({"cwd": tmp, "session_id": "gbk", "last_assistant_message": '中"x'}, ensure_ascii=False)
        message = run_hook(tmp, payload, {"PYTHONIOENCODING": "gbk:surrogateescape"})
        assert "orphan.json" in message, message


def case_agy_pending_command():
    for spec in ('{"lane":"agy"}', '{"model":"gemini-4-neon"}'):
        with tempfile.TemporaryDirectory() as tmp:
            write_pending_spec(tmp, "agy.json", spec)
            message = run_hook(tmp, {"cwd": tmp})
            assert "run-agy.mjs" in message, message
            assert "run-codex.mjs" not in message, message


def assert_agy_failure(error_class, *expected, runner=False):
    with tempfile.TemporaryDirectory() as tmp:
        pending, spec_bytes = write_pending_spec(tmp, "agy.json", '{"lane":"agy"}')
        write_receipt(tmp, spec_bytes, {"error_class": error_class})
        message = run_hook(tmp, {"cwd": tmp})
        assert os.path.isfile(pending), message
        assert ("run-agy.mjs" in message) == runner, message
        assert "run-codex.mjs" not in message, message
        for text in expected:
            assert text in message, message


def case_model_unresolved():
    with tempfile.TemporaryDirectory() as tmp:
        pending, spec_bytes = write_pending_spec(tmp, "series.json", '{"model":"astra"}')
        write_receipt(tmp, spec_bytes, {"error_class": "model_unresolved"})
        message = run_hook(tmp, {"cwd": tmp})
        assert os.path.isfile(pending)
        assert "series.json (receipt: model_unresolved)" in message, message
        assert "next_action" in message and "run-codex.mjs" not in message, message


def case_agy_account_blocked():
    assert_agy_failure("account_blocked", "Do not retry or switch candidates", "Tell the user immediately", "delete the pending spec")


def case_agy_not_logged_in():
    assert_agy_failure("not_logged_in", "The user must sign in", "Do not retry", "delete the pending spec")


def case_agy_cooldown():
    assert_agy_failure("cooldown", "Wait for cooldown to end", "--force", runner=True)


def case_deeply_nested_spec_falls_back_to_codex():
    with tempfile.TemporaryDirectory() as tmp:
        write_pending_spec(tmp, "nested.json", '{"model":' + "[" * 10000 + "0" + "]" * 10000 + "}")
        message = run_hook(tmp, {"cwd": tmp})
        assert "run-codex.mjs" in message and "nested.json" in message, message
        assert "Traceback" not in message, message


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
            ("dispatch", "", ""),
        ):
            root = os.path.normpath(os.path.join(base, folder))
            roots.append(root)
            write_pending_spec(root, script + ".json", "{}")
            command = 'node "scripts/%s.mjs" %s' % (script, option)
            block = {"type": "tool_use", "name": "Bash", "input": {"command": command}}
            rows.append({"type": "assistant", "cwd": base, "message": {"content": [block]}})
        rows.append(dict(rows[-1], cwd=os.path.join(base, ".")))
        assert not run_hook(tmp, payload)
        with open(path, "w", encoding="utf-8") as f:
            for row in rows:
                print(json.dumps(row), file=f)
        message = run_hook(tmp, payload)
        for root in roots:
            assert message.count('--cwd "%s"' % root.replace("\\", "\\\\")) == 1, message
        write_pending_spec(tmp, "local.json", "{}")
        assert "local.json" in run_hook(tmp, payload)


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
        message = run_hook(tmp, {"cwd": tmp, "transcript_path": path})
        assert '--cwd "%s"' % nested.replace("\\", "\\\\") in message, message


CASES = [
    ("launch and runner directories after cwd changes", case_transcript_roots),
    ("shell-expanded --cwd uses the record's cwd", case_shell_expanded_cwd_uses_record_cwd),
    ("no pending spec or complete receipt", case_no_pending_or_complete),
    ("one reminder per session, spec digest and state, unless stop_hook_active", case_spec_and_state),
    ("bad input, missing session and marker failure", case_bad_input_and_marker_failure),
    ("no receipt gives a quoted runner command", case_no_receipt_command),
    ("report pending without complete receipt", case_8_report_pending),
    ("fresh marker skips reminder", case_9_fresh_marker_allows_stop),
    ("stale marker permits reminder", case_10_stale_marker),
    ("marker covers only its own spec", case_11_marker_covers_only_its_spec),
    ("UTF-8 stdin under a GBK locale", case_12_utf8_stdin_under_gbk_locale),
    ("agy spec selects the agy runner", case_agy_pending_command),
    ("account blocked requires user notification", case_agy_account_blocked),
    ("not logged in requires user sign-in", case_agy_not_logged_in),
    ("cooldown requires waiting or explicit force", case_agy_cooldown),
    ("an unresolved model keeps its reminder", case_model_unresolved),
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
