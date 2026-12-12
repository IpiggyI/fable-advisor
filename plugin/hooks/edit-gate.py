#!/usr/bin/env python3
"""Require a programming judgment before the first deliverable write."""
from contextlib import suppress
import hashlib
import json
import ntpath
import os
from pathlib import Path
import re
import sys
import time


JUDGMENT = re.compile(r"^\s*Unit: .+ who=(self|explorer|worker|advisor) basis=(.*)$")
READONLY = re.compile(
    r"只读|不改动|不修改|排查|诊断|澄清|探查|read[- ]only|investigat|diagnos|clarif", re.I
)
WRITE_FIELDS = {
    "Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path",
    "NotebookEdit": "notebook_path",
}
COORDINATION = {".scratch", ".memory", ".fable-advisor", ".trellis"}
EXEMPT_PATH = re.compile(r"\\(?:\.claude[^\\]*\\(?:plans|projects\\[^\\]+\\memory)|temp|scratchpad)\\")
EXTENDED_DRIVE = re.compile(r"^\\\\\?\\(?=[a-z]:\\)")
GATE_TOOLS = {"AskUserQuestion", "ExitPlanMode"}
BLOCK_SIZE = 64 * 1024
MARKER_AGE = 7 * 24 * 60 * 60
REASONS = {
    "missing_unit": "No Unit: judgment is in scope.",
    "readonly_unit": "The latest Unit: judgment describes read-only work.",
    "unrejudged_after_gate": "A question answer or plan-mode result requires a new Unit: judgment.",
}
REMEDY = (
    " For a small edit, write `Unit: <name> who=<self|explorer|worker|advisor> "
    "basis=<basis>` with a programming basis in a message before the write. "
    "The hook cannot see a judgment in the same message as the write. "
    "For a new feature, a change across two or more modules, or a task that dispatches "
    "to a GPT lane, present a plan with a Unit: assignment table and wait for user approval."
)


def windows_path(path):
    return EXTENDED_DRIVE.sub("", path.replace("/", "\\").casefold())


def exempt_path(cwd, target):
    if not target:
        return True
    base = ntpath.normpath(windows_path(cwd))
    if base.startswith("\\") and not base.startswith("\\\\") and target.startswith("//"):
        target = "/" + target.lstrip("/")
    root = base.rstrip("\\") + "\\"
    path = ntpath.normpath(ntpath.join(root, windows_path(target)))
    if not path.startswith(root):
        return True
    first, separator, _ = path[len(root):].partition("\\")
    return (
        (separator and first in COORDINATION)
        or path.startswith("\\tmp\\")
        or bool(EXEMPT_PATH.search(path))
    )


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


def user_boundary(record, content, blocks):
    if "planContent" in record:
        return isinstance(record["planContent"], str)
    if (record.get("isMeta") or record.get("isCompactSummary")
            or record.get("rowSource") == "harness"
            or (blocks and all(block.get("type") == "tool_result" for block in blocks))):
        return False
    if not isinstance(content, str) and not any(
        block.get("type") in ("text", "image") for block in blocks
    ):
        return False
    origin = record.get("origin")
    if isinstance(origin, dict):
        return origin.get("kind") == "human"
    if isinstance(content, str):
        return not content.startswith(("<task-notification>", "[Request interrupted"))
    return True


def judgments(block):
    text = block.get("text")
    if not isinstance(text, str):
        return
    for line in reversed(text.splitlines()):
        match = JUDGMENT.match(line)
        if match:
            yield bool(READONLY.search(match[2]))


class TranscriptScope:
    def __init__(self):
        self.outer = None
        self.unit = None
        self.gate = None
        self.pending_results = {}
        self.writes = {}
        self.coding_messages = set()

    def read(self, path):
        for index, record in enumerate(reverse_records(path)):
            kind = record.get("type")
            message = record.get("message")
            if kind not in ("user", "assistant") or not isinstance(message, dict):
                continue
            content = message.get("content")
            blocks = ([block for block in content if isinstance(block, dict)]
                      if isinstance(content, list) else [])
            if kind == "assistant":
                message_id = message.get("id")
                if isinstance(message_id, str) and message_id:
                    self.assistant(index, message_id, blocks)
            elif isinstance(record.get("uuid"), str) and user_boundary(record, content, blocks):
                self.outer = record
                break
            else:
                self.results(index, record, blocks)
        return self

    def assistant(self, index, message_id, blocks):
        for block in reversed(blocks):
            if block.get("type") == "text":
                for readonly in judgments(block):
                    if self.unit is None:
                        self.unit = index, readonly
                    if not readonly:
                        self.coding_messages.add(message_id)
            elif block.get("type") == "tool_use":
                name, call_id = block.get("name"), block.get("id")
                if not isinstance(name, str) or not isinstance(call_id, str) or not call_id:
                    continue
                if name in WRITE_FIELDS:
                    self.writes[call_id] = message_id
                if name in GATE_TOOLS and call_id in self.pending_results:
                    result_index, error, approval = self.pending_results.pop(call_id)
                    if name == "AskUserQuestion" and error:
                        continue
                    if self.gate is None or result_index < self.gate[0]:
                        self.gate = result_index, name == "ExitPlanMode" and not error and approval

    def results(self, index, record, blocks):
        response = record.get("toolUseResult")
        has_plan = isinstance(response, dict) and "plan" in response
        for block in blocks:
            if block.get("type") != "tool_result":
                continue
            call_id, error = block.get("tool_use_id"), block.get("is_error", False)
            if not isinstance(call_id, str) or not call_id or not isinstance(error, bool):
                continue
            content = block.get("content")
            approval = has_plan or (isinstance(content, str)
                                    and content.startswith("User has approved your plan"))
            self.pending_results.setdefault(call_id, (index, error, approval))

    def reason(self):
        approved = self.gate[1] if self.gate else "planContent" in self.outer
        if approved:
            return None
        if self.unit is not None and (self.gate is None or self.unit[0] < self.gate[0]):
            return "readonly_unit" if self.unit[1] else None
        return "unrejudged_after_gate" if self.gate else "missing_unit"

    def false_positive(self, call_id):
        message_id = self.writes.get(call_id)
        return bool(message_id) and message_id in self.coding_messages


def marker_path(session_id, user_id):
    identity = json.dumps([session_id, user_id]).encode("ascii")
    pair = re.sub(r"[^a-zA-Z0-9_-]", "_", f"{session_id}-{user_id}")[:96]
    digest = hashlib.sha256(identity).hexdigest()
    return Path.home() / ".fable-advisor" / "edit-gate" / f"{pair}-{digest}.deny"


def create_once(path, content=b""):
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(fd, "wb") as handle:
        handle.write(content)
    return True


def expire_markers(directory):
    cutoff = time.time() - MARKER_AGE
    for entry in directory.iterdir():
        if entry.suffix in {".deny", ".seen"}:
            with suppress(FileNotFoundError):
                if entry.is_file() and entry.stat().st_mtime < cutoff:
                    entry.unlink()


def ledger(payload, decision, reason, **fields):
    try:
        from telemetry import append_event

        append_event("edit_gate", {
            **{key: payload[key] for key in ("session_id", "cwd", "tool_name")},
            "decision": decision, "reason_code": reason, **fields,
        })
    except (Exception, SystemExit):
        print("fable-advisor telemetry append failed", file=sys.stderr)


def allow_after_deny(payload, scope, marker, reason):
    # Claim the first follow-up even when a new judgment makes it silent.
    if not create_once(marker.with_suffix(".seen")):
        return
    false_positive = reason is None and scope.false_positive(marker.read_text(encoding="utf-8"))
    if reason is not None or false_positive:
        ledger(payload, "allow_after_deny", reason, false_positive=false_positive)


def evaluate(payload):
    tool = payload.get("tool_name")
    if (os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk-")
            or "agent_id" in payload or tool not in WRITE_FIELDS):
        return {}
    target = payload["tool_input"].get(WRITE_FIELDS[tool])
    if exempt_path(payload["cwd"], target):
        return {}
    if not payload.get("transcript_path"):
        raise ValueError("missing transcript")
    scope = TranscriptScope().read(payload["transcript_path"])
    if scope.outer is None:
        raise ValueError("missing user boundary")
    reason = scope.reason()
    marker = marker_path(payload["session_id"], scope.outer["uuid"])
    if reason is not None:
        marker.parent.mkdir(parents=True, exist_ok=True)
        if create_once(marker, payload["tool_use_id"].encode("utf-8")):
            ledger(payload, "deny", reason)
            try:
                expire_markers(marker.parent)
            except Exception:
                print("fable-advisor edit gate marker cleanup failed", file=sys.stderr)
            return {"hookSpecificOutput": {
                "hookEventName": "PreToolUse", "permissionDecision": "deny",
                "permissionDecisionReason": "fable-advisor edit gate: " + REASONS[reason] + REMEDY,
            }}
    if marker.is_file():
        allow_after_deny(payload, scope, marker, reason)
    return {}


def main():
    try:
        output = evaluate(json.loads(sys.stdin.buffer.read().decode("utf-8")))
    except Exception:
        print("fable-advisor edit gate skipped: unable to evaluate hook input (fail open)",
              file=sys.stderr)
        output = {}
    print(json.dumps(output))


if __name__ == "__main__":
    main()
