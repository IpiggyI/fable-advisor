#!/usr/bin/env python3
"""Process-boundary checks for the read-only telemetry audit."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-telemetry.py"
FIXTURES = Path(__file__).with_name("fixtures") / "telemetry"


class AuditTelemetryTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name)
        ledger = self.home / ".fable-advisor"
        ledger.mkdir()
        for name in ("telemetry.jsonl", "flags.jsonl"):
            shutil.copyfile(FIXTURES / name, ledger / name)
        self.projects = self.home / ".claude" / "projects"
        self.project = self.projects / "example-project"
        self.project.mkdir(parents=True)
        fixture = json.loads((FIXTURES / "transcripts.json").read_text(encoding="utf-8"))
        for name, records in fixture.items():
            path = self.project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if name.endswith(".jsonl"):
                content = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records)
            else:
                content = json.dumps(records, ensure_ascii=False)
            path.write_text(content, encoding="utf-8")

    def audit(self, *args):
        result = subprocess.run(
            [sys.executable, "-X", "utf8", str(SCRIPT), "--home", str(self.home),
             "--plan", ".claude-b=Pro", "--plan", "default=Team", *args],
            capture_output=True, encoding="utf-8", check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        return result.stdout

    def condition(self, report, plan, condition, count):
        group = re.search(rf"(?ms)^套餐 {plan}\n(.*?)(?=^套餐 |\Z)", report)
        self.assertIsNotNone(group, report)
        section = re.search(rf"(?ms)^{condition} [^\n]*：{count}$\n(.*?)(?=^\S|\Z)", group[1])
        self.assertIsNotNone(section, group[1])
        return section[1]

    def test_write_without_judgment_population_and_paths(self):
        report = self.audit()
        pro = self.condition(report, "Pro", "0038-1", 1)
        self.assertIn("example-hit", pro)
        self.assertIn("/home/example/proj-a/target.py", pro)
        self.assertIn("附件候选 /home/example/proj-a/candidate.py", pro)
        for excluded in ("example-skip", "outside.py", "pending/task.json"):
            self.assertNotIn(excluded, pro)
        team = self.condition(report, "Team", "0038-1", 1)
        self.assertIn("example-windows", team)
        self.assertNotIn("example-clear", team)
        self.assertNotIn("example-old", team)
        self.condition(report, "未标注", "0038-1", 0)

    def test_load_without_dispatch_ignores_host_advisor_and_old_sessions(self):
        report = self.audit()
        team = self.condition(report, "Team", "0038-3", 1)
        self.assertIn("example-empty", team)
        self.assertNotIn("example-clear", team)
        self.assertNotIn("example-old", team)
        self.condition(report, "Pro", "0038-3", 0)
        self.condition(report, "未标注", "0038-3", 0)
        self.assertIn("宿主 advisor 调用：1", report)

    def test_small_worker_counts_paths_lines_and_version(self):
        report = self.audit()
        team = self.condition(report, "Team", "0038-4", 1)
        self.assertIn("agent-tiny.jsonl", team)
        self.assertIn("写入 34 行", team)
        for excluded in ("agent-large", "agent-many", "agent-old"):
            self.assertNotIn(excluded, team)
        self.assertIn("NotebookEdit 的写入行数待定", team)
        pro = self.condition(report, "Pro", "0038-4", 1)
        self.assertIn("agent-skipped.jsonl", pro)

    def test_symlinked_projects_and_repeated_home_are_counted_once(self):
        sibling = self.home / ".claude-b"
        sibling.mkdir()
        try:
            (sibling / "projects").symlink_to(self.projects, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"当前环境无法创建目录符号链接：{error}")
        report = self.audit("--home", str(self.home))
        self.condition(report, "Pro", "0038-1", 1)
        self.condition(report, "Team", "0038-3", 1)
        self.condition(report, "Team", "0038-4", 1)
        self.assertIn("宿主 advisor 调用：1", report)

    def test_redact_hides_paths_in_evidence_and_free_text(self):
        report = self.audit("--redact", "--since", "2000-01-01")
        for leaked in (str(self.home), self.home.as_posix(), "/home/example/", "C:\\Example Projects", "Projects\\project-b"):
            self.assertNotIn(leaked, report)
        aliases = re.findall(r"(?<!也)查看 (<路径\d+>)", report)
        self.assertGreaterEqual(len(aliases), 2)
        self.assertEqual(len(set(aliases)), 1)
        self.assertIn(f"工作目录 {aliases[0]}", report)
        self.assertRegex(report, r"警告：<路径\d+> 的 cleanupPeriodDays")

    def test_cleanup_warning_for_explicit_and_default_retention(self):
        (self.home / ".claude" / "settings.json").write_text('{"cleanupPeriodDays": 1}', encoding="utf-8")
        sibling = self.home / ".claude-b"
        (sibling / "projects").mkdir(parents=True)
        report = self.audit("--since", "2000-01-01")
        self.assertIn(f"{self.home / '.claude'} 的 cleanupPeriodDays 为 1 天", report)
        self.assertIn(f"{sibling} 的 cleanupPeriodDays 为 30 天", report)
        self.assertNotIn("cleanupPeriodDays", self.audit())

    def test_manual_candidates_and_diagnostics(self):
        report = self.audit()
        self.assertIn("0038-6 需人工判定", report)
        self.condition(report, "Team", "0038-6", "未计算")
        self.assertIn("edited.py", self.condition(report, "Team", "0038-2", 1))
        self.assertIn("cli：4", report)
        self.assertIn("explorer=2 worker=0", self.condition(report, "Team", "0038-8", 4))
        self.assertIn("explorer=0 worker=1", self.condition(report, "Pro", "0038-8", 4))
        self.assertIn("example-unknown", self.condition(report, "未标注", "0038-8", 1))
        verdicts = self.condition(report, "Team", "0039-1", 1)
        for detail in ("REJECT 复查交付", "ACCEPT-WITH-REWORK spec-1", "随后首条输入 其他入口也要改"):
            self.assertIn(detail, verdicts)
        self.assertIn("建议 1 条", self.condition(report, "Team", "0039-2", 2))
        self.assertIn("spec-2", self.condition(report, "Team", "0038-5", 2))
        self.assertIn("spec-1", self.condition(report, "Pro", "0038-5", 1))
        self.condition(report, "Team", "0039-3", 1)
        self.condition(report, "Team", "0039-4", 2)
        for detail in ("route_gate 拒绝原因分布：1", "receipt_gate 拦截次数：1",
                       "会话记录中的钩子拒绝：1", "会话记录中的回执门拦截：1",
                       "runner_receipt error_class 分布：1", "未关联会话", "此前 example-clear", "此后 example-clear"):
            self.assertIn(detail, report)

    def test_repeatable_home_reads_the_second_home_without_writes(self):
        second = self.home / "example-second-home"
        data = second / ".fable-advisor"
        data.mkdir(parents=True)
        flag = {
            "v": 1, "event": "flag", "ts": "2026-12-06T01:00:00.000Z",
            "plugin_version": "7.0.0", "main_session_id": None, "cwd": "/home/example/other",
            "note": "第二个家目录的打点", "last_spec_hash": None,
        }
        path = data / "flags.jsonl"
        path.write_text(json.dumps(flag) + "\n", encoding="utf-8")
        before = {file.relative_to(self.home): file.read_bytes()
                  for file in self.home.rglob("*") if file.is_file()}
        report = self.audit("--home", str(second))
        self.assertIn("第二个家目录的打点", report)
        self.condition(report, "未标注", "0039-3", 2)
        after = {file.relative_to(self.home): file.read_bytes()
                 for file in self.home.rglob("*") if file.is_file()}
        self.assertEqual(before, after)

    def test_since_filters_evidence(self):
        report = self.audit("--since", "2026-12-07")
        for plan in ("Team", "Pro", "未标注"):
            for condition in ("0038-1", "0038-3", "0038-4", "0038-5", "0038-8", "0039-1", "0039-4"):
                self.condition(report, plan, condition, 0)
        self.assertNotIn("example-clear", report)
        self.assertNotIn("独立打点", report)


if __name__ == "__main__":
    unittest.main()
