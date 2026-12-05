#!/usr/bin/env python3
"""The decision-type gate list has one rule source, the delegation card; the
orchestration skill's description keeps a trigger copy of its five items for
hosts that do not inject the card. Both sides name every item."""
import os
import re
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORCH = os.path.join(REPO_ROOT, "plugin", "skills", "orchestration")
CARD = os.path.join(ORCH, "delegation-card.md")
SKILL = os.path.join(ORCH, "SKILL.md")

# One entry per gate item; a side passes an item when it contains every group,
# and a group is satisfied by any one of its alternatives.
GATE_ITEMS = [
    ("architecture / migration / API / refactor",
     [("architecture",), ("migration",), ("API",), ("refactor",)]),
    ("overturning a plan", [("overturning", "reversal")]),
    ("public interface or cross-module dependency",
     [("public interface", "public-interface", "cross-module dependency")]),
    ("relaxing acceptance", [("relaxing acceptance", "relaxed acceptance")]),
    ("failing twice", [("failing twice",)]),
]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def card_gate_section(text):
    """From the card's **Decision-type gate.** paragraph to the next bold heading."""
    start = text.find("**Decision-type gate.**")
    if start < 0:
        return None
    rest = text[start + len("**Decision-type gate.**"):]
    nxt = re.search(r"^\*\*", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def skill_description(text):
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if not match:
        return None
    for line in match.group(1).splitlines():
        if line.startswith("description:"):
            return line[len("description:"):]
    return None


def contains(text, phrase):
    pattern = r"(?<![\w-])%s(?![\w-])" % re.escape(phrase).replace(r"\ ", r"\s+")
    return re.search(pattern, text, re.I) is not None


def main():
    sides = [
        ("delegation-card.md \"Decision-type gate\"", card_gate_section(read(CARD))),
        ("SKILL.md description", skill_description(read(SKILL))),
    ]
    passed = 0
    failed = 0
    for side, text in sides:
        if text is None:
            print("FAIL  %s: section not found" % side)
            failed += 1
            continue
        for label, groups in GATE_ITEMS:
            missing = [g for g in groups if not any(contains(text, alt) for alt in g)]
            if missing:
                print("FAIL  %s lacks gate item '%s': none of %s"
                      % (side, label, " / ".join(missing[0])))
                failed += 1
            else:
                print("PASS  %s names '%s'" % (side, label))
                passed += 1
    total = passed + failed
    print("%d/%d passed, %d failed" % (passed, total, failed))
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
