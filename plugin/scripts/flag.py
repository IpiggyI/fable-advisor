"""Append a flag note to ~/.fable-advisor/flags.jsonl.

Usage: flag.py <note...>   (with no arguments the note is read from stdin)
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys


MAX_LINE_BYTES = 4096
PLUGIN_ROOT = Path(__file__).resolve().parents[1]


def plugin_version():
    try:
        manifest = PLUGIN_ROOT / ".claude-plugin" / "plugin.json"
        return json.loads(manifest.read_text(encoding="utf-8")).get("version")
    except (OSError, ValueError, AttributeError):
        return None


def last_spec_hash(telemetry, session_id):
    if session_id is None:
        return None
    found = None
    try:
        with open(telemetry, encoding="utf-8", errors="replace") as lines:
            for line in lines:
                try:
                    record = json.loads(line)
                except ValueError:
                    continue
                if (isinstance(record, dict) and record.get("event") == "runner_receipt"
                        and record.get("main_session_id") == session_id):
                    found = record.get("spec_hash")
    except OSError:
        return None
    return found


def encode(record):
    line = json.dumps(record, ensure_ascii=False) + "\n"
    note = record["note"]
    while len(line.encode("utf-8")) > MAX_LINE_BYTES and note:
        excess = len(line.encode("utf-8")) - MAX_LINE_BYTES
        note = note[:max(0, len(note) - max(1, excess // 4))]
        record = dict(record, note=note, truncated=["note"])
        line = json.dumps(record, ensure_ascii=False) + "\n"
    return line


def main():
    if len(sys.argv) > 1:
        note = " ".join(sys.argv[1:])
    else:
        note = sys.stdin.buffer.read().decode("utf-8", errors="replace").strip()
    if not note:
        sys.stderr.write("usage: flag.py <note>  (or pass the note on stdin)\n")
        return 2
    home = Path.home() / ".fable-advisor"
    session_id = os.environ.get("CLAUDE_CODE_SESSION_ID") or None
    record = {
        "v": 1,
        "event": "flag",
        "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "plugin_version": plugin_version(),
        "main_session_id": session_id,
        "cwd": os.getcwd(),
        "note": note,
        "last_spec_hash": last_spec_hash(home / "telemetry.jsonl", session_id),
    }
    try:
        home.mkdir(parents=True, exist_ok=True)
        with open(home / "flags.jsonl", "ab") as flags:
            flags.write(encode(record).encode("utf-8"))
    except OSError as exc:
        sys.stderr.write("flag not recorded: %s: %s\n" % (type(exc).__name__, exc))
        return 1
    print("flag recorded (session %s)" % (session_id or "unknown"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
