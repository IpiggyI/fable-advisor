"""Inject the lane preamble into the plugin's worker and advisor."""
import json
from pathlib import Path
import sys


def main():
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("stdin is not a JSON object")
        agent_type = payload.get("agent_type")
        if agent_type == "fable-advisor:worker":
            filename = "lane-preamble.md"
        elif agent_type == "fable-advisor:advisor":
            filename = "lane-preamble-report.md"
        else:
            print("{}")
            return

        directory = Path(__file__).resolve().parents[1] / "skills" / "orchestration"
        text = (directory / filename).read_bytes().decode("utf-8")
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "SubagentStart",
                "additionalContext": text,
            },
        }))
    except (OSError, ValueError) as exc:
        print("{}")
        print("fable-advisor SubagentStart skipped: %s: %s" % (
            type(exc).__name__, ascii(str(exc)),
        ), file=sys.stderr)


if __name__ == "__main__":
    main()
