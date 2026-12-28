"""Inject the lane preamble into the plugin's worker and advisor, with the finding rules for the advisor."""
import json
from pathlib import Path
import re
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
        if agent_type == "fable-advisor:advisor":
            review = (directory / "scenes" / "review.md").read_bytes().decode("utf-8")
            findings = re.search(r"^## Findings\r?$", review, re.MULTILINE)
            if findings is None:
                raise ValueError("scenes/review.md has no '## Findings' line")
            text += "\n" + review[findings.start():]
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
