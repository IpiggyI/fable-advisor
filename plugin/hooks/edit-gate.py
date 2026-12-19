#!/usr/bin/env python3
"""Check every deliverable write for a programming judgment or approved plan."""
import json
import ntpath
import os
import re
import sys


UNIT_LINE_PREFIX_RE = re.compile(r"^\s*(?:(?:[-*+]|\d+[.)])\s+)?(`*)Unit:(.*)$")
UNIT_FIELD_RE = re.compile(r"(?<!\S)(who|basis|dial)=")
READONLY = re.compile(
    r"只读|不改动|不修改|排查|诊断|澄清|探查|read[- ]only|investigat|diagnos|clarif", re.I
)
WRITE_FIELDS = {
    "Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path",
    "NotebookEdit": "notebook_path",
}
COORDINATION = (".scratch\\", ".memory\\", ".fable-advisor\\", ".trellis\\",
                ".agent-discuss\\", "docs\\adr\\", "docs\\agents\\")
ROOT_FILES = {"context.md", "agents.md", "claude.md"}
EXEMPT_PATH = re.compile(r"\\(?:\.claude[^\\]*\\(?:plans|projects\\[^\\]+\\memory)|temp|scratchpad)\\")
EXTENDED_DRIVE = re.compile(r"^\\\\\?\\(?=[a-z]:\\)")
GATE_TOOLS = {"AskUserQuestion", "ExitPlanMode"}
BLOCK_SIZE = 64 * 1024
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
            yield bool(READONLY.search(basis))


def queued_human(record):
    attachment = record.get("attachment")
    if not isinstance(attachment, dict) or attachment.get("type") != "queued_command":
        return False
    origin = attachment.get("origin")
    return isinstance(origin, dict) and origin.get("kind") == "human"


class TranscriptScope:
    def __init__(self):
        self.outer = None
        self.unit = None
        self.gate = None
        self.pending_results = {}

    def read(self, path):
        for index, record in enumerate(reverse_records(path)):
            kind = record.get("type")
            if kind == "attachment" and queued_human(record):
                self.outer = record
                break
            message = record.get("message")
            if kind not in ("user", "assistant") or not isinstance(message, dict):
                continue
            content = message.get("content")
            blocks = ([block for block in content if isinstance(block, dict)]
                      if isinstance(content, list) else [])
            if kind == "assistant":
                message_id = message.get("id")
                if isinstance(message_id, str) and message_id:
                    self.assistant(index, blocks)
            elif isinstance(record.get("uuid"), str) and user_boundary(record, content, blocks):
                self.outer = record
                break
            else:
                self.results(index, record, blocks)
        return self

    def assistant(self, index, blocks):
        for block in reversed(blocks):
            if block.get("type") == "text":
                for readonly in judgments(block):
                    if self.unit is None:
                        self.unit = index, readonly
            elif block.get("type") == "tool_use":
                name, call_id = block.get("name"), block.get("id")
                if not isinstance(name, str) or not isinstance(call_id, str) or not call_id:
                    continue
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


def evaluate(payload):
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
    scope = TranscriptScope().read(path)
    if scope.outer is None:
        raise ValueError("missing user boundary")
    reason = scope.reason()
    if reason is not None:
        return {"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "fable-advisor edit gate: " + REASONS[reason] + REMEDY,
        }}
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
