#!/usr/bin/env python3
"""Exercise the plan format gate at the hook boundary."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HOOK = Path(__file__).resolve().parents[1] / "plugin/hooks/plan-gate.py"
SELF = "Unit: patch who=self basis=local patch"
WORKER = "Unit: patch who=worker basis=implementation"
DIGEST = "ab" * 32
HEADINGS = ("## 一致", "## 采纳", "## 未采纳", "## 拍板")
PRIVATE = "private-plan-marker"


class PlanGate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cwd = self.root / "project"
        self.receipts = self.cwd / ".fable-advisor" / "receipts"
        self.receipts.mkdir(parents=True)
        home = self.root / "home"
        home.mkdir()
        self.env = dict(os.environ, HOME=str(home), USERPROFILE=str(home),
                        PYTHONDONTWRITEBYTECODE="1")

    def run_hook(self, plan=None, *, raw=None):
        if raw is None:
            raw = json.dumps({
                "cwd": str(self.cwd), "tool_name": "ExitPlanMode",
                "tool_input": {"plan": plan, "planFilePath": str(self.root / "plan.md")},
            }, ensure_ascii=False).encode("utf-8")
        result = subprocess.run([sys.executable, str(HOOK)], input=raw, cwd=self.root, env=self.env,
                                capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(PRIVATE.encode(), result.stdout + result.stderr)
        return json.loads(result.stdout), result.stderr

    def deny(self, plan, *instructions):
        output, error = self.run_hook(plan)
        self.assertEqual(error, b"")
        result = output["hookSpecificOutput"]
        self.assertEqual(result["hookEventName"], "PreToolUse")
        self.assertEqual(result["permissionDecision"], "deny")
        for instruction in instructions:
            self.assertIn(instruction, result["permissionDecisionReason"])
        return result["permissionDecisionReason"]

    def complex_plan(self, headings=HEADINGS, gemini=f"Gemini: {DIGEST}"):
        return "\n".join((SELF, "Plan: complex", *headings, gemini))

    def write_receipt(self, **fields):
        (self.receipts / f"{DIGEST}.json").write_text(json.dumps(fields), encoding="utf-8")

    def test_requires_exact_assignment_and_nonself_dial(self):
        self.deny(PRIVATE, "Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>")
        self.deny("Unit: patch who=worker", "basis=<basis>")
        self.deny(f"{SELF}\n{WORKER}", "dial=<dial>")
        self.deny(f"{SELF}\n{WORKER} dial=", "dial=<dial>")
        for who in ("explorer", "worker", "advisor"):
            with self.subTest(who=who):
                unit = f"Unit: patch who={who} basis=implementation dial=gpt-6.3-astra[medium]"
                self.assertEqual(self.run_hook(f"{SELF}\n{unit}"), ({}, b""))
        self.assertEqual(self.run_hook(f"{SELF}\nDiscuss Plan: complex with the user."), ({}, b""))

    def test_each_heading_is_required_in_four_distinct_markdown_lines(self):
        self.write_receipt(lane="agy", error_class="complete")
        for index, heading in enumerate(("## 一致", "## 采纳", "## 排除", "## 分歧")):
            with self.subTest(heading=heading):
                self.deny(self.complex_plan(HEADINGS[:index] + HEADINGS[index + 1:]), heading)
        self.deny(self.complex_plan(("## 一致 采纳 排除 分歧", "## one", "## two", "## three")),
                  "four separate Markdown headings")
        self.deny(self.complex_plan(("一致", *HEADINGS[1:])), "## 一致")
        self.assertEqual(self.run_hook(self.complex_plan(("## 一致 采纳", "## 一致",
                                                         "## 排除", "## 分歧"))), ({}, b""))

    def test_requires_valid_gemini_hash_and_complete_local_receipt(self):
        for marker in ("", "Gemini: ../elsewhere", "Gemini: aa", f"prefix Gemini: {DIGEST}"):
            with self.subTest(marker=marker):
                self.deny(self.complex_plan(gemini=marker), "Gemini: <spec_hash>", "64-character")
        wrong_root = self.root / ".fable-advisor" / "receipts"
        wrong_root.mkdir(parents=True)
        (wrong_root / f"{DIGEST}.json").write_text('{"lane":"agy","error_class":"complete"}')
        self.deny(self.complex_plan(), ".fable-advisor/receipts/<spec_hash>.json")
        (self.receipts / f"{DIGEST}.json").write_text(PRIVATE)
        self.deny(self.complex_plan(), "error_class: complete", "lane: agy")
        for fields in ({"lane": "agy", "error_class": "timeout"},
                       {"lane": "codex", "model": "gpt-6.3-astra", "error_class": "complete"},
                       {"model": "gemini-example", "error_class": "timeout"}):
            with self.subTest(fields=fields):
                self.write_receipt(**fields)
                self.deny(self.complex_plan(), "Gemini: <spec_hash>", "error_class: complete")
        for fields in ({"lane": "agy"}, {"model": "gemini-example"}):
            with self.subTest(fields=fields):
                self.write_receipt(error_class="complete", **fields)
                self.assertEqual(self.run_hook(self.complex_plan()), ({}, b""))

    def test_malformed_input_fails_open_with_one_diagnostic(self):
        for raw in (b"{invalid", b"\xff", b"{}", b'{"tool_input":{"plan":null}}'):
            with self.subTest(raw=raw):
                output, error = self.run_hook(raw=raw)
                self.assertEqual(output, {})
                self.assertEqual(len(error.splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
