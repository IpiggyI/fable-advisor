"""SessionStart hook: inject the delegation card, except into sessions whose
CLAUDE_CODE_ENTRYPOINT starts with sdk-."""
import json
import os
from pathlib import Path
import sys


def main():
    try:
        json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk-"):
            print("{}")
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
    except Exception as exc:
        print("{}")
        print("fable-advisor SessionStart skipped: %s: %s" % (
            type(exc).__name__, ascii(str(exc)),
        ), file=sys.stderr)


if __name__ == "__main__":
    main()
