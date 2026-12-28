#!/usr/bin/env python3
"""Exercise run-agy with a PATH fixture and an isolated home and work tree."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest


PLUGIN = Path(__file__).resolve().parents[1] / "plugin"
NODE = shutil.which("node")
MODEL = "gemini-4-neon"
BASE = dict(objective="Review the plan", files=["tracked.txt"], interfaces="", constraints="",
            role="advisor", mode="report", tier="mainstay", model=MODEL, effort="high")
FAKE_AGY = r'''
import json, os, re, sys, time
from pathlib import Path
args = sys.argv[1:]
cwd = Path.cwd()
root = Path(os.environ["AGY_TEST_DIR"])
mode = os.environ.get("AGY_TEST_MODE", "report")
prompt = args[-1].removeprefix("-p=")
prompt_file = None
if prompt.startswith("Read the UTF-8 task prompt at "):
    prompt_file = prompt.removeprefix("Read the UTF-8 task prompt at ").removesuffix(" and follow its instructions.")
    prompt = Path(prompt_file).read_text(encoding="utf-8")
log = dict(cwd=str(cwd), args=args[:-1], prompt=prompt, prompt_file=prompt_file,
           fixture_env=sorted(name for name in os.environ if name.upper() in {
               "CLAUDE_X", "CODEX_X", "ANTIGRAVITY_X", "FABLE_LANE_ACTIVE",
           }), fixture_key=os.environ.get("FOO_API_KEY") == "fixture",
           active=os.environ.get("FABLE_LANE_ACTIVE"), python_utf8=os.environ.get("PYTHONUTF8"),
           python_encoding=os.environ.get("PYTHONIOENCODING"))
with (root / "calls.jsonl").open("a", encoding="utf-8") as file:
    file.write(json.dumps(log) + "\n")

duration = args[args.index("--print-timeout") + 1]
if not re.fullmatch(r"\d+(?:\.\d+)?s", duration):
    print(f'invalid value "{duration}" for flag -print-timeout: expected a duration in seconds', file=sys.stderr)
    sys.exit(2)

def emit(**event):
    print(json.dumps(event), flush=True)

step_index = 0

def tool(name, *, output="", **parameters):
    global step_index
    step = dict(conversation_id=conversation, step_index=step_index, step_type="tool", tool_name=name)
    info = dict(name=name, parameters=parameters)
    emit(event="step_update", step_update=dict(step, state="ACTIVE", tool_info=info))
    emit(event="step_update", step_update=dict(step, state="DONE", tool_info=dict(info, output=output)))
    step_index += 1

def result(response, status="SUCCESS"):
    emit(event="result", result=dict(conversation_id=conversation, status=status, response=response,
                                    duration_seconds=1, num_turns=1, usage={}))

if mode == "blocked":
    print("violation of Terms", file=sys.stderr, flush=True)
    time.sleep(30)
    sys.exit(1)
if mode == "denied":
    emit(event="error", detail={"message": "PERMISSION_DENIED"})
    sys.exit(2)
if mode == "login":
    print("You are not logged in. Please sign in.", file=sys.stderr)
    sys.exit(1)
if mode == "plain_login":
    print("Please sign in before running agy.", flush=True)
    sys.exit(1)
if mode == "failed":
    sys.exit(3)
if mode == "idle":
    time.sleep(30)
    sys.exit(1)
conversation = "new-resumed-session" if "--conversation" in args else "first-session"
if mode == "stream_sample":
    sample_id = "sample-session"
    step = dict(conversation_id=sample_id)
    read = dict(step, step_index=2, step_type="tool", tool_name="read_file")
    info = dict(name="read_file", parameters={"Path": str(cwd / "notes.md")})
    usage = dict(input_tokens=10, output_tokens=2, thinking_tokens=1, cache_read_tokens=0, total_tokens=12)
    emit(event="init", conversation_id=sample_id, init=dict(model="gemini-4-neon", cwd=str(cwd),
         tools=["view_file"], permission_mode="always-proceed"))
    emit(event="step_update", step_update=dict(step, step_index=0, state="DONE", step_type="user_input"))
    emit(event="step_update", step_update=dict(step, step_index=1, state="DONE", step_type="agent_response",
         duration_seconds=0.1, usage=usage))
    emit(event="step_update", step_update=dict(read, state="ACTIVE", tool_info=info))
    emit(event="step_update", step_update=dict(read, state="DONE", duration_seconds=0.1,
         tool_info=dict(info, output="1 lines, 6 bytes")))
    emit(event="step_update", step_update=dict(step, step_index=3, state="ACTIVE", step_type="agent_response",
         text_delta="hello"))
    emit(event="step_update", step_update=dict(step, step_index=3, state="DONE", step_type="agent_response",
         text_delta="\n", duration_seconds=0.1, usage=usage))
    emit(event="result", result=dict(conversation_id=sample_id, status="SUCCESS", response="hello\n",
         duration_seconds=0.3, num_turns=1, usage=usage))
    sys.exit(0)
emit(event="init", conversation_id=conversation, init=dict(model="gemini-4-neon", cwd=str(cwd),
     tools=["view_file", "write_to_file", "replace_file_content"]))
if mode in ("outside_wait", "inside_wait"):
    location = root / "outside.txt" if mode == "outside_wait" else cwd / "tracked.txt"
    tool("write_file", Path=str(location))
    (root / "write-emitted").touch()
if mode in ("wait", "outside_wait", "inside_wait"):
    time.sleep(10)
    sys.exit(1)
if mode == "busy":
    for _ in range(100):
        tool("read_file", Path=str(cwd / "tracked.txt"))
        time.sleep(0.05)
if mode == "inside":
    tool("write_file", Path=str(cwd / "new file"))
if mode == "missing_path":
    tool("edit_file")
if mode == "unknown_tools":
    tool("read_file", Path=str(cwd / "tracked.txt"))
    tool("custom_tool")
    tool("custom_tool")
    tool("write_to_file")
if mode == "outside":
    tool("write_file", Path=str(root / "outside.txt"))
if mode == "outside_edit":
    tool("edit_file", Path=str(root / "outside.txt"))
if mode == "tool_updates":
    for index, state, kind, command in ((0, "ACTIVE", "tool", "first"),
                                        (0, "DONE", "tool", "duplicate"),
                                        (1, "DONE", "agent_response", "not a tool"),
                                        (2, "DONE", "tool", "first")):
        emit(event="step_update", step_update=dict(conversation_id=conversation, step_index=index,
             state=state, step_type=kind, tool_name="run_command",
             tool_info=dict(name="run_command", parameters={"CommandLine": command})))
if mode in ("blocked_after_write", "login_after_write"):
    tool("edit_file", Path=str(cwd / "tracked.txt"))
    emit(event="error", message="PERMISSION_DENIED" if mode == "blocked_after_write" else "Please sign in.")
    sys.exit(1)
if mode == "empty":
    result(" \n ")
elif mode == "error_words_in_content":
    words = "PERMISSION_DENIED violation of Terms Please sign in"
    tool("read_file", Path=str(cwd / words), output=words)
    result(words)
elif mode == "failed_result":
    result("PERMISSION_DENIED", status="FAILED")
else:
    result(f"ACCEPT\nRead `{cwd / 'tracked.txt'}` in `{cwd}`.")
'''


def install_fake_agy(directory):
    directory.mkdir(exist_ok=True)
    if os.name == "nt":
        script = directory / "fake-agy.py"
        script.write_text(FAKE_AGY, encoding="utf-8")
        shim = directory / "agy.cmd"
        shim.write_text(f'@echo off\r\n"{sys.executable}" "{script}" %*\r\n', encoding="utf-8")
        return shim
    script = directory / "agy"
    script.write_text("#!/usr/bin/env python3\n" + FAKE_AGY, encoding="utf-8")
    script.chmod(0o700)
    return script


class AgyRunner(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="agy test ")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.home = self.root / "home"
        self.cwd = self.root / "work"
        self.bin = self.root / "bin"
        self.prompt_tmp = self.root / "runner tmp"
        for folder in (self.home, self.cwd, self.prompt_tmp):
            folder.mkdir()
        install_fake_agy(self.bin)
        self.env = {key: value for key, value in os.environ.items() if key.upper() not in {
            "PATH", "FABLE_LANE_ACTIVE", "FOO_API_KEY",
            "PYTHONUTF8", "PYTHONIOENCODING", "NODE_OPTIONS",
        }}
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home),
                        TMPDIR=str(self.prompt_tmp), TEMP=str(self.prompt_tmp), TMP=str(self.prompt_tmp),
                        PATH=os.pathsep.join((str(self.bin), os.defpath, str(Path(sys.executable).parent))
                                             + ((os.path.join(os.environ["SystemRoot"], "System32"),) if os.name == "nt" else ())),
                        AGY_TEST_DIR=str(self.root))
        self.cooldown = self.home / ".fable-advisor/cooldown"
        self.control = self.cwd / ".fable-advisor"
        self.tracked = self.cwd / "tracked.txt"
        self.tracked.write_bytes(b"clean")

    def job(self, overrides=None, argv=(), mode="report", env=None, slug="job", omit=()):
        spec = self.control / "pending" / f"{slug}.json"
        spec.parent.mkdir(parents=True, exist_ok=True)
        fields = {**BASE, **(overrides or {})}
        for key in omit:
            del fields[key]
        raw = json.dumps(fields).encode()
        spec.write_bytes(raw)
        digest = hashlib.sha256(raw).hexdigest()
        cmd = [NODE, str(PLUGIN / "scripts/run-agy.mjs"), "--spec", spec.relative_to(self.cwd).as_posix(), "--cwd", str(self.cwd), *argv]
        return cmd, {**self.env, "AGY_TEST_MODE": mode, **(env or {})}, spec, digest

    def launch(self, job):
        cmd, env, _, _ = job
        return subprocess.Popen(cmd, cwd=self.cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")

    def collect(self, process, job, error="complete"):
        try:
            stdout, stderr = process.communicate(timeout=12)
        except subprocess.TimeoutExpired:
            process.terminate()
            stdout, stderr = process.communicate(timeout=9)
            self.fail(("runner timed out", stdout, stderr))
        _, _, spec, digest = job
        self.stderr = stderr
        self.assertEqual(process.returncode, int(error != "complete"), (stdout, stderr))
        receipt = json.loads(stdout)
        self.assertEqual(receipt["error_class"], error, (receipt, stderr))
        self.assertEqual(receipt["spec_hash"], digest)
        self.assertEqual(json.loads((self.control / "receipts" / f"{digest}.json").read_bytes()), receipt)
        self.assertFalse((self.control / "running" / f"{digest}.json").exists())
        self.assertEqual(spec.exists(), error != "complete")
        return receipt

    def run_job(self, *, error="complete", **kwargs):
        job = self.job(**kwargs)
        return self.collect(self.launch(job), job, error)

    def calls(self):
        file = self.root / "calls.jsonl"
        return [json.loads(line) for line in file.read_text().splitlines()] if file.exists() else []

    def cooldown_rows(self):
        return [json.loads(file.read_bytes()) for file in sorted(self.cooldown.glob("*.json"))]

    def seed_cooldown(self, name, lane, timestamp, error_class):
        self.cooldown.mkdir(parents=True, exist_ok=True)
        file = self.cooldown / (name + ".json")
        file.write_text(json.dumps(dict(lane=lane, failed_at=timestamp, error_class=error_class)), encoding="utf-8")
        return file

    def cooldown_command(self, script, *args):
        common = (PLUGIN / "scripts/runner-common.mjs").as_uri()
        return [NODE, "--input-type=module", "-e", f"import {{ readCooldown, recordCooldown }} from {json.dumps(common)};\n{script}", *args]

    def cooldown_process(self, script, *args):
        return subprocess.run(self.cooldown_command(script, *args), cwd=self.cwd, env=self.env,
                              capture_output=True, encoding="utf-8", timeout=10, check=True)

    def read_cooldown(self, lane="agy"):
        result = self.cooldown_process("console.log(JSON.stringify(await readCooldown(process.argv[1])));", lane)
        return json.loads(result.stdout)

    def wait_for_marker(self, process, digest):
        marker = self.control / "running" / f"{digest}.json"
        until = time.monotonic() + 8
        while process.poll() is None and time.monotonic() < until:
            try:
                value = json.loads(marker.read_bytes())
                if value["session_id"] == "first-session":
                    return value
            except (FileNotFoundError, json.JSONDecodeError):
                pass
            time.sleep(0.02)
        self.fail("init conversation id was not written to the marker while agy was running")

    def test_spec_rejections_do_not_spawn(self):
        for overrides in (dict(extra=True), dict(role=1), dict(mode="implement"), dict(lane="codex"),
                          dict(lane=None), dict(model=1), dict(effort=""), dict(verification=None),
                          dict(verification=7), dict(force=1), dict(model=MODEL + "-low"),
                          dict(basis={"ref": "missing kind"}), dict(tier=[])):
            with self.subTest(overrides=overrides):
                receipt = self.run_job(error="spec_invalid", overrides=overrides)
                self.assertIsNotNone(receipt["next_action"])
        self.assertEqual(self.calls(), [])
        self.assertFalse(self.cooldown.exists())

    def test_labels_and_lane_values(self):
        basis = dict(kind="custom", ref="reference")
        receipt = self.run_job(overrides=dict(role="explorer", tier="custom", basis=basis, effort="extreme",
                                              files="tracked.txt", interfaces=["first", "second"], constraints=["third"]))
        self.assertEqual((receipt["role"], receipt["tier"], receipt["basis"]), ("explorer", "custom", basis))
        self.assertIn("extreme is not on the known list", self.stderr)
        self.assertEqual(self.calls()[0]["args"][:4], ["--model", MODEL, "--effort", "extreme"])
        self.assertIn("first\nsecond", self.calls()[0]["prompt"])
        self.run_job(overrides=dict(tier="crux", effort="xhigh"))
        for model in (MODEL, "future-model"):
            receipt = self.run_job(overrides=dict(model=model), omit=("role", "tier", "effort"))
            self.assertEqual((receipt["role"], receipt["tier"]), ("advisor", "mainstay"))
            args = self.calls()[-1]["args"]
            self.assertEqual(args[:2], ["--model", model])
            if model == MODEL:
                self.assertEqual(args[2:4], ["--effort", "xhigh"])
            else:
                self.assertIn("future-model is not on the known list", self.stderr)
                self.assertNotIn("--effort", args)

    def test_verification_commands_are_skipped_with_notice(self):
        receipt = self.run_job(overrides=dict(verification=["echo ran > skipped", "echo second"]))
        self.assertEqual(receipt["verification"], [])
        self.assertFalse((self.cwd / "skipped").exists())
        self.assertIn("The agy lane is read-only: the 2 verification command(s) in the spec were not run.", self.stderr)

    def test_spec_title(self):
        self.run_job(overrides=dict(title="修复登录 (v2) 第 3 步"))
        self.assertEqual(self.calls()[0]["prompt"].splitlines()[0], "[车道] 修复登录 (v2) 第 3 步")

    def test_original_workspace_stream_arguments(self):
        receipt = self.run_job(overrides=dict(verification=[], lane="agy"))
        call, = self.calls()
        self.assertEqual(call["args"], ["--model", MODEL, "--effort", "high", "--output-format", "stream-json", "--print-timeout", "0s"])
        self.assertIn("**Authority.**", call["prompt"])
        self.assertIn(call["cwd"], call["prompt"])
        self.assertIn("Read only", call["prompt"])
        self.assertEqual(Path(call["cwd"]), self.cwd)
        self.assertEqual(receipt["report"], f"ACCEPT\nRead `{self.tracked}` in `{self.cwd}`.")
        self.assertEqual(receipt["changed_files"], [])
        self.assertEqual(receipt["agy_conversation_id"], "first-session")
        self.assertFalse({"isolation_mode", "backup_dir", "copy_writes", "real_tree_changed"} & receipt.keys())

    def test_write_events_report_the_tool_and_target(self):
        for mode, reason in (
            ("inside", f"write_file targeted {self.cwd / 'new file'}"),
            ("outside", f"write_file targeted {self.root / 'outside.txt'}"),
            ("outside_edit", f"edit_file targeted {self.root / 'outside.txt'}"),
            ("missing_path", "edit_file targeted an unspecified path"),
        ):
            with self.subTest(mode=mode):
                receipt = self.run_job(mode=mode, argv=("--force",), error="unexpected_diff")
                self.assertEqual(receipt["reason"], reason)
                self.assertEqual(receipt["exit_status"], 0)
                self.assertTrue(receipt["report"].startswith("ACCEPT"))
                self.assertEqual(receipt["changed_files"], [])
                self.assertIn("git status and git diff", receipt["next_action"])

    def test_unknown_tools_are_recorded_in_the_original_workspace(self):
        receipt = self.run_job(mode="unknown_tools")
        self.assertEqual(Path(self.calls()[0]["cwd"]), self.cwd)
        self.assertEqual(receipt["unknown_tools"], ["custom_tool", "write_to_file"])

    def test_sample_stream_report_and_conversation(self):
        receipt = self.run_job(mode="stream_sample")
        self.assertEqual(receipt["agy_conversation_id"], "sample-session")
        self.assertEqual(receipt["report"], "hello\n")

    def test_commands_are_recorded_once_in_the_original_workspace(self):
        receipt = self.run_job(mode="tool_updates")
        self.assertEqual(receipt["commands"], ["first"])
        self.assertEqual(Path(self.calls()[0]["cwd"]), self.cwd)

    def test_non_success_result_fails_with_stream_status(self):
        receipt = self.run_job(mode="failed_result", error="agy_failed")
        self.assertEqual(receipt["exit_status"], 0)
        self.assertIn("FAILED", receipt["reason"])
        self.assertEqual(receipt["report"], "PERMISSION_DENIED")

    def test_failures_cooldown_and_force(self):
        for mode, error in (("blocked", "account_blocked"), ("denied", "account_blocked"), ("login", "not_logged_in"),
                            ("empty", "empty_report"), ("failed", "agy_failed")):
            with self.subTest(mode=mode):
                receipt = self.run_job(mode=mode, argv=("--force",), error=error)
                if error == "account_blocked":
                    self.assertIn("Do not retry or switch candidates", receipt["next_action"])
                if error == "not_logged_in":
                    self.assertIn("Tell the user to sign in", receipt["next_action"])
                if error in ("empty_report", "agy_failed"):
                    self.assertIn("delete the pending spec, then dispatch the same contract again", receipt["next_action"])
                    self.assertIn("300-second cooldown: wait until it ends, or add `--force`", receipt["next_action"])
                record = self.read_cooldown()
                self.assertEqual(record["error_class"], error)
                self.assertIsNotNone(datetime.fromisoformat(record["failed_at"].replace("Z", "+00:00")))
        count = len(self.calls())
        record = self.cooldown_rows()
        receipt = self.run_job(error="cooldown")
        self.assertIn("or now with `--force`", receipt["next_action"])
        self.assertNotIn("force to true", receipt["next_action"])
        self.assertEqual(len(self.calls()), count)
        self.assertEqual(self.cooldown_rows(), record)
        self.run_job(argv=("--force",))
        self.run_job(overrides=dict(force=True))
        self.assertEqual(len(self.calls()), count + 2)
        old = datetime.now(timezone.utc) - timedelta(seconds=301)
        shutil.rmtree(self.cooldown)
        self.seed_cooldown("old-agy", "agy", old.isoformat(), "agy_failed")
        self.seed_cooldown("old-codex", "codex", old.isoformat(), "codex_failed")
        self.run_job()
        self.run_job(mode="failed", error="agy_failed")
        self.assertIn("codex", {row["lane"] for row in self.cooldown_rows()})

    def test_long_prompt_environment_and_recursion(self):
        objective = '复杂目标 "引号" & > | ^ %\n' * 6_000
        self.run_job(overrides=dict(objective=objective), env={
            "CLAUDE_X": "fixture", "codex_x": "fixture", "ANTIGRAVITY_X": "fixture",
            "FOO_API_KEY": "fixture", "fable_lane_active": "0",
        })
        call, = self.calls()
        self.assertFalse(Path(call["prompt_file"]).exists())
        self.assertIn(objective, call["prompt"])
        self.assertEqual(call["active"], "1")
        self.assertTrue(call["fixture_key"])
        self.assertEqual(call["fixture_env"], ["FABLE_LANE_ACTIVE"])
        if os.name == "nt":
            self.assertEqual((call["python_utf8"], call["python_encoding"]), ("1", "utf-8"))
        job = self.job(env={"FABLE_LANE_ACTIVE": "1"}, slug="recursive")
        process = self.launch(job)
        stdout, stderr = process.communicate(timeout=10)
        self.assertEqual(process.returncode, 1)
        self.assertEqual(stdout, "")
        self.assertIn("FABLE_LANE_ACTIVE=1", stderr)
        self.assertTrue(job[2].exists())
        self.assertFalse((self.control / "receipts" / f"{job[-1]}.json").exists())
        self.assertEqual(len(self.calls()), 1)

    def test_resume_uses_same_workspace_and_returned_id(self):
        first = self.run_job()
        second = self.run_job(overrides=dict(resume_session_id=first["agy_conversation_id"], model=MODEL + "-high"))
        initial, resumed = self.calls()
        self.assertEqual(resumed["args"][-2:], ["--conversation", "first-session"])
        self.assertNotIn("--effort", resumed["args"])
        self.assertIn(resumed["cwd"], resumed["prompt"])
        self.assertEqual(Path(initial["cwd"]), self.cwd)
        self.assertEqual(resumed["cwd"], initial["cwd"])
        self.assertEqual(second["resumed_from"], "first-session")
        self.assertEqual(second["agy_conversation_id"], "new-resumed-session")
        receipt = self.control / "receipts" / f"{first['spec_hash']}.json"
        first["lane_finished_at"] = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
        receipt.write_text(json.dumps(first))
        key = "allow_stale_" + "reuse_reason"
        resumed = self.run_job(overrides=dict(resume_session_id="first-session"))
        self.assertNotIn(key, resumed)
        invalid = self.run_job(overrides={key: "context"}, error="spec_invalid")
        self.assertIn(f"unknown spec keys: {key}", invalid["reason"])

    def test_unavailable_and_deadlines(self):
        self.run_job(env={"PATH": str(self.prompt_tmp)}, error="agy_unavailable")
        self.assertFalse(self.cooldown.exists())
        first = self.run_job(overrides=dict(idle_timeout_sec=0.3), mode="idle", error="idle_timeout")
        session = first["agy_conversation_id"]
        self.assertTrue(first["next_action"].startswith("Follow the replacement line that dispatch.mjs prints. If there is none, "
                                                        "delete the pending spec, then dispatch the same contract again"))
        self.assertEqual(f"with `--resume {session}` if that session has been idle for under an hour" in first["next_action"],
                         session is not None)
        self.assertNotIn("{resume}", first["next_action"])
        receipt = self.run_job(overrides=dict(timeout_sec=0.5), mode="busy", argv=("--force",), error="idle_timeout")
        self.assertIn("timeout_sec", receipt["reason"])
        self.assertEqual(list(self.prompt_tmp.iterdir()), [])

    def test_error_words_in_structured_content_are_not_diagnostics(self):
        receipt = self.run_job(mode="error_words_in_content")
        self.assertEqual(receipt["report"], "PERMISSION_DENIED violation of Terms Please sign in")
        self.assertFalse(self.cooldown.exists())
        self.run_job(mode="plain_login", error="not_logged_in")

    def test_print_timeout_uses_total_duration(self):
        for overrides, expected in ((dict(idle_timeout_sec=12), "0s"), (dict(timeout_sec=2.5), "2.5s")):
            with self.subTest(expected=expected):
                self.run_job(overrides=overrides)
                args = self.calls()[-1]["args"]
                self.assertEqual(args[args.index("--print-timeout") + 1], expected)

    @unittest.skipIf(os.name == "nt", "subprocess.terminate does not deliver a trappable signal on Windows")
    def test_detected_writes_take_precedence_over_interruption(self):
        for mode, target in (("outside_wait", "outside.txt"), ("inside_wait", "tracked.txt")):
            with self.subTest(mode=mode):
                evidence = self.root / "write-emitted"
                evidence.unlink(missing_ok=True)
                job = self.job(mode=mode, argv=("--force",))
                process = self.launch(job)
                try:
                    marker = self.wait_for_marker(process, job[-1])
                    self.assertEqual(marker["runner"], "agy")
                    until = time.monotonic() + 5
                    while not evidence.exists() and process.poll() is None and time.monotonic() < until:
                        time.sleep(0.02)
                    self.assertTrue(evidence.is_file())
                finally:
                    process.send_signal(signal.SIGTERM)
                    receipt = self.collect(process, job, "unexpected_diff")
                self.assertIn(target, receipt["reason"])

    def test_account_failure_preserves_write_evidence(self):
        for mode, kind in (("blocked_after_write", "account_blocked"), ("login_after_write", "not_logged_in")):
            with self.subTest(kind=kind):
                receipt = self.run_job(mode=mode, error=kind, argv=("--force",))
                self.assertIn(f"edit_file targeted {self.tracked}", receipt["reason"])

    def test_unwritable_receipt_keeps_pending_spec(self):
        job = self.job()
        target = self.control / "receipts" / f"{job[-1]}.json"
        target.mkdir(parents=True)
        process = self.launch(job)
        stdout, stderr = process.communicate(timeout=10)
        self.assertEqual(json.loads(stdout)["error_class"], "complete")
        self.assertTrue(job[2].is_file(), stderr)
        self.assertIn("could not write receipt", stderr)
        self.assertIn("pending spec", stderr)
        self.assertEqual(process.returncode, 1)

    def test_concurrent_cooldown_writers_keep_every_record(self):
        script = """
          await new Promise((resolve) => process.stdin.once("data", resolve));
          const [timestamp, errorClass] = process.argv.slice(1);
          const RealDate = Date;
          globalThis.Date = class extends RealDate {
            constructor(...args) { super(...(args.length ? args : [timestamp])); }
            static now() { return RealDate.parse(timestamp); }
          };
          await recordCooldown("agy", errorClass);
        """
        now = datetime.now(timezone.utc)
        timestamps = [(now - timedelta(seconds=i)).isoformat(timespec="milliseconds").replace("+00:00", "Z")
                      for i in range(6)]
        processes = [
            subprocess.Popen(self.cooldown_command(script, timestamp, f"error-{i}"), cwd=self.cwd, env=self.env,
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            for i, timestamp in enumerate(timestamps)
        ]
        for process in processes:
            self.addCleanup(process.kill)
            process.stdin.write(b"start\n")
            process.stdin.close()
            process.stdin = None
        for process in processes:
            _, stderr = process.communicate(timeout=10)
            self.assertEqual(process.returncode, 0, stderr)
        self.assertCountEqual(self.cooldown_rows(), [
            dict(lane="agy", failed_at=timestamp, error_class=f"error-{i}")
            for i, timestamp in enumerate(timestamps)
        ])
        self.assertEqual(self.read_cooldown(), dict(failed_at=timestamps[0], error_class="error-0"))
        self.assertEqual({file.suffix for file in self.cooldown.iterdir()}, {".json"})
        self.assertEqual(list(self.cooldown.parent.iterdir()), [self.cooldown])

    def test_cooldown_uses_timestamp_even_when_older_record_arrives_last(self):
        now = datetime.now(timezone.utc)
        recent = now.isoformat()
        older = (now - timedelta(seconds=55)).isoformat()
        self.seed_cooldown("first", "agy", recent, "new")
        self.seed_cooldown("second", "agy", older, "old")
        self.seed_cooldown("later-other-lane", "codex", (now + timedelta(seconds=1)).isoformat(), "other")
        self.assertEqual(self.read_cooldown(), dict(failed_at=recent, error_class="new"))

    def test_cooldown_removes_only_expired_own_records_and_temporary_files(self):
        now = datetime.now(timezone.utc)
        old = (now - timedelta(seconds=301)).isoformat()
        expired = self.seed_cooldown("expired", "agy", old, "old")
        other = self.seed_cooldown("other", "codex", old, "other")
        current = self.seed_cooldown("recent", "agy", now.isoformat(), "recent")
        fresh_tmp = self.cooldown / "new.tmp"
        stale_tmp = self.cooldown / "old.tmp"
        fresh_tmp.write_text("partial data")
        stale_tmp.touch()
        os.utime(stale_tmp, (time.time() - 301,) * 2)
        self.assertIsNone(self.read_cooldown("codex"))
        self.assertEqual(self.read_cooldown()["error_class"], "recent")
        self.cooldown_process('await recordCooldown("agy", "failure");')
        self.assertFalse(expired.exists())
        self.assertFalse(stale_tmp.exists())
        for kept in (other, current, fresh_tmp):
            self.assertTrue(kept.is_file(), kept)
        self.assertEqual(len(self.cooldown_rows()), 3)

    def test_far_future_cooldown_record_blocks_with_reason(self):
        record = self.seed_cooldown("future", "agy", "+275760-09-13T00:00:00.000Z", "agy_failed")
        receipt = self.run_job(error="cooldown")
        self.assertIn("future.json", receipt["reason"])
        self.assertIn("in the future", receipt["reason"])
        self.assertEqual(self.calls(), [])
        self.assertTrue(record.is_file())

    def test_lock_files_from_a_crashed_writer_do_not_block_recording(self):
        self.cooldown.mkdir(parents=True)
        legacy = self.home / ".fable-advisor/cooldown.json.lock"
        locks = [legacy, self.cooldown / "cooldown.lock", self.cooldown / ".lock"]
        for lock in locks:
            lock.write_text("held", encoding="utf-8")
        started = time.monotonic()
        self.cooldown_process('await recordCooldown("agy", "agy_failed");')
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(self.read_cooldown()["error_class"], "agy_failed")
        self.assertTrue(all(lock.read_text(encoding="utf-8") == "held" for lock in locks))

    def test_bad_cooldown_record_blocks_unless_forced(self):
        malformed = self.seed_cooldown("bad", "agy", "not a time", "agy_failed")
        receipt = self.run_job(error="cooldown")
        self.assertIn("bad.json", receipt["reason"])
        self.assertEqual(self.calls(), [])
        self.run_job(argv=("--force",), mode="failed", error="agy_failed")
        self.assertEqual(len(self.calls()), 1)
        self.assertTrue(malformed.is_file())
        self.assertEqual({row["error_class"] for row in self.cooldown_rows()}, {"agy_failed"})
        self.assertEqual(len(self.cooldown_rows()), 2)

    @unittest.skipIf(os.name == "nt", "subprocess.terminate does not deliver a trappable signal on Windows")
    def test_interruption_clears_marker_without_cooldown(self):
        job = self.job(mode="wait")
        process = self.launch(job)
        try:
            self.wait_for_marker(process, job[-1])
        finally:
            process.send_signal(signal.SIGTERM)
            self.collect(process, job, "interrupted")
        self.assertFalse(self.cooldown.exists())
        self.assertEqual(list(self.prompt_tmp.iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
