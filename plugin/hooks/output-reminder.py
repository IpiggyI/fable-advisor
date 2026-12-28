"""Remind once per user message when the main thread has read much tool output."""
import json
import os
from pathlib import Path
import re
import sys


LIMIT = 100_000
TOOLS = {"Bash", "Read", "Grep", "Glob"}
BLOCK_SIZE = 64 * 1024
REMINDER = (
    "fable-advisor output reminder: since the user's last message this thread has received "
    "more than 100,000 characters of command, file and search output. Hand the remaining work "
    "that takes many commands to `fable-advisor:worker`, and wide reading to `Explore` with "
    "`model: haiku` and `effort: high`; ask for the conclusion only. If little is left, or it "
    "needs what is already in this thread, carry on. This reminder appears once for each user message."
)


def text_length(response):
    if isinstance(response, str):
        return len(response)
    if not isinstance(response, list):
        return 0
    # Image blocks carry base64 data, which is not text output.
    return sum(len(block["text"]) for block in response
               if isinstance(block, dict) and isinstance(block.get("text"), str))


def output_length(calls):
    return sum(text_length(call.get("tool_response")) for call in calls
               if call.get("tool_name") in TOOLS)


def reverse_lines(path):
    with open(path, "rb") as transcript:
        position = transcript.seek(0, os.SEEK_END)
        remainder = []
        while position:
            size = min(BLOCK_SIZE, position)
            position -= size
            transcript.seek(position)
            first, *lines = transcript.read(size).split(b"\n")
            if not lines:
                remainder.append(first)
                continue
            remainder.append(lines.pop())
            yield b"".join(reversed(remainder))
            yield from reversed(lines)
            remainder = [first]
        yield b"".join(reversed(remainder))


def user_spoke_since(path, prompt):
    """Background task notices and messages from other sessions also start a new prompt."""
    for line in reverse_lines(path):
        try:
            record = json.loads(line.decode("utf-8", errors="replace"))
        except (ValueError, RecursionError):
            continue
        if not isinstance(record, dict) or record.get("type") != "user" or record.get("isSidechain"):
            continue
        if record.get("promptId") == prompt:
            return False
        origin = record.get("origin")
        if isinstance(origin, dict) and origin.get("kind") == "human":
            return True
    return False


def read_state(file):
    try:
        state = json.loads(file.read_text(encoding="utf-8"))
        return state["prompt"], int(state["chars"]), bool(state["reminded"])
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        return None, 0, False


def evaluate(payload, session):
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk-") or "agent_id" in payload:
        return {}
    added = output_length(payload["tool_calls"])
    if not added:
        return {}
    file = Path.home() / ".fable-advisor" / "reminded" / f"{session}-output.json"
    prompt, chars, reminded = read_state(file)
    current = payload.get("prompt_id")
    if prompt is not None and current != prompt and user_spoke_since(payload["transcript_path"], prompt):
        chars, reminded = 0, False
    chars += added
    remind = chars > LIMIT and not reminded
    file.parent.mkdir(parents=True, exist_ok=True)
    temporary = file.with_suffix(".tmp")
    temporary.write_text(json.dumps({
        "prompt": current, "chars": chars, "reminded": reminded or remind,
    }), encoding="utf-8")
    temporary.replace(file)
    if not remind:
        return {}
    return {"hookSpecificOutput": {"hookEventName": "PostToolBatch", "additionalContext": REMINDER}}


def main():
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        session = data.get("session_id")
        if not isinstance(session, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", session):
            raise ValueError("missing or invalid session_id")
        output = evaluate(data, session)
    except Exception as exc:
        print("fable-advisor output reminder skipped: %s: %s" % (
            type(exc).__name__, ascii(str(exc)),
        ), file=sys.stderr)
        output = {}
    print(json.dumps(output))


if __name__ == "__main__":
    main()
