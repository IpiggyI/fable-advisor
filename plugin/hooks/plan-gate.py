#!/usr/bin/env python3
"""Validate a plan before the approval prompt."""
import json
from pathlib import Path
import re
import sys


JUDGMENT = re.compile(r"^\s*Unit: .+ who=(self|explorer|worker|advisor) basis=(.*)$")
DIAL = re.compile(r"\sdial=\S+")
HEADING = re.compile(r"^#{1,6}[ \t]+(.+)$")
GEMINI = re.compile(r"Gemini: ([a-f0-9]{64})")
SECTION_NAMES = ("一致", "采纳", "排除", "分歧")
UNIT_FORMAT = "Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>"
GEMINI_FORMAT = "Gemini: <spec_hash>"


def heading_sections(title):
    if "一致" in title:
        yield 1
    if "采纳" in title and "未采纳" not in title:
        yield 2
    if "排除" in title or "未采纳" in title:
        yield 4
    if "分歧" in title or "拍板" in title:
        yield 8


def heading_error(lines):
    assignments = {0}
    present = 0
    for line in lines:
        heading = HEADING.match(line)
        if not heading:
            continue
        sections = tuple(heading_sections(heading[1]))
        for section in sections:
            present |= section
        assignments.update({
            assigned | section
            for assigned in assignments for section in sections if not assigned & section
        })
        if 15 in assignments:
            return None
    missing = [name for index, name in enumerate(SECTION_NAMES) if not present & (1 << index)]
    if missing:
        return "Add the missing Markdown headings: " + ", ".join(f"`## {name}`" for name in missing) + "."
    return "Use four separate Markdown headings: " + ", ".join(f"`## {name}`" for name in SECTION_NAMES) + "."


def complete_gemini_receipt(directory, spec_hash):
    try:
        receipt = json.loads((directory / f"{spec_hash}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(receipt, dict) or receipt.get("error_class") != "complete":
        return False
    model = receipt.get("model")
    return receipt.get("lane") == "agy" or (isinstance(model, str) and model.startswith("gemini-"))


def plan_errors(lines, cwd):
    units = [(line, unit) for line in lines if (unit := JUDGMENT.match(line))]
    if not units:
        yield f"Add at least one assignment line in this format: `{UNIT_FORMAT}`."
    if not units or any(unit[1] != "self" and not DIAL.search(line) for line, unit in units):
        yield f"For each assignment to an agent, use `{UNIT_FORMAT} dial=<dial>`."
    if "Plan: complex" not in (line.strip() for line in lines):
        return
    headings = heading_error(lines)
    if headings:
        yield headings
    hashes = [match[1] for line in lines if (match := GEMINI.fullmatch(line.strip()))]
    if not hashes:
        yield f"Add a line `{GEMINI_FORMAT}` with the 64-character lowercase hexadecimal hash."
    elif not any(complete_gemini_receipt(Path(cwd) / ".fable-advisor" / "receipts", digest)
                 for digest in hashes):
        yield (f"In `{GEMINI_FORMAT}`, use the hash of a receipt at "
               "`.fable-advisor/receipts/<spec_hash>.json` with `error_class: complete` "
               "and either `lane: agy` or a `model` starting with `gemini-`.")


def evaluate(payload):
    lines = payload["tool_input"]["plan"].splitlines()
    errors = list(plan_errors(lines, payload.get("cwd")))
    if not errors:
        return {}
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": "fable-advisor plan gate: " + " ".join(errors),
    }}


def main():
    try:
        output = evaluate(json.loads(sys.stdin.buffer.read().decode("utf-8")))
    except Exception:
        print("fable-advisor plan gate skipped: unable to evaluate hook input (fail open)",
              file=sys.stderr)
        output = {}
    print(json.dumps(output))


if __name__ == "__main__":
    main()
