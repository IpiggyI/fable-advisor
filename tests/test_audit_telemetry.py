#!/usr/bin/env python3
"""Process-boundary checks for the read-only telemetry audit."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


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
        group = self.plan(report, plan)
        section = re.search(rf"(?ms)^{condition} [^\n]*：{count}$\n(.*?)(?=^\S|\Z)", group)
        self.assertIsNotNone(section, group)
        return section[1]

    def plan(self, report, plan):
        group = re.search(rf"(?ms)^套餐 {plan}\n(.*?)(?=^套餐 |\Z)", report)
        self.assertIsNotNone(group, report)
        return group[1]

    def event(self, event, ts, *, home=None, **fields):
        directory = (home or self.home) / ".fable-advisor"
        directory.mkdir(exist_ok=True, parents=True)
        ledger = directory / ("flags.jsonl" if event == "flag" else "telemetry.jsonl")
        with ledger.open("a", encoding="utf-8") as output:
            output.write(json.dumps(dict(v=1, event=event, ts=ts, **fields)) + "\n")

    def assistant(self, session, ts, *content, cwd="/example/workspace"):
        with (self.project / f"{session}.jsonl").open("a", encoding="utf-8") as transcript:
            record = dict(type="assistant", timestamp=ts, cwd=cwd, message=dict(content=content))
            transcript.write(json.dumps(record) + "\n")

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

    def test_legacy_judgment_path_scope(self):
        now = "2026-12-10T01:00:00Z"
        cwd = "/tmp/example-workspace"
        for session in ("no-judgment", "self-judgment"):
            self.event("session_start", now, session_id=session, cwd=cwd, config_dir="default",
                       plugin_version="7.1.0", card="injected")
            if session == "self-judgment":
                self.assistant(session, now, dict(type="text", text="Unit: local who=self basis=edit"), cwd=cwd)
            for path in (".scratch/local.py", ".memory/note.py", "temp/output.py",
                         ".fable-advisor/exclude.py", "../outside-scope.py"):
                self.assistant(session, now, dict(type="tool_use", name="Edit", input=dict(file_path=path)), cwd=cwd)
        report = self.audit("--since", "2026-12-10")
        evidence = self.condition(report, "Team", "0038-1", 1)
        for path in (".scratch/local.py", ".memory/note.py", "temp/output.py"):
            self.assertIn(f"{cwd}/{path}", evidence)
        self.assertNotIn("exclude.py", evidence)
        self.assertNotIn("outside-scope.py", evidence)
        evidence = self.condition(report, "Team", "0038-2", 1)
        for path in (".scratch/local.py", ".memory/note.py", "temp/output.py",
                     ".fable-advisor/exclude.py", "../outside-scope.py"):
            self.assertIn(path, evidence)
        self.condition(report, "Team", "0045-7", 0)

    def test_host_advisor_is_not_a_dispatch(self):
        team = self.condition(self.audit(), "Team", "0038-3", 1)
        self.assertIn("example-empty", team)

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

    def test_since_prefilters_before_opening_transcripts(self):
        old = datetime(2026, 11, 1, tzinfo=timezone.utc).timestamp()
        for session in ("skip-old", "keep-ledger", "keep-flag", "keep-child"):
            path = self.project / f"{session}.jsonl"
            path.write_text("malformed transcript\n", encoding="utf-8")
            os.utime(path, (old, old))
        self.event("session_start", "2026-12-10T10:00:00Z", session_id="keep-ledger",
                   plugin_version="7.1.0", card="injected", config_dir="default")
        # Ledger rows from a later --home must be available before scanning any transcripts.
        second = self.home / "second-home"
        self.event("flag", "2026-12-09T00:00:00Z", home=second, main_session_id="keep-flag")
        subagents = self.project / "keep-child/subagents"
        subagents.mkdir(parents=True)
        meta = subagents / "agent-example.meta.json"
        meta.write_text("{}", encoding="utf-8")
        boundary = datetime(2026, 12, 9, tzinfo=timezone.utc).timestamp()
        os.utime(meta, (boundary, boundary))
        os.utime(subagents, (old, old))

        report = self.audit("--since", "2026-12-10", "--home", str(second))
        self.assertNotIn("skip-old.jsonl", report)
        for session in ("keep-ledger", "keep-flag", "keep-child"):
            self.assertIn(f"无法读取 JSON 记录 {self.project / (session + '.jsonl')}:1", report)
        self.assertIn(f"无法读取 JSON 记录 {self.project / 'skip-old.jsonl'}:1", self.audit())

    def test_since_skips_path_resolution_for_old_transcripts(self):
        path = self.project / "skip-resolution.jsonl"
        path.write_text("{}\n", encoding="utf-8")
        old = datetime(2026, 11, 1, tzinfo=timezone.utc).timestamp()
        os.utime(path, (old, old))
        audit = runpy.run_path(str(SCRIPT))
        out = audit["Output"](False)
        cutoff = audit["since_date"]("2026-12-10")
        resolve, scandir = Path.resolve, os.scandir
        resolved, scanned = [], []

        def record_resolve(path, *args, **kwargs):
            resolved.append(path)
            return resolve(path, *args, **kwargs)

        def record_scan(path):
            scanned.append(Path(path))
            return scandir(path)

        with patch.object(Path, "resolve", record_resolve), patch.object(os, "scandir", record_scan):
            with patch.object(out, "line"):
                sessions, _ = audit["read_homes"]([self.home, self.home], cutoff, out)
        self.assertNotIn(path.stem, sessions)
        self.assertNotIn(path, resolved)
        self.assertEqual(resolved.count(self.projects), 1)
        self.assertEqual(scanned.count(self.project), 1)
        self.assertNotIn(path.with_suffix("") / "subagents", scanned)

    def test_edit_gate_summary_and_conversion(self):
        def gate(second, session, decision, reason, **fields):
            self.event("edit_gate", f"2026-12-10T01:00:{second:02}Z", session_id=session,
                       decision=decision, reason_code=reason, **fields)

        def judge(second, session, basis):
            self.assistant(session, f"2026-12-10T01:00:{second:02}Z",
                           dict(type="text", text=f"Unit: demo who=self basis={basis}"))

        for session, config in (("gate-team", "default"), ("gate-pro", ".claude-b")):
            self.event("session_start", "2026-12-09T12:00:00Z", session_id=session, config_dir=config,
                       plugin_version="7.1.0", card="injected")
        gate(1, "gate-team", "deny", "missing_unit")
        judge(2, "gate-team", "programming")
        gate(3, "gate-team", "deny", "readonly_unit")
        judge(4, "gate-team", "programming")
        gate(5, "gate-team", "allow_after_deny", "unrejudged_after_gate")
        judge(6, "gate-team", "programming")
        gate(7, "gate-team", "deny", "unrejudged_after_gate")
        gate(8, "gate-team", "allow_after_deny", None, false_positive=True)
        judge(9, "gate-team", "read-only")
        gate(10, "gate-pro", "deny", "missing_unit")
        judge(11, "gate-pro", "programming")
        self.event("edit_gate", "2026-12-09T11:00:00Z", session_id="gate-team",
                   decision="allow_after_deny", reason_code="missing_unit")
        self.event("edit_gate", "2026-12-09T11:00:01Z", session_id="gate-team",
                   decision="deny", reason_code="missing_unit")

        report = self.audit("--since", "2026-12-10", "--redact")
        team = self.plan(report, "Team")
        for detail in ("edit_gate deny 次数：3", "edit_gate allow_after_deny 次数：2",
                       "edit_gate deny reason_code 分布：3", "missing_unit：1", "readonly_unit：1",
                       "unrejudged_after_gate：1", "edit_gate 被拒后转化率：33.3%（1/3）"):
            self.assertIn(detail, team)
        self.assertIn("unrejudged_after_gate", self.condition(report, "Team", "0045-2", 1))
        self.condition(report, "Team", "0045-8", 1)
        self.condition(report, "Pro", "0045-2", 0)
        self.assertIn("edit_gate 被拒后转化率：100.0%（1/1）", self.plan(report, "Pro"))
        self.assertNotIn(str(self.home), report)

    def test_agy_summary_is_scoped_to_lane_plan_and_since(self):
        for session, config in (("agy-team", "default"), ("agy-pro", ".claude-b")):
            self.event("session_start", "2026-12-09T12:00:00Z", session_id=session, config_dir=config,
                       plugin_version="7.1.0", card="injected")
        for spec, error in (("write", "unexpected_diff"), ("edit", "unexpected_diff"), ("risk", "account_blocked")):
            self.event("runner_receipt", "2026-12-10T01:00:00Z", main_session_id="agy-team", lane="agy",
                       spec_hash=spec, error_class=error)
        self.event("runner_receipt", "2026-12-10T01:00:00Z", main_session_id="agy-team", lane="agy",
                   spec_hash="legacy-overlap", error_class="complete", real_tree_overlap=["src/example.py"])
        self.event("runner_receipt", "2026-12-10T01:00:00Z", main_session_id="agy-team", lane="codex",
                   spec_hash="other-lane", error_class="unexpected_diff")
        self.event("runner_receipt", "2026-12-09T01:00:00Z", main_session_id="agy-team", lane="agy",
                   spec_hash="old-agy", error_class="unexpected_diff")
        self.event("runner_receipt", "2026-12-10T01:00:00Z", main_session_id="agy-pro", lane="agy",
                   spec_hash="pro-spec", error_class="account_blocked")

        args = ("--since", "2026-12-10")
        report = self.audit(*args)
        changes = self.condition(report, "Team", "0045-4", 2)
        self.assertIn("契约 write，error_class=unexpected_diff", changes)
        self.assertIn("契约 edit，error_class=unexpected_diff", changes)
        self.assertIn("契约 risk", self.condition(report, "Team", "0045-5", 1))
        self.assertIn("契约 pro-spec", self.condition(report, "Pro", "0045-5", 1))
        team = self.plan(report, "Team")
        self.assertIn("0045-4 agy 触发写入检测：2", team)
        self.assertIn("agy 派发次数：4", team)
        self.assertRegex(team, r"(?s)agy error_class 分布：4\n  account_blocked：1.*?complete：1.*?unexpected_diff：2")
        masked = self.audit(*args, "--redact")
        self.condition(masked, "Team", "0045-4", 2)
        self.assertNotIn("src/example.py", masked)
        self.assertNotIn(str(self.home), masked)

    def test_delivery_candidates_exclude_exempt_paths_and_plugin_advisors(self):
        now = "2026-12-10T01:00:00Z"
        for session, version in (
            ("review-needed", "7.1.0"), ("claude-advised", "7.1.0"), ("agy-advised", "7.1.0"),
            ("exempt-only", "7.1.0"), ("old-version", "7.0.0"), ("prerelease", "7.1.0-beta.1"),
        ):
            self.event("session_start", now, session_id=session, config_dir=".claude-b",
                       cwd="/example/workspace", plugin_version=version, card="injected")
            if session != "exempt-only":
                self.assistant(session, now, dict(type="tool_use", name="Edit",
                                                input=dict(file_path=f"src/{session}.py")))
        for exempt in (".scratch/exempt.py", ".memory/exempt.py", ".fable-advisor/exempt.py",
                       ".trellis/exempt.py", ".claude-demo/plans/exempt.py",
                       ".claude/projects/example/memory/exempt.py", "Temp/exempt.py",
                       "scratchpad/exempt.py", "/outside/exempt.py", "/tmp/exempt.py"):
            for session in ("exempt-only", "review-needed"):
                self.assistant(session, now, dict(type="tool_use", name="Edit", input=dict(file_path=exempt)))
        self.assistant("claude-advised", now, dict(type="tool_use", name="Agent", id="review",
                                                   input=dict(subagent_type="fable-advisor:advisor-h")))
        self.assistant("review-needed", now, dict(type="server_tool_use", name="advisor"))
        self.event("runner_receipt", now, main_session_id="agy-advised", lane="agy", role="advisor")
        self.assistant("review-needed", "2026-12-09T12:00:00Z",
                       dict(type="tool_use", name="Edit", input=dict(file_path="src/old-edit.py")))

        args = ("--since", "2026-12-10")
        candidates = self.condition(self.audit(*args), "Pro", "0045-7", 1)
        self.assertIn("/example/workspace/src/review-needed.py", candidates)
        for excluded in ("exempt.py", "claude-advised", "agy-advised", "old-version", "prerelease", "old-edit.py"):
            self.assertNotIn(excluded, candidates)
        candidates = self.condition(self.audit(*args, "--redact"), "Pro", "0045-7", 1)
        self.assertRegex(candidates, r"<路径\d+>:\d+ <路径\d+>")
        self.assertNotIn("/example/workspace", candidates)

    def test_bash_write_spot_check_lists_sessions_and_unresolved_targets(self):
        now = "2026-12-10T01:00:00Z"
        writes = (
            ("sed -i 's/old/new/' src/sed.py", "src/sed.py"),
            ("perl -i -pe 's/old/new/' src/perl.py", "src/perl.py"),
            ("printf line | tee 'src/tee path.py' >/dev/null", "src/tee path.py"),
            ("printf line > src/create.py; printf line >> src/append.py", "src/create.py"),
            ("""python3 -c 'open("src/open.py", "w").write("x")'""", "src/open.py"),
            ("""python3 - <<'PY'\nPath("src/path.py").write_text("x")\nPY""", "src/path.py"),
            ("""node -e 'fs.writeFile("src/node.py", data, callback)'""", "src/node.py"),
            ('printf line > "$DESTINATION"', "目标未解析"),
        )
        for session, config in (("bash-edits", ".claude-b"), ("bash-exempt", ".claude-b")):
            self.event("session_start", now, session_id=session, config_dir=config, plugin_version="7.1.0")
        for command, _ in writes:
            self.assistant("bash-edits", now, dict(type="tool_use", name="Bash", input=dict(command=command)))
        for command in ("printf line >/dev/null", "printf line > .scratch/coordination.py",
                        "printf line > /example/outside.py", "echo 'value > path'",
                        """python -c 'open("read-only.py", "r")'""",
                        """python3 - <<'PY'\ntotal, limit = 1, 2\nif total > limit:\n    print(total)\nPY"""):
            self.assistant("bash-exempt", now, dict(type="tool_use", name="Bash", input=dict(command=command)))
        self.assistant("bash-edits", "2026-12-09T12:00:00Z",
                       dict(type="tool_use", name="Bash", input=dict(command="echo line > old-bash.py")))
        args = ("--since", "2026-12-10")
        report = self.audit(*args)
        evidence = self.condition(report, "Pro", "Bash", 1)
        self.condition(report, "Team", "Bash", 0)
        self.condition(report, "Pro", "0045-7", 0)
        for path in ("src/append.py", *(path for _, path in writes)):
            self.assertIn(path, evidence)
        self.assertNotIn("old-bash.py", evidence)
        self.assertNotIn("bash-exempt", evidence)
        masked = self.audit(*args, "--redact")
        evidence = self.condition(masked, "Pro", "Bash", 1)
        self.assertNotIn("/example/workspace", masked)
        self.assertNotIn(str(self.home), masked)
        self.assertNotIn("tee path.py", masked)
        self.assertIn("目标未解析", evidence)


if __name__ == "__main__":
    unittest.main()
