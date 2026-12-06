"""Append bounded telemetry records to the home-directory ledger."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path


LINE_LIMIT = 4096
LIST_FIELDS = ("changed_files", "blocked_specs", "contracts", "wide_checks")


def plugin_version():
    try:
        manifest = Path(__file__).resolve().parents[1] / ".claude-plugin/plugin.json"
        version = json.loads(manifest.read_text(encoding="utf-8")).get("version")
        return version if isinstance(version, str) else None
    except (OSError, ValueError, AttributeError):
        return None


def encode_line(record):
    def encode():
        json_line = json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
        return json_line.encode("utf-8", errors="backslashreplace")

    line = encode()
    if len(line) <= LINE_LIMIT:
        return line

    record["truncated"] = []
    strings = sorted(
        (key for key, value in record.items()
         if isinstance(value, str) and key not in ("event", "ts", "reason", "note")),
        key=lambda key: len(record[key]),
        reverse=True,
    )
    for key in (*LIST_FIELDS, "reason", "note", *strings):
        value = record.get(key)
        if not value:
            continue
        record["truncated"].append(key)
        low, high = 0, len(value) - 1
        while low <= high:
            middle = (low + high) // 2
            record[key] = value[:middle]
            if len(encode()) <= LINE_LIMIT:
                low = middle + 1
            else:
                high = middle - 1
        record[key] = value[:max(high, 0)]
        line = encode()
        if len(line) <= LINE_LIMIT:
            return line
    raise ValueError("telemetry line exceeds byte limit")


def append_event(event, fields):
    line = encode_line({
        "v": 1,
        "event": event,
        "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "plugin_version": plugin_version(),
        **fields,
    })
    directory = Path.home() / ".fable-advisor"
    directory.mkdir(exist_ok=True, parents=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_BINARY", 0)
    fd = os.open(directory / "telemetry.jsonl", flags, 0o600)
    try:
        if os.write(fd, line) != len(line):
            raise OSError("incomplete telemetry write")
    finally:
        os.close(fd)
