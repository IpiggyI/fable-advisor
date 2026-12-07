#!/usr/bin/env python3
"""Process-boundary tests for the home-directory telemetry ledger."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_route_gate import MODEL_ENV, agent_call, bash_call, send_call
from test_runner_contract import base_spec


PLUGIN = Path(__file__).resolve().parents[1] / "plugin"
VERSION = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_bytes())["version"]
NODE = shutil.which("node")
PRIVATE = "private-payload-marker"
REPORT = f"""**ACCEPT-WITH-REWORK.** REJECT
- **blocking**: {PRIVATE}
1. `suggestion`: {PRIVATE}
- blocking: A second finding.
This prose mentions blocking and suggestion without marking a finding.
"""
PRELOAD = """
const cp = require('node:child_process');
const spawn = cp.spawn;
cp.spawn = (command, args, options) => {
  if (command === 'git' || (command === 'codex' && args[0] === '--version')) {
    return spawn(process.execPath, ['-e', ''], { ...options, shell: false });
  }
  if (command === 'codex') {
    return spawn(process.execPath, ['-e', `
      process.stdin.resume();
      process.stdin.on('end', () => {
        console.log(JSON.stringify({type: 'thread.started', thread_id: 'lane-session'}));
        console.log(JSON.stringify({type: 'item.completed', item: {
          type: 'agent_message', text: process.env.TELEMETRY_TEST_REPORT,
        }}));
        console.log(JSON.stringify({type: 'turn.completed'}));
      });
    `], { ...options, shell: false });
  }
  return spawn(command, args, options);
};
require('node:module').syncBuiltinESMExports();
"""


class Telemetry(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.cwd = self.root / "work"
        self.cwd.mkdir()
        self.home = self.root / "home"
        self.home.mkdir()
        self.ledger = self.home / ".fable-advisor/telemetry.jsonl"
        self.env = os.environ.copy()
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home),
                        CLAUDE_PLUGIN_ROOT=str(PLUGIN), CLAUDE_CODE_ENTRYPOINT="cli")
        for key in (*MODEL_ENV, "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_SESSION_ID", "NODE_OPTIONS"):
            self.env.pop(key, None)
        preload = self.root / "preload.cjs"
        preload.write_text(PRELOAD, encoding="utf-8")
        self.env.update(NODE_OPTIONS=f'--require="{preload.as_posix()}"', TELEMETRY_TEST_REPORT=REPORT)

    def hook(self, name, payload, plugin=PLUGIN):
        if isinstance(payload, dict):
            payload = json.dumps(payload)
        return subprocess.run([sys.executable, str(plugin / "hooks" / f"{name}.py")],
                              cwd=self.cwd, env=self.env, input=payload.encode(),
                              capture_output=True, timeout=10)

    def node(self, script, *args):
        return subprocess.run([NODE, str(PLUGIN / "scripts" / f"{script}.mjs"),
                               *map(str, args), "--cwd", str(self.cwd)],
                              cwd=self.cwd, env=self.env, capture_output=True, timeout=15)

    def records(self):
        raw = self.ledger.read_bytes()
        self.assertNotIn(PRIVATE.encode(), raw)
        rows = raw.splitlines(keepends=True)
        for row in rows:
            self.assertLessEqual(len(row), 4096)
            self.assertTrue(row.endswith(b"\n"), row)
        return [json.loads(row.decode("utf-8")) for row in rows]

    def assert_record(self, record, event, *, plugin_version=VERSION, **expected):
        data = dict(record)
        self.assertEqual(data.pop("v"), 1)
        self.assertEqual(data.pop("event"), event)
        self.assertRegex(data.pop("ts"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")
        self.assertEqual(data.pop("plugin_version"), plugin_version)
        self.assertEqual(data, expected)

    def pending(self, name="job", content=b"{}"):
        file = self.cwd / ".fable-advisor/pending" / f"{name}.json"
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_bytes(content)
        return file, hashlib.sha256(content).hexdigest()

    def route_call(self):
        return agent_call(
            f"Route: role=worker tier=mainstay dial=sonnet-5-5[high] basis=key-difficulty ref={PRIVATE}\n"
            f"{PRIVATE}", "fable-advisor:worker-h", model="sonnet-5-5",
        )

    def runner(self, verification):
        spec = base_spec(mode="report", role="advisor", model="gpt-6.2-sol", effort="medium",
                         basis={"kind": "key-difficulty", "ref": PRIVATE},
                         objective=PRIVATE, verification=verification)
        file = self.cwd / "report.json"
        file.write_text(json.dumps(spec), encoding="utf-8")
        result = self.node("run-codex", "--spec", file)
        return result, json.loads(result.stdout), hashlib.sha256(file.read_bytes()).hexdigest()

    def batch(self, contracts=(), checks=()):
        manifest = self.cwd / "jobs.json"
        manifest.write_text(json.dumps({"contracts": list(contracts), "wide_checks": list(checks)}),
                            encoding="utf-8")
        result = self.node("run-batch", "--batch", manifest)
        receipt = self.cwd / ".fable-advisor/batches/jobs.receipt.json"
        return result, receipt.read_bytes()

    def test_session_start(self):
        payload = {"session_id": "hook-session", "source": "compact", "cwd": str(self.cwd)}
        self.env["CLAUDE_CONFIG_DIR"] = str(self.root / ".claude-test") + os.sep
        injected = self.hook("session-start", payload)
        self.assertIn("additionalContext", json.loads(injected.stdout)["hookSpecificOutput"])
        self.env.update(CLAUDE_CODE_ENTRYPOINT="sdk-test")
        self.assertEqual(json.loads(self.hook("session-start", payload).stdout), {})
        del self.env["CLAUDE_CONFIG_DIR"], self.env["CLAUDE_CODE_ENTRYPOINT"]
        self.assertEqual(json.loads(self.hook("session-start", "invalid JSON").stdout), {})
        injected, skipped, error = self.records()
        shared = dict(session_id="hook-session", cwd=str(self.cwd), source="compact",
                      config_dir=".claude-test")
        self.assert_record(injected, "session_start", entrypoint="cli", card="injected", **shared)
        self.assert_record(skipped, "session_start", entrypoint="sdk-test", card="skipped", **shared)
        self.assert_record(error, "session_start", session_id=None, cwd=None, source=None,
                           config_dir="default", entrypoint=None, card="error")

    def test_plugin_version_unreadable(self):
        plugin = self.root / "plugin"
        (plugin / "hooks").mkdir(parents=True)
        for name in ("session-start.py", "telemetry.py"):
            shutil.copy2(PLUGIN / "hooks" / name, plugin / "hooks" / name)
        self.env.update(CLAUDE_CODE_ENTRYPOINT="sdk-test")
        self.assertEqual(json.loads(self.hook("session-start", {}, plugin).stdout), {})
        row, = self.records()
        self.assert_record(row, "session_start", plugin_version=None, session_id=None, cwd=None,
                           source=None, config_dir="default", entrypoint="sdk-test", card="skipped")

    def test_route_gate(self):
        route = self.route_call()
        self.assertEqual(self.hook("route-gate", route).stdout, b"")
        self.hook("route-gate", agent_call("unrelated", "general-purpose"))
        self.hook("route-gate", send_call("person", "hello", None))
        target = "a0123456789abcdef"
        transcript = self.root / "session.jsonl"
        meta = transcript.with_suffix("") / "subagents" / f"agent-{target}.meta.json"
        meta.parent.mkdir(parents=True)
        meta.write_text(json.dumps({"agentType": "fable-advisor:worker-h", "model": "sonnet-5-5"}))
        self.assertEqual(self.hook("route-gate", send_call(
            target, route["tool_input"]["prompt"], str(transcript))).stdout, b"")
        self.hook("route-gate", send_call(target, None, str(transcript), notify=True))
        meta.unlink()
        missing = self.hook("route-gate", send_call(target, PRIVATE, str(transcript)))
        denied = json.loads(missing.stdout)["hookSpecificOutput"]
        self.assertEqual(denied["permissionDecision"], "deny")
        agent, send, unresolved = self.records()
        fields = dict(session_id="sess", subagent_type="fable-advisor:worker-h", role="worker",
                      tier="mainstay", dial="sonnet-5-5[high]", basis="key-difficulty",
                      decision="allow", reason=None)
        self.assert_record(agent, "route_gate", tool_name="Agent", **fields)
        self.assert_record(send, "route_gate", tool_name="SendMessage", **fields)
        self.assert_record(unresolved, "route_gate", session_id="sess", tool_name="SendMessage",
                           subagent_type=None, role=None, tier=None, dial=None, basis=None,
                           decision="deny", reason=f"target record agent-{target}.meta.json is missing; "
                           "use an active agent id in to or dispatch a fresh agent")

    def test_bash_polling_deny(self):
        denied = bash_call(f"node /p/run-codex.mjs --spec {PRIVATE} & sleep 30")
        denied["session_id"] = "bash-session"
        result = self.hook("route-gate", denied)
        decision = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        self.assertEqual(self.hook("route-gate", bash_call("node /p/run-codex.mjs")).stdout, b"")
        row, = self.records()
        self.assert_record(row, "route_gate", session_id="bash-session", tool_name="Bash",
                           subagent_type=None, role=None, tier=None, dial=None, basis=None,
                           decision="deny", reason=decision["permissionDecisionReason"].removeprefix(
                               "fable-advisor route gate: "))

    def test_receipt_gate(self):
        payload = {"session_id": "hook-session", "cwd": str(self.cwd)}
        (self.cwd / ".fable-advisor/pending").mkdir(parents=True)
        self.assertEqual(self.hook("receipt-gate", payload).returncode, 0)
        self.assertFalse(self.ledger.exists())
        _, digest = self.pending(content=PRIVATE.encode())
        self.assertEqual(self.hook("receipt-gate", payload).returncode, 2)
        receipts = self.cwd / ".fable-advisor/receipts"
        receipts.mkdir()
        (receipts / f"{digest}.json").write_text('{"error_class":"complete"}')
        self.assertEqual(self.hook("receipt-gate", payload).returncode, 0)
        block, allow = self.records()
        fields = dict(session_id="hook-session", cwd=str(self.cwd))
        self.assert_record(block, "receipt_gate", decision="block", blocked_specs=[digest], **fields)
        self.assert_record(allow, "receipt_gate", decision="allow", blocked_specs=[], **fields)

    def test_runner_receipt(self):
        for main_id, commands, passed, error in (
            ("main", [f"echo {PRIVATE}"], True, "complete"),
            (None, [], None, "complete"),
            (None, [f"echo {PRIVATE} && exit 7"], False, "verification_failed"),
        ):
            with self.subTest(verification=passed):
                if main_id:
                    self.env["CLAUDE_CODE_SESSION_ID"] = main_id
                else:
                    self.env.pop("CLAUDE_CODE_SESSION_ID", None)
                result, receipt, digest = self.runner(commands)
                self.assertEqual(result.returncode, int(error != "complete"), result.stderr)
                self.assertEqual(receipt["report"], REPORT)
                self.assert_record(self.records()[-1], "runner_receipt", main_session_id=main_id,
                                   spec_hash=digest, cwd=str(self.cwd), lane="codex",
                                   lane_session_id="lane-session", resumed_from=None, role="advisor",
                                   tier="mainstay", basis="key-difficulty", model_used="gpt-6.2-sol",
                                   effort="medium", mode="report", error_class=error,
                                   started_at=receipt["started_at"], finished_at=receipt["finished_at"],
                                   changed_files=[], verification_passed=passed, verdict="ACCEPT-WITH-REWORK",
                                   blocking_count=2, suggestion_count=1)
        self.assertEqual(len(self.records()), 3)

    def test_batch_receipt(self):
        for main_id in ("main", None):
            with self.subTest(main_session_id=main_id):
                if main_id:
                    self.env["CLAUDE_CODE_SESSION_ID"] = main_id
                else:
                    self.env.pop("CLAUDE_CODE_SESSION_ID", None)
                spec = base_spec(model="gpt-6.2-sol", effort="medium", verification=[f"echo {PRIVATE}"])
                pending, _ = self.pending(content=json.dumps(spec).encode())
                contract = dict(spec=pending.relative_to(self.cwd).as_posix(), runner="codex",
                                needs=[], isolate=False)
                wide = dict(name="wide", command=f"echo {PRIVATE}", covers=["job"])
                result, receipt = self.batch([contract], [wide])
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(receipt)["status"], "complete")
                runner, batch = self.records()[-2:]
                self.assertEqual((runner["event"], runner["main_session_id"]), ("runner_receipt", main_id))
                self.assertEqual(runner["verification_passed"], True)
                self.assertNotIn("verdict", runner)
                self.assert_record(batch, "batch_receipt", main_session_id=main_id, batch="jobs",
                                   status="complete", contracts=[{"id": "job", "error_class": "complete"}],
                                   wide_checks=[{"name": "wide", "status": "passed"}])
        self.assertEqual(len(self.records()), 4)

    def test_unwritable_location_preserves_outputs(self):
        self.pending()
        route = self.route_call()
        route["tool_input"]["prompt"] = "malformed"
        calls = [("session-start", {"cwd": str(self.cwd)}), ("route-gate", route),
                 ("receipt-gate", {"cwd": str(self.cwd)})]
        baseline_hooks = [self.hook(*call) for call in calls]
        self.assertEqual([r.returncode for r in baseline_hooks], [0, 0, 2])
        self.assertEqual(json.loads(baseline_hooks[1].stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
        baseline_batch, batch_receipt = self.batch(checks=[dict(name="wide", command="exit 7", covers=[])])
        baseline_run, runner_receipt, _ = self.runner([])
        self.assertEqual(baseline_batch.returncode, 1)
        self.assertEqual(baseline_run.returncode, 0)
        self.ledger.unlink()
        self.ledger.mkdir()
        for home_is_file in (False, True):
            with self.subTest(home_is_file=home_is_file):
                if home_is_file:
                    self.ledger.rmdir()
                    self.ledger.parent.rmdir()
                    self.ledger.parent.write_text("")
                for call, baseline in zip(calls, baseline_hooks):
                    self.assert_same_process(baseline, self.hook(*call))
                result, receipt = self.batch(checks=[dict(name="wide", command="exit 7", covers=[])])
                self.assert_same_process(baseline_batch, result)
                self.assertEqual(receipt, batch_receipt)
                result, receipt, _ = self.runner([])
                self.assert_same_process(baseline_run, result, compare_stdout=False)
                timings = ("started_at", "finished_at", "lane_finished_at", "max_idle_ms", "end_to_close_ms")
                for field in timings:
                    self.assertIsNotNone(receipt.pop(field))
                self.assertEqual(receipt, {key: value for key, value in runner_receipt.items()
                                           if key not in timings})

    def test_hook_telemetry_exceptions_preserve_decisions(self):
        self.pending()
        plugin = self.root / "plugin"
        shutil.copytree(PLUGIN, plugin)
        self.env["CLAUDE_PLUGIN_ROOT"] = str(plugin)
        route = self.route_call()
        route["tool_input"]["prompt"] = "Route: malformed"
        payload = {"cwd": str(self.cwd)}
        calls = [("session-start", payload), ("route-gate", route), ("receipt-gate", payload)]
        baseline = [self.hook(*call, plugin=plugin) for call in calls]
        self.assertEqual([result.returncode for result in baseline], [0, 0, 2])
        self.assertIn("additionalContext", json.loads(baseline[0].stdout)["hookSpecificOutput"])
        denied = json.loads(baseline[1].stdout)["hookSpecificOutput"]
        self.assertEqual(denied["permissionDecision"], "deny")
        self.assertIn("route line is malformed", denied["permissionDecisionReason"])
        self.assertIn(b"job.json (no receipt)", baseline[2].stderr)
        ledger = self.ledger.read_bytes()
        writer = plugin / "hooks/telemetry.py"

        for source in (None, 'raise RuntimeError("import failure")\n', "raise SystemExit(7)\n",
                       'def append_event(*args, **kwargs):\n    raise RuntimeError("append failure")\n'):
            if source is None:
                writer.unlink()
            else:
                writer.write_text(source, encoding="utf-8")
            for call, expected in zip(calls, baseline):
                with self.subTest(hook=call[0], writer=source):
                    self.assert_same_process(expected, self.hook(*call, plugin=plugin))
            self.assertEqual(self.ledger.read_bytes(), ledger)

    def assert_same_process(self, baseline, failed, *, compare_stdout=True):
        self.assertEqual(failed.returncode, baseline.returncode)
        if compare_stdout:
            self.assertEqual(failed.stdout, baseline.stdout)
        self.assertTrue(failed.stderr.startswith(baseline.stderr), failed.stderr)
        extra = failed.stderr[len(baseline.stderr):].strip().splitlines()
        self.assertEqual(len(extra), 1, failed.stderr)
        self.assertIn(b"telemetry append failed", extra[0])

    def test_truncation(self):
        hashes = [self.pending(f"{index:03}", str(index).encode())[1] for index in range(90)]
        self.assertEqual(self.hook("receipt-gate", {"cwd": str(self.cwd)}).returncode, 2)
        row = self.records()[-1]
        self.assertEqual(row["truncated"], ["blocked_specs"])
        kept = row["blocked_specs"]
        self.assertTrue(0 < len(kept) < len(hashes))
        self.assertEqual(kept, hashes[:len(kept)])

        route = self.route_call()
        route["tool_input"]["prompt"] = "Route: role=worker tier=mainstay dial=" + "汉😀" * 800
        result = self.hook("route-gate", route)
        original_reason = json.loads(result.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
        row = self.records()[-1]
        self.assertEqual(row["truncated"], ["reason", "dial"])
        self.assertTrue(original_reason.removeprefix("fable-advisor route gate: ").startswith(row["reason"]))
        self.assertTrue(row["dial"])

        contracts = [dict(spec=f"{'汉' * 20}-{i}.json") for i in range(90)]
        result, _ = self.batch(contracts)
        self.assertEqual(result.returncode, 1)
        row = self.records()[-1]
        self.assertEqual(row["truncated"], ["contracts"])
        kept = row["contracts"]
        self.assertTrue(0 < len(kept) < len(contracts))
        self.assertEqual(kept, [{"id": Path(c["spec"]).stem, "error_class": "batch_invalid"}
                                for c in contracts[:len(kept)]])

        self.env["CLAUDE_CODE_SESSION_ID"] = "汉😀" * 700
        result, _ = self.batch()
        self.assertEqual(result.returncode, 0, result.stderr)
        row = self.records()[-1]
        self.assertEqual(row["truncated"], ["main_session_id"])
        self.assertTrue(row["main_session_id"])
        self.assertTrue(self.env["CLAUDE_CODE_SESSION_ID"].startswith(row["main_session_id"]))


if __name__ == "__main__":
    unittest.main()
