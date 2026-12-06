#!/usr/bin/env python3
"""Regression tests for scripts/flag.py (process-boundary behavior)."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


PLUGIN_ROOT = Path(__file__).resolve().parents[1] / "plugin"
FLAG = PLUGIN_ROOT / "scripts" / "flag.py"
VERSION = json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def run_flag(home, args=(), stdin=b"", session_id=None, cwd=None):
    env = os.environ.copy()
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    env.pop("CLAUDE_CODE_SESSION_ID", None)
    if session_id is not None:
        env["CLAUDE_CODE_SESSION_ID"] = session_id
    return subprocess.run(
        [sys.executable, str(FLAG), *args],
        input=stdin, capture_output=True, env=env, cwd=cwd or str(home),
    )


def read_flags(home):
    raw = (Path(home) / ".fable-advisor" / "flags.jsonl").read_bytes()
    return raw, [json.loads(line) for line in raw.decode("utf-8").splitlines()]


def case_records_note_with_session():
    with tempfile.TemporaryDirectory() as home:
        result = run_flag(home, ["missed", "a", "sibling"], session_id="sess-1")
        assert result.returncode == 0, (result.returncode, result.stderr)
        assert result.stdout.decode("ascii").strip() == "flag recorded (session sess-1)", result.stdout
        _, records = read_flags(home)
        assert len(records) == 1, records
        record = records[0]
        assert set(record) == {"v", "event", "ts", "plugin_version", "main_session_id",
                               "cwd", "note", "last_spec_hash"}, record
        assert (record["v"], record["event"], record["plugin_version"]) == (1, "flag", VERSION), record
        assert record["main_session_id"] == "sess-1", record
        assert record["note"] == "missed a sibling", record
        assert Path(record["cwd"]).resolve() == Path(home).resolve(), record
        assert record["ts"].endswith("Z") and len(record["ts"]) == 24, record["ts"]
        assert record["last_spec_hash"] is None, record


def case_missing_session_id_is_null():
    with tempfile.TemporaryDirectory() as home:
        result = run_flag(home, ["note"])
        assert result.returncode == 0, result.stderr
        _, records = read_flags(home)
        assert records[0]["main_session_id"] is None, records
        assert records[0]["last_spec_hash"] is None, records


def case_last_spec_hash_from_same_session():
    with tempfile.TemporaryDirectory() as home:
        ledger = Path(home) / ".fable-advisor"
        ledger.mkdir()
        lines = [
            {"event": "runner_receipt", "main_session_id": "sess-1", "spec_hash": "aaa"},
            {"event": "runner_receipt", "main_session_id": "sess-2", "spec_hash": "bbb"},
            {"event": "session_start", "session_id": "sess-1"},
            {"event": "runner_receipt", "main_session_id": "sess-1", "spec_hash": "ccc"},
            {"event": "runner_receipt", "main_session_id": "sess-2", "spec_hash": "ddd"},
        ]
        text = "\n".join(json.dumps(line) for line in lines[:2]) + "\nnot json\n"
        text += "\n".join(json.dumps(line) for line in lines[2:]) + "\n"
        (ledger / "telemetry.jsonl").write_text(text, encoding="utf-8")
        assert run_flag(home, ["x"], session_id="sess-1").returncode == 0
        _, records = read_flags(home)
        assert records[0]["last_spec_hash"] == "ccc", records


def case_stdin_note_kept_verbatim():
    note = '判断错了 "quoted" it\'s $HOME `id` & echo pwned; 第二句'
    with tempfile.TemporaryDirectory() as home:
        result = run_flag(home, stdin=note.encode("utf-8") + b"\n")
        assert result.returncode == 0, result.stderr
        _, records = read_flags(home)
        assert records[0]["note"] == note, records[0]["note"]


def case_empty_note_rejected():
    with tempfile.TemporaryDirectory() as home:
        result = run_flag(home, stdin=b"  \n")
        assert result.returncode == 2, (result.returncode, result.stderr)
        assert b"usage" in result.stderr, result.stderr
        assert not (Path(home) / ".fable-advisor").exists()


def case_unwritable_location_fails_loud():
    with tempfile.TemporaryDirectory() as home:
        (Path(home) / ".fable-advisor").write_text("not a directory", encoding="utf-8")
        result = run_flag(home, ["note"], session_id="sess-1")
        assert result.returncode == 1, (result.returncode, result.stdout, result.stderr)
        assert result.stdout == b"", result.stdout
        # The OS error text is localized and written in the console encoding.
        lines = result.stderr.splitlines()
        assert len(lines) == 1 and lines[0].startswith(b"flag not recorded: "), result.stderr


def case_long_note_truncated_to_one_line():
    with tempfile.TemporaryDirectory() as home:
        result = run_flag(home, stdin=("长" * 5000).encode("utf-8"), session_id="sess-1")
        assert result.returncode == 0, result.stderr
        raw, records = read_flags(home)
        assert raw.count(b"\n") == 1 and len(raw) <= 4096, len(raw)
        assert records[0]["truncated"] == ["note"], records[0].get("truncated")
        assert records[0]["note"] and set(records[0]["note"]) == {"长"}, records[0]["note"][:10]


def case_appends():
    with tempfile.TemporaryDirectory() as home:
        assert run_flag(home, ["one"]).returncode == 0
        assert run_flag(home, ["two"]).returncode == 0
        _, records = read_flags(home)
        assert [r["note"] for r in records] == ["one", "two"], records


CASES = [
    ("flag: records the note, session id, cwd and common fields", case_records_note_with_session),
    ("flag: missing CLAUDE_CODE_SESSION_ID records null", case_missing_session_id_is_null),
    ("flag: last_spec_hash is the same session's latest runner_receipt", case_last_spec_hash_from_same_session),
    ("flag: a stdin note with quotes, backticks and Chinese is kept verbatim", case_stdin_note_kept_verbatim),
    ("flag: an empty note exits 2 and writes nothing", case_empty_note_rejected),
    ("flag: an unwritable location exits 1 with one stderr line", case_unwritable_location_fails_loud),
    ("flag: an over-long note is truncated to one line of at most 4096 bytes", case_long_note_truncated_to_one_line),
    ("flag: records append", case_appends),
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
