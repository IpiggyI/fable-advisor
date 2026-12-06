"""Prune expired session files and inject the delegation card for non-SDK entrypoints."""
from contextlib import suppress
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import time


RETENTION_SECONDS = 7 * 24 * 60 * 60


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def entries(directory):
    try:
        info = directory.lstat()
    except FileNotFoundError:
        return ()
    # Do not traverse symlinks or Windows junctions into another directory.
    return () if is_link(info) else directory.iterdir()


def pending_digests(directory):
    return {
        hashlib.sha256(spec.read_bytes()).hexdigest()
        for spec in entries(directory.resolve())
        if spec.name.endswith(".json") and stat.S_ISREG(spec.stat().st_mode)
    }


def prune_files(directory, cutoff, protected=()):
    for entry in entries(directory):
        info = entry.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_mtime >= cutoff:
            continue
        digest, _, suffix = entry.name.partition(".")
        if digest in protected and (
            suffix == "json" or re.fullmatch(r"verification-[0-9]+\.log", suffix)
        ):
            continue
        entry.unlink()


def batch_expired(entry, info, cutoff):
    if info.st_mtime >= cutoff:
        return False
    if stat.S_ISDIR(info.st_mode) and not is_link(info):
        return all(batch_expired(child, child.lstat(), cutoff) for child in entry.iterdir())
    return True


def prune(cwd):
    root = Path(cwd) / ".fable-advisor"
    try:
        info = root.lstat()
    except FileNotFoundError:
        return
    if is_link(info):
        return

    cutoff = time.time() - RETENTION_SECONDS
    prune_files(root / "receipts", cutoff, pending_digests(root / "pending"))
    for entry in entries(root / "batches"):
        info = entry.lstat()
        if batch_expired(entry, info, cutoff):
            if stat.S_ISDIR(info.st_mode):
                if is_link(info):
                    entry.rmdir()
                else:
                    shutil.rmtree(entry)
            else:
                entry.unlink()
    prune_files(root / "running", cutoff)


def main():
    payload = None
    card_status = "error"
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        try:
            cwd = payload.get("cwd") if isinstance(payload, dict) else None
            prune(cwd if cwd is not None else os.getcwd())
        except Exception as exc:
            print("fable-advisor SessionStart prune skipped: %s: %s" % (
                type(exc).__name__, ascii(str(exc)),
            ), file=sys.stderr)

        if os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk-"):
            print("{}")
            card_status = "skipped"
            return

        plugin_root = Path(__file__).resolve().parents[1]
        card_path = plugin_root / "skills" / "orchestration" / "delegation-card.md"
        card = card_path.read_text(encoding="utf-8")
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": card.replace("{plugin_root}", plugin_root.as_posix()),
            },
        }))
        card_status = "injected"
    except Exception as exc:
        print("{}")
        print("fable-advisor SessionStart skipped: %s: %s" % (
            type(exc).__name__, ascii(str(exc)),
        ), file=sys.stderr)
    finally:
        try:
            from telemetry import append_event

            data = payload if isinstance(payload, dict) else {}
            config_dir = os.environ.get("CLAUDE_CONFIG_DIR")
            fields = {
                key: data.get(key) if isinstance(data.get(key), str) else None
                for key in ("session_id", "cwd", "source")
            }
            fields.update(
                entrypoint=os.environ.get("CLAUDE_CODE_ENTRYPOINT"),
                config_dir=Path(config_dir).name if config_dir is not None else "default",
                card=card_status,
            )
            append_event("session_start", fields)
        except (Exception, SystemExit):
            with suppress(OSError):
                os.write(2, b"fable-advisor telemetry append failed\n")


if __name__ == "__main__":
    main()
