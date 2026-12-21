#!/usr/bin/env python3
"""Remind once per self-assigned judgment or once if the session has none."""
import hashlib
import json
import ntpath
import os
from pathlib import Path
import re
import sys


UNIT_LINE_PREFIX_RE = re.compile(r"^\s*(?:(?:[-*+]|\d+[.)])\s+)?(`*)Unit:(.*)$")
UNIT_FIELD_RE = re.compile(r"(?<!\S)(who|basis|dial)=")
WRITE_FIELDS = {
    "Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path",
    "NotebookEdit": "notebook_path",
}
COORDINATION = (".scratch\\", ".memory\\", ".fable-advisor\\", ".trellis\\",
                ".agent-discuss\\", "docs\\adr\\", "docs\\agents\\")
ROOT_FILES = {"context.md", "agents.md", "claude.md"}
EXEMPT_PATH = re.compile(r"\\(?:\.claude[^\\]*\\(?:plans|projects\\[^\\]+\\memory)|temp|scratchpad)\\")
EXTENDED_DRIVE = re.compile(r"^\\\\\?\\(?=[a-z]:\\)")
BLOCK_SIZE = 64 * 1024
SELF_REMINDER = (
    "fable-advisor judgment reminder: this unit is marked who=self and you are editing a "
    "deliverable yourself. If a delegation default or a user declaration gives this unit to a "
    "role, dispatch it. If the unit is yours, carry on; when you skip a default that applies, "
    "say why in one sentence. This reminder appears once for each judgment line."
)
MISSING_REMINDER = (
    "fable-advisor judgment reminder: you are editing a deliverable and this session has no "
    "judgment line. The delegation card asks for one line at the start of each work unit that "
    "names who does it and why. If a delegation default or a user declaration gives this unit "
    "to a role, dispatch it. If the unit is yours, carry on. This reminder appears once in this "
    "session."
)


def windows_path(path):
    return EXTENDED_DRIVE.sub("", path.replace("/", "\\").casefold())


def exempt_path(cwd, target, launch=None):
    if not target:
        return True
    base = ntpath.normpath(windows_path(cwd))
    if base.startswith("\\") and not base.startswith("\\\\") and target.startswith("//"):
        target = "/" + target.lstrip("/")
    root = base.rstrip("\\") + "\\"
    path = ntpath.normpath(ntpath.join(root, windows_path(target)))
    if launch:
        project = ntpath.normpath(windows_path(launch)).rstrip("\\") + "\\"
        if path.startswith(project):
            root = project
    if not path.startswith(root):
        return True
    relative = path[len(root):]
    return (
        relative.startswith(COORDINATION) or relative in ROOT_FILES
        or path.startswith("\\tmp\\")
        or bool(EXEMPT_PATH.search(path))
    )


def launch_directory(path):
    with open(path, "rb") as transcript:
        for record in decode_records(transcript):
            cwd = record.get("cwd")
            if isinstance(cwd, str) and cwd:
                return cwd
    return None


def reverse_records(path, block_size=BLOCK_SIZE):
    with open(path, "rb") as transcript:
        position = transcript.seek(0, os.SEEK_END)
        remainder = []
        while position:
            size = min(block_size, position)
            position -= size
            transcript.seek(position)
            first, *lines = transcript.read(size).split(b"\n")
            if not lines:
                remainder.append(first)
                continue
            remainder.append(lines.pop())
            yield from decode_records([b"".join(reversed(remainder)), *reversed(lines)])
            remainder = [first]
        yield from decode_records([b"".join(reversed(remainder))])


def decode_records(lines):
    for line in lines:
        if not line.strip():
            continue
        try:
            record = json.loads(line.decode("utf-8", errors="replace"))
        except (ValueError, RecursionError):
            continue
        if isinstance(record, dict):
            yield record


def _split_unit_fields(rest):
    starts = {}
    for match in UNIT_FIELD_RE.finditer(rest):
        starts.setdefault(match.group(1), match)
    if not starts:
        return "", {}
    ordered = list(starts.values())
    fields = {}
    for index, match in enumerate(ordered):
        end = ordered[index + 1].start() if index + 1 < len(ordered) else len(rest)
        fields[match.group(1)] = rest[match.end():end].strip()
    return rest[:ordered[0].start()].strip(), fields


def judgments(block):
    text = block.get("text")
    if not isinstance(text, str):
        return
    for line in reversed(text.splitlines()):
        match = UNIT_LINE_PREFIX_RE.match(line)
        if not match:
            continue
        ticks, rest = match.groups()
        rest = rest.strip()
        if ticks and rest.endswith(ticks):
            rest = rest[:-len(ticks)].rstrip()
        name, fields = _split_unit_fields(rest)
        who = fields.get("who", "").split(maxsplit=1)
        basis = fields.get("basis")
        if name and basis and who and who[0] in ("self", "explorer", "worker", "advisor"):
            yield who[0], line


def latest_judgment(path, session):
    for record in reverse_records(path):
        if (record.get("type") != "assistant" or record.get("isSidechain")
                or record.get("agentId") or record.get("sessionId", session) != session):
            continue
        message = record.get("message")
        if not isinstance(message, dict):
            continue
        message_id = message.get("id")
        blocks = message.get("content")
        if not isinstance(message_id, str) or not message_id or not isinstance(blocks, list):
            continue
        for block in reversed(blocks):
            if isinstance(block, dict) and block.get("type") == "text":
                for who, line in judgments(block):
                    return who, (record.get("uuid") or message_id, line)
    return None, "missing"


def claim_marker(session, subject):
    digest = hashlib.sha256(json.dumps(subject).encode("ascii")).hexdigest()
    directory = Path.home() / ".fable-advisor" / "reminded"
    directory.mkdir(parents=True, exist_ok=True)
    marker = directory / f"{session}-judgment-{digest}"
    try:
        marker.touch(exist_ok=False)
    except FileExistsError:
        return False
    return True


def evaluate(payload, session):
    tool = payload.get("tool_name")
    if (os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk-")
            or "agent_id" in payload or tool not in WRITE_FIELDS):
        return {}
    target = payload["tool_input"].get(WRITE_FIELDS[tool])
    path = payload.get("transcript_path")
    launch = launch_directory(path) if path else None
    if exempt_path(payload["cwd"], target, launch):
        return {}
    if not path:
        raise ValueError("missing transcript")
    who, subject = latest_judgment(path, session)
    if who not in (None, "self") or not claim_marker(session, subject):
        return {}
    return {"hookSpecificOutput": {
        "hookEventName": "PostToolUse",
        "additionalContext": SELF_REMINDER if who else MISSING_REMINDER,
    }}


def main():
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        session = data.get("session_id")
        if not isinstance(session, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", session):
            raise ValueError("missing or invalid session_id")
        output = evaluate(data, session)
    except Exception as exc:
        print("fable-advisor judgment reminder skipped: %s: %s" % (
            type(exc).__name__, ascii(str(exc)),
        ), file=sys.stderr)
        output = {}
    print(json.dumps(output))


if __name__ == "__main__":
    main()
