#!/usr/bin/env python3
"""Character caps for the runtime docs the main session loads (ADR 0043 decision 10).

Each cap is the file's measured length when the cap was set, plus about 3 percent.
Raising a cap changes this table and records the reason in an ADR. The delegation
card's 3,000-character cap lives in tests/test_session_start.py.
"""
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORCHESTRATION = os.path.join(REPO_ROOT, "plugin", "skills", "orchestration")

CAPS = {
    "SKILL.md": 30500,
    "runners.md": 29900,
    "lanes-claude-code.md": 7200,
    "routing-profile.md": 5200,
}


def main():
    passed = 0
    failed = 0
    for name, cap in CAPS.items():
        with open(os.path.join(ORCHESTRATION, name), encoding="utf-8") as handle:
            length = len(handle.read())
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
