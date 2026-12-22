#!/usr/bin/env python3
"""Character caps for runtime docs and README.md (ADR 0044 decision 8, ADR 0053).

The caps are set before trimming. Never raise a cap from a measurement.
The delegation card's 3,000-character cap lives in tests/test_session_start.py.
"""
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORCHESTRATION = os.path.join(REPO_ROOT, "plugin", "skills", "orchestration")

CAPS = {
    "SKILL.md": 25000,
    "runners.md": 12500,
    "lanes-claude-code.md": 3000,
    "routing-profile.md": 4600,
    "plan-gate.md": 4700,
    "agy-lane.md": 4500,
    "README.md": 34000,
}


def main():
    passed = 0
    failed = 0
    for name, cap in CAPS.items():
        try:
            root = REPO_ROOT if name == "README.md" else ORCHESTRATION
            with open(os.path.join(root, name), encoding="utf-8") as handle:
                length = len(handle.read())
        except FileNotFoundError:
            print("FAIL  %s: file is missing" % name)
            failed += 1
            continue
        if length <= cap:
            print("PASS  %s: %d characters (cap %d)" % (name, length, cap))
            passed += 1
        else:
            print("FAIL  %s: %d characters exceeds cap %d" % (name, length, cap))
            failed += 1
    total = passed + failed
    print("%d/%d passed, %d failed" % (passed, total, failed))
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()
