#!/usr/bin/env python3
"""Exercise dispatch through both real runners with offline CLI fixtures."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "plugin/scripts/dispatch.mjs"
NODE = shutil.which("node")
GIT = shutil.which("git")
SCENES = {
    "plan": ("agy", "advisor", "report", "gemini-4-neon[xhigh]"),
    "work": ("codex", "worker", "implement", "gpt-6.3-astra[medium]"),
    "review": ("codex", "advisor", "report", "gpt-6.3-astra[high]"),
}
GPT = ("--model", "gpt-6.3-astra")
GEMINI = ("--model", "gemini-4-neon")

FAKE_CLI = r'''
import hashlib, json, os, sys, time
from pathlib import Path

args = sys.argv[1:]
if args == ["--version"]:
    raise SystemExit(0)
root = Path(os.environ["DISPATCH_TEST_ROOT"])
pending = root / "work/.fable-advisor/pending"
slug = os.environ.get("DISPATCH_TEST_SLUG")
file = pending / f"{slug}.json" if slug else next(pending.glob("*.json"))
raw = file.read_bytes()
spec = json.loads(raw)
prompt = sys.stdin.read() if lane == "codex" else args[-1].removeprefix("-p=")
if prompt.startswith("Read the UTF-8 task prompt at "):
    path = prompt.removeprefix("Read the UTF-8 task prompt at ").removesuffix(" and follow its instructions.")
    prompt = Path(path).read_text(encoding="utf-8")
record = dict(lane=lane, slug=file.stem, args=args, spec=spec, prompt=prompt,
              digest=hashlib.sha256(raw).hexdigest())
for line in spec["objective"].splitlines():
    if line.startswith("Read the review diff at "):
        diff = Path(json.loads(line.removeprefix("Read the review diff at ").removesuffix(".")))
        record.update(diff_file=str(diff), diff=diff.read_text(encoding="utf-8"))
with (root / "calls.jsonl").open("a", encoding="utf-8") as log:
    log.write(json.dumps(record) + "\n")

def emit(**event):
    print(json.dumps(event), flush=True)

if lane == "agy":
    emit(event="init", conversation_id="agy-session")
    emit(event="result", result=dict(status="SUCCESS", response="Fixture report."))
else:
    emit(type="thread.started", thread_id="codex-session")
    mode = os.environ.get("DISPATCH_TEST_MODE")
    if mode == "fail":
        raise SystemExit(9)
    if mode == "wait":
        (root / "cli-ready").touch()
        time.sleep(20)
    if spec["mode"] == "implement":
        Path("tracked.txt").write_bytes(b"Implemented.\n")
    emit(type="item.completed", item=dict(type="agent_message", text="Fixture report."))
    emit(type="turn.completed")
'''

DISPATCH_PROBE = r'''
const fs = require("node:fs");
const children = require("node:child_process");
const path = require("node:path");
const { syncBuiltinESMExports } = require("node:module");

if (path.basename(process.argv[1] ?? "") === "dispatch.mjs") {
  const log = path.join(process.env.DISPATCH_TEST_ROOT, "dispatch-activity.jsonl");
  const record = (event) => fs.appendFileSync(log, JSON.stringify(event) + "\n");
  const spawn = children.spawn;
  children.spawn = (command, args, options) => {
    if (command === "git") record(["git", args]);
    if (/^run-(?:agy|codex)\.mjs$/.test(path.basename(args?.[0] ?? ""))) record(["runner", args]);
    return spawn(command, args, options);
  };
  for (const method of ["mkdir", "mkdtemp", "open", "writeFile", "rename", "link"]) {
    const operation = fs.promises[method];
    fs.promises[method] = (target, ...args) => {
      record([method, String(target), args[1]?.flag]);
      return operation(target, ...args);
    };
  }
  syncBuiltinESMExports();
}
'''


class Dispatch(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="dispatch test ")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.cwd = self.root / "work"
        self.home = self.root / "home"
        self.bin = self.root / "bin"
        self.scenes = self.root / "scenes"
        self.tmp = self.root / "tmp"
        self.script = SCRIPT
        for directory in (self.cwd, self.home, self.bin, self.scenes, self.tmp):
            directory.mkdir()
        self.control = self.cwd / ".fable-advisor"
        self.calls_path = self.root / "calls.jsonl"
        self.activity_path = self.root / "dispatch-activity.jsonl"
        self.cooldown = self.home / ".fable-advisor/cooldown"
        probe = self.root / "dispatch probe.cjs"
        probe.write_text(DISPATCH_PROBE, encoding="utf-8", newline="\n")
        self.env = {key: value for key, value in os.environ.items()
                    if not key.upper().startswith(("GIT_", "FABLE_", "DISPATCH_TEST_"))
                    and key.upper() != "NODE_OPTIONS"}
        paths = [str(self.bin), str(Path(GIT).parent), str(Path(sys.executable).parent), os.defpath]
        if os.name == "nt":
            paths.append(str(Path(os.environ["SystemRoot"]) / "System32"))
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home), CODEX_HOME=str(self.home / ".codex"),
                        TMPDIR=str(self.tmp), TMP=str(self.tmp), TEMP=str(self.tmp), PATH=os.pathsep.join(paths),
                        PYTHONUTF8="1", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        FABLE_DISPATCH_SCENES_DIR=str(self.scenes), DISPATCH_TEST_ROOT=str(self.root),
                        NODE_OPTIONS="--require=" + json.dumps(str(probe), ensure_ascii=False))
        for lane in ("agy", "codex"):
            self.install_cli(lane)
        for name in SCENES:
            self.write_scene(name)

    def install_cli(self, lane):
        content = f"lane = {lane!r}\n" + FAKE_CLI
        if os.name == "nt":
            script = self.bin / f"{lane}.py"
            script.write_text(content, encoding="utf-8")
            (self.bin / f"{lane}.cmd").write_text(f'@echo off\n"{sys.executable}" "{script}" %*\n', encoding="utf-8")
        else:
            script = self.bin / lane
            script.write_text("#!/usr/bin/env python3\n" + content, encoding="utf-8")
            script.chmod(0o700)

    def write_scene(self, name, *, omit=None, **overrides):
        lane, role, mode, dial = SCENES[name]
        crux = "gemini-4-neon[xhigh]" if lane == "agy" else "gpt-6.3-astra[high]"
        fields = dict(scene=name, lane=lane, role=role, mode=mode, mainstay_dial=dial,
                      crux_dial=crux, auto_diff=str(name == "review").lower(), after=f"Inspect the {name} receipt.")
        fields.update(overrides)
        fields.pop(omit, None)
        file = self.scenes / f"{name}.md"
        file.write_text("---\n" + "\n".join(f"{key}: {value}" for key, value in fields.items())
                        + f"\n---\n\nInstructions for {name}.\n", encoding="utf-8")
        return file

    def git(self, *args):
        return subprocess.run([GIT, *args], cwd=self.cwd, env=self.env, capture_output=True, check=True, timeout=8)

    def init_git(self):
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")
        (self.cwd / ".gitignore").write_bytes(b".fable-advisor/\nignored.txt\n")
        self.tracked = self.cwd / "tracked.txt"
        self.tracked.write_bytes(b"Baseline.\n")
        self.git("add", ".gitignore", "tracked.txt")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
                 "commit", "-qm", "baseline")

    def launch_args(self, name, args, objective, slug, env):
        cmd = [NODE, str(self.script), "--scene", name, "--cwd", str(self.cwd), *objective, *args]
        if slug is not None:
            cmd.extend(("--slug", slug))
        return cmd, {**self.env, "DISPATCH_TEST_SLUG": slug or "", **(env or {})}

    def run_dispatch(self, name, *args, objective=("--objective", "User objective."), slug="job", env=None):
        cmd, env = self.launch_args(name, args, objective, slug, env)
        return subprocess.run(cmd, env=env, capture_output=True, encoding="utf-8", timeout=12)

    def calls(self):
        return self.read_log(self.calls_path)

    def read_log(self, file):
        if not file.exists():
            return []
        return [json.loads(line) for line in file.read_text(encoding="utf-8").splitlines()]

    def assert_result(self, result, name, error="complete"):
        self.assertEqual(result.returncode, int(error != "complete"), (result.stdout, result.stderr))
        call = self.calls()[-1]
        file = self.control / "receipts" / f"{call['digest']}.json"
        receipt = json.loads(file.read_text(encoding="utf-8"))
        self.assertEqual(receipt["error_class"], error)
        self.assertEqual(receipt["producer"], call["lane"])
        lines = result.stdout.splitlines()
        self.assertEqual(lines[0], "run: complete" if error == "complete" else f"run: {error}: {receipt['reason']}")
        self.assertTrue(lines[1].startswith("verification: "), lines)
        if call["spec"]["mode"] == "report":
            self.assertTrue(lines[2].startswith("verdict: "), lines)
        else:
            self.assertTrue(lines[2].startswith("next_action: "), lines)
            self.assertNotIn("verdict:", result.stdout)
        self.assertIn(f"next_action: {receipt['next_action'] or '(none)'}\n", result.stdout)
        self.assertIn(f"session_id: {receipt.get('codex_session_id') or receipt.get('agy_conversation_id') or '(none)'}\n",
                      result.stdout)
        self.assertIn(f"receipt_path: {file}\n", result.stdout)
        self.assertTrue(result.stdout.splitlines()[-1].startswith(f"[Next] Inspect the {name} receipt."), result.stdout)
        return call, receipt

    def assert_rejected(self, name, message, *args, allow_git=False, **kwargs):
        directories = [self.control / name for name in ("pending", "receipts")]
        before_entries = [sorted(directory.rglob("*")) for directory in directories]
        before_calls = self.calls()
        before_activity = len(self.read_log(self.activity_path))
        result = self.run_dispatch(name, *args, **kwargs)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr)
        self.assertEqual(self.calls(), before_calls)
        self.assertEqual([sorted(directory.rglob("*")) for directory in directories], before_entries)
        self.assertEqual(list(self.tmp.glob("fable-dispatch-*")), [])
        events = self.read_log(self.activity_path)[before_activity:]
        self.assertEqual([event for event in events if not (allow_git and event[0] == "git")], [])
        return result

    def test_each_scene_dispatches_legal_spec(self):
        self.init_git()
        for name, (lane, role, mode, dial) in SCENES.items():
            with self.subTest(scene=name):
                commands = ["echo called"] if mode == "implement" else ["echo called > skipped", "echo second"]
                result = self.run_dispatch(name, *(arg for cmd in commands for arg in ("--verification", cmd)), slug=None)
                if mode == "report":
                    advice = ("To show the reader existing check results, pass the receipt or output file paths "
                              "with --files, or write them into the objective.")
                    self.assertIn("Report scenes do not run verification commands; the 2 command(s) passed "
                                  "with --verification will not run. " + advice, result.stderr)
                    self.assertIn("verification: not run; report scenes do not run verification commands, so the "
                                  "2 command(s) passed with --verification were not run. " + advice,
                                  result.stdout.splitlines())
                    self.assertFalse((self.cwd / "skipped").exists())
                call, receipt = self.assert_result(result, name)
                spec = call["spec"]
                self.assertEqual(call["lane"], lane)
                self.assertRegex(call["slug"], rf"^{name}-\d+$")
                pending = self.control / "pending" / f"{call['slug']}.json"
                self.assertIn(["writeFile", str(pending), "wx"], self.read_log(self.activity_path))
                self.assertTrue(spec["objective"].startswith(f"User objective.\n\nInstructions for {name}."))
                self.assertIn(spec["objective"], call["prompt"])
                self.assertEqual((spec["role"], spec["mode"], spec["tier"]), (role, mode, "mainstay"))
                self.assertEqual(f"{spec['model']}[{spec['effort']}]", dial)
                self.assertEqual(call["args"][call["args"].index("--model") + 1], spec["model"])
                self.assertEqual(spec["verification"], ["echo called"] if mode == "implement" else [])
                self.assertNotIn("force", spec)
                if lane == "agy":
                    self.assertEqual(spec["lane"], "agy")
                else:
                    self.assertNotIn("lane", spec)
                self.assertEqual([item["exit_code"] for item in receipt["verification"]], [0] if mode == "implement" else [])
                self.assertFalse(pending.exists())
                if mode == "implement":
                    self.assertIn("[run-codex] cleared pending spec", result.stderr)
                    self.git("restore", "tracked.txt")

    def test_verdict_does_not_hide_failed_verification(self):
        scripts = self.root / "scripts"
        scripts.mkdir()
        for name in ("dispatch.mjs", "runner-common.mjs"):
            shutil.copyfile(SCRIPT.with_name(name), scripts / name)
        self.script = scripts / "dispatch.mjs"
        receipt = dict(error_class="verification_failed", reason="Check failed.", report="\n  \r\nACCEPT\r\nDetails",
                       verification=[dict(exit_code=0), dict(exit_code=1)])
        (scripts / "run-codex.mjs").write_text(
            f"console.log(JSON.stringify({json.dumps(receipt)})); process.exitCode = 1;", encoding="utf-8")
        result = self.run_dispatch("review", *GPT)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout.splitlines()[:4], [
            "run: verification_failed: Check failed.", "verification: 1 passed, 1 failed",
            "verdict: ACCEPT", "next_action: (none)",
        ])

    def test_summary_for_work_and_report(self):
        result = self.run_dispatch("work", "--verification", "echo passed", "--verification", "exit 1",
                                   "--verification", "exit 2", slug="failed")
        self.assert_result(result, "work", "verification_failed")
        self.assertEqual(result.stdout.splitlines()[1], "verification: 1 passed, 2 failed")
        result = self.run_dispatch("work")
        self.assert_result(result, "work")
        self.assertEqual(result.stdout.splitlines()[1], "verification: none; this change was not verified by the runner")
        result = self.run_dispatch("review")
        self.assert_result(result, "review")
        self.assertEqual(result.stdout.splitlines()[1:3], [
            "verification: none; report scenes do not run verification commands", "verdict: Fixture report.",
        ])

    def test_scene_validation_rejects_bad_metadata_before_writing(self):
        cases = [
            ({"omit": "after"}, "Add missing scene keys: after"),
            ({"extra": "value"}, "Remove unknown scene key extra"),
            ({"scene": "check"}, "Set scene to plan"),
            ({"lane": "claude"}, "Set lane"),
            ({"mode": "implement"}, "Set mode to report for agy"),
            ({"mode": "other"}, "Set mode"),
            ({"mainstay_dial": "gemini-4-neon"}, "Set mainstay_dial"),
            ({"crux_dial": "gemini-4-neon"}, "Set crux_dial"),
            ({"auto_diff": "yes"}, "Set auto_diff"),
            ({"after": "   "}, "Set after"),
        ]
        for changes, message in cases:
            with self.subTest(changes=changes):
                self.write_scene("plan", **changes)
                self.assert_rejected("plan", message, "--effort", "high")

    def test_argument_errors_leave_no_spec(self):
        cases = [
            ("bogus", (), {}, "Pass --scene"),
            ("plan", ("--bad",), {}, "Remove unknown argument"),
            ("plan", ("--files",), {}, "Pass a value after --files"),
            ("plan", ("--title", "--files", "a.txt"), {}, "Pass a value after --title"),
            ("plan", ("--scene", "check"), {}, "Keep only one --scene"),
            ("plan", (), {"objective": ()}, "Pass exactly one"),
            ("plan", ("--objective-file", "missing"), {}, "Pass exactly one"),
            ("plan", (), {"objective": ("--objective-file", str(self.root / "missing"))}, "Pass a readable file"),
            ("plan", ("--basis-kind", "user-declaration"), {}, "Pass --basis-kind and --basis-ref together"),
            ("review", ("--tier", "rescue"), {}, "Set --tier to mainstay or crux"),
            ("check", (), {}, "plan, review, work"),
            ("ui-copy", (), {}, "plan, review, work"),
            ("plan", (), {"slug": "../escape"}, "Use --slug"),
            ("work", ("--model", "gemini-4-neon"), {}, "Pass a GPT model"),
        ]
        for name, args, kwargs, message in cases:
            with self.subTest(name=name, args=args, kwargs=kwargs):
                result = self.assert_rejected(name, message, *args, **kwargs)
                if "rescue" in args:
                    self.assertNotIn("rescue", result.stderr)

    def test_overrides_preserve_commas_and_objective_file(self):
        self.init_git()
        file = self.root / "objective.txt"
        file.write_bytes(b"Read the contract.\nSecond line.\n")
        result = self.run_dispatch(
            "work", "--tier", "crux", "--model", "gpt-6.3-astra", "--effort", "high",
            "--basis-kind", "key-difficulty", "--basis-ref", "issue 02, boundary",
            "--files", "path,with,commas", "--files", "tracked.txt",
            "--interfaces", "interface note", "--constraints", "constraint note",
            "--verification", "echo alpha,beta", "--verification", "echo gamma",
            objective=("--objective-file", str(file)),
        )
        call, receipt = self.assert_result(result, "work")
        self.assertEqual(call["spec"], dict(
            objective="Read the contract.\nSecond line.\n\nInstructions for work.",
            role="worker", mode="implement", tier="crux", model="gpt-6.3-astra", effort="high",
            basis=dict(kind="key-difficulty", ref="issue 02, boundary"),
            files=["path,with,commas", "tracked.txt"], interfaces="interface note", constraints="constraint note",
            verification=["echo alpha,beta", "echo gamma"],
        ))
        self.assertEqual([item["output_tail"].strip() for item in receipt["verification"]], ["alpha,beta", "gamma"])
        self.assertEqual(result.stdout.splitlines()[1], "verification: 2 passed, 0 failed")

    def test_help(self):
        for script, required in (("dispatch.mjs", ["--scene", "--files", *SCENES]),
                                 ("run-codex.mjs", ["--spec", "--cwd"])):
            with self.subTest(script=script):
                result = subprocess.run([NODE, self.script.with_name(script), "--help"], cwd=self.cwd,
                                        env=self.env, capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 0, result.stderr)
                for word in ["Usage:", *required]:
                    self.assertIn(word, result.stdout)
                self.assertFalse(self.control.exists())
                self.assertFalse(self.read_log(self.activity_path))

    def test_title_adjustments(self):
        for title, expected, notices in [
            ("修复登录 (v2) 第 3 步", "修复登录 (v2) 第 3 步", []),
            ("A \r\n \tB\u2028C \u2029 D", "A B C D", ["Merged"]),
            ("🌍" * 80, "🌍" * 80, []),
            ("🌍" * 81, "🌍" * 79 + "…", ["Truncated"]),
            (" \t", "job", ["slug"]),
            (" \n", "job", ["Merged", "slug"]),
        ]:
            with self.subTest(title=title):
                result = self.run_dispatch("review", "--title", title)
                call, _ = self.assert_result(result, "review")
                self.assertEqual(call["spec"]["title"], expected)
                self.assertEqual(call["prompt"].splitlines()[0], "[车道] " + expected)
                lines = [line for line in result.stderr.splitlines() if "title" in line]
                self.assertEqual(len(lines), len(notices), result.stderr)
                for notice, line in zip(notices, lines):
                    self.assertIn(notice, line)

    def test_title_reaches_pending_spec_only_when_given(self):
        self.init_git()
        call, _ = self.assert_result(self.run_dispatch("review", "--title", "令牌续期接口"), "review")
        self.assertEqual(call["spec"]["title"], "令牌续期接口")
        call, _ = self.assert_result(self.run_dispatch("review", slug="job2"), "review")
        self.assertNotIn("title", call["spec"])

    def test_scoped_non_git_review(self):
        (self.cwd / "one").write_bytes(b"First line.\nLast line.\n")
        (self.cwd / "two").write_bytes(b"Second file.")
        (self.cwd / "binary").write_bytes(b"\0hidden")
        (self.cwd / "encoded").write_bytes(b"\xff")
        call, _ = self.assert_result(self.run_dispatch(
            "review", "--files", "one", "--files", "two", "--files", "binary", "--files", "encoded"), "review")
        objective = call["spec"]["objective"]
        for text in ("First line.\nLast line.", "Second file.", "binary: Binary", "encoded: invalid UTF-8"):
            self.assertIn(text, objective)
        self.assertNotIn("hidden", objective)

    def test_scoped_git_review(self):
        self.init_git()
        self.tracked.write_bytes(b"Edited.\n")
        (self.cwd / "new.txt").write_bytes(b"New line.\nAnother line.")
        (self.cwd / "other.txt").write_bytes(b"Unrelated.")
        args = ("--files", "tracked.txt", "--files", "new.txt")
        call, _ = self.assert_result(self.run_dispatch("review", *args), "review")
        objective = call["spec"]["objective"]
        self.assertIn("-Baseline.\n+Edited.", objective)
        self.assertIn("New line.\nAnother line.", objective)
        self.assertNotIn("Unrelated.", objective)
        self.assert_rejected("review", "Pass an existing Git revision", *args, "--diff", "missing", allow_git=True)

    def test_scoped_unborn_repository(self):
        self.git("init", "-q", "nested")
        (self.cwd / "nested/new").write_bytes(b"Full text.")
        args = ("--files", "nested/new")
        call, _ = self.assert_result(self.run_dispatch("review", *args), "review")
        self.assertIn("Full text.", call["spec"]["objective"])
        self.assert_rejected("review", "Pass an existing Git revision", *args, "--diff", "HEAD", allow_git=True)

    def test_review_inlines_staged_unstaged_and_untracked_diffs(self):
        self.init_git()
        self.tracked.write_bytes(b"Staged.\n")
        self.git("add", "tracked.txt")
        (self.cwd / "other.txt").write_bytes(b"New staged.\n")
        self.git("add", "other.txt")
        self.tracked.write_bytes(b"Unstaged.\n")
        (self.cwd / "-new file.txt").write_bytes(b"Untracked.\n")
        (self.cwd / "ignored.txt").write_bytes(b"Ignored.\n")
        call, _ = self.assert_result(self.run_dispatch("review"), "review")
        objective = call["spec"]["objective"]
        self.assertIn("```diff\n", objective)
        for line in ("-Baseline.", "+Unstaged.", "+New staged.", "+Untracked.", "-new file.txt"):
            self.assertIn(line, objective)
        self.assertNotIn("Ignored.", objective)
        self.assertNotIn("diff_file", call)

    def test_explicit_base_enables_diff_and_invalid_base_does_not_dispatch(self):
        self.init_git()
        self.git("tag", "baseline")
        self.tracked.write_bytes(b"Second revision.\n")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false",
                 "commit", "-qam", "second")
        self.assert_rejected("review", "Pass an existing Git revision", "--diff", "no-such-base", allow_git=True)
        call, _ = self.assert_result(self.run_dispatch("review", "--diff", "baseline"), "review")
        self.assertIn("-Baseline.\n+Second revision.", call["spec"]["objective"])

    def test_large_utf8_diff_file_is_readable_then_removed(self):
        self.init_git()
        line = "雪" * (21 * 1024)
        (self.cwd / "large.txt").write_text(line + "\n", encoding="utf-8", newline="\n")
        call, _ = self.assert_result(self.run_dispatch("review"), "review")
        file = Path(call["diff_file"])
        self.assertEqual(file.suffix, ".diff")
        self.assertTrue(file.is_relative_to(self.tmp))
        self.assertIn("+" + line, call["diff"])
        self.assertNotIn(line, call["spec"]["objective"])
        self.assertFalse(file.exists())

    def test_non_git_review_explains_missing_diff(self):
        call, _ = self.assert_result(self.run_dispatch("review"), "review")
        self.assertIn("outside a Git working tree", call["spec"]["objective"])
        self.assertIn("--files", call["spec"]["objective"])
        self.assertNotIn("diff_file", call)

    def test_empty_git_review_says_so_to_both_sides(self):
        self.init_git()
        for args, base in (((), "HEAD"), (("--files", "tracked.txt"), "HEAD"), (("--diff", "HEAD"), "HEAD")):
            with self.subTest(args=args):
                result = self.run_dispatch("review", *args)
                call, _ = self.assert_result(result, "review")
                self.assertIn(f"The review diff against {base} is empty.", call["spec"]["objective"])
                self.assertIn(f"The review diff against {base} is empty.", result.stderr)
                self.assertIn("--diff <base>", result.stderr)
        self.tracked.write_bytes(b"Edited.\n")
        result = self.run_dispatch("review")
        self.assert_result(result, "review")
        self.assertNotIn("is empty", result.stderr)

    def replacement(self, result):
        start = result.stdout.index("replacement: ")
        return result.stdout[start:result.stdout.index("\n[Next]")]

    def test_unavailable_lane_names_a_runnable_replacement(self):
        self.init_git()
        objective = "Check the user's $HOME \"quote\".\nSecond line."
        for scene, lane, args in (
            ("review", "codex", ["--model", "gemini-4-neon", "--effort", "xhigh"]),
            ("plan", "agy", ["--model", "gpt-6.3-astra", "--effort", "high"]),
        ):
            with self.subTest(scene=scene):
                self.install_cli(lane)
                name = lane + (".cmd" if os.name == "nt" else "")
                (self.bin / name).unlink()
                result = self.run_dispatch(scene, "--tier", "crux", "--files", "tracked.txt", "--resume", "old",
                                           objective=("--objective", objective))
                self.assertEqual(result.returncode, 1)
                self.assertTrue(result.stdout.startswith(f"run: {lane}_unavailable"), result.stdout)
                pending = self.control / "pending/job.json"
                text = self.replacement(result)
                self.assertIn(str(pending), text)
                command = shlex.split(text.split("replacement_command: ", 1)[1])
                self.assertEqual(command[2:], ["--scene", scene, "--cwd", str(self.cwd), "--objective", objective,
                                               "--tier", "crux", "--files", "tracked.txt", *args])
                pending.unlink()
                rerun = subprocess.run([NODE, *command[1:]], env={**self.env, "DISPATCH_TEST_SLUG": ""},
                                       capture_output=True, encoding="utf-8", timeout=12)
                call, _ = self.assert_result(rerun, scene)
                self.assertEqual((call["lane"], call["spec"]["effort"]),
                                 ("agy" if lane == "codex" else "codex", args[-1]))
                self.install_cli(lane)

    def test_unavailable_gemini_review_goes_to_the_claude_advisor(self):
        (self.bin / ("agy.cmd" if os.name == "nt" else "agy")).unlink()
        text = self.replacement(self.run_dispatch("review", *GEMINI))
        self.assertIn("dispatch `fable-advisor:advisor` with the diff", text)
        self.assertNotIn("replacement_command", text)

    def test_unavailable_gpt_plan_names_no_third_planner(self):
        (self.bin / ("codex.cmd" if os.name == "nt" else "codex")).unlink()
        result = self.run_dispatch("plan", *GPT)
        self.assertTrue(result.stdout.startswith("run: codex_unavailable"), result.stdout)
        self.assertNotIn("replacement: ", result.stdout)
        next_action = next(line for line in result.stdout.splitlines() if line.startswith("next_action: "))
        self.assertIn("if there is none, give the user the problem", next_action)
        for other in ("gemini", "advisor"):
            self.assertNotIn(other, next_action.lower())

    def test_cooldown_names_the_gemini_review(self):
        self.seed_cooldown("codex")
        blocked = self.assert_rejected("review", "To review with Gemini instead, run: node ")
        self.assertIn("--model gemini-4-neon --effort xhigh", blocked.stderr)
        blocked = self.assert_rejected("work", "--force")
        self.assertNotIn("gemini", blocked.stderr)

    def test_only_an_unavailable_lane_gets_a_replacement(self):
        scripts = self.root / "scripts"
        scripts.mkdir()
        for name in ("dispatch.mjs", "runner-common.mjs"):
            shutil.copyfile(SCRIPT.with_name(name), scripts / name)
        self.script = scripts / "dispatch.mjs"
        for scene, lane, model, error, expected in (
            *(("plan", "agy", (), error, True) for error in ("agy_unavailable", "agy_failed", "cooldown", "idle_timeout")),
            *(("review", "agy", GEMINI, error, False) for error in ("account_blocked", "not_logged_in", "complete", "spec_invalid")),
            *(("review", "codex", (), error, True) for error in ("codex_unavailable", "preparation_stalled", "codex_failed")),
            *(("review", "codex", (), error, False) for error in ("complete", "idle_timeout", "interrupted")),
            ("plan", "codex", GPT, "codex_failed", False),
            ("work", "codex", (), "codex_failed", False),
        ):
            with self.subTest(scene=scene, lane=lane, error=error):
                shutil.rmtree(self.cooldown, ignore_errors=True)
                receipt = dict(error_class=error, reason="Reason.", report="", verification=[])
                (scripts / f"run-{lane}.mjs").write_text(f"console.log(JSON.stringify({json.dumps(receipt)}));",
                                                         encoding="utf-8")
                result = self.run_dispatch(scene, *model, slug=f"{scene}-{lane}-{error}")
                self.assertEqual("replacement: " in result.stdout, expected, result.stdout)

    def test_third_round_stops_for_the_user(self):
        for number in (1, 2, 3):
            args = () if number == 1 else ("--resume", "codex-session")
            result = self.run_dispatch("review", *args, slug=f"round-{number}")
            last = result.stdout.splitlines()[-1]
            self.assertTrue(last.startswith("[Next] Inspect the review receipt."), last)
            self.assertEqual("This was round 3" in last and "user" in last, number == 3, last)

    def test_finished_review_names_its_session_for_the_next_round(self):
        for number, args, session in (
            (1, GPT, "codex-session"), (2, (*GPT, "--resume", "codex-session"), "codex-session"),
            (3, (*GPT, "--resume", "codex-session"), None), (1, GEMINI, "agy-session"),
        ):
            with self.subTest(number=number, args=args):
                last = self.run_dispatch("review", *args).stdout.strip().splitlines()[-1]
                self.assertTrue(last.startswith("[Next]"), last)
                if session:
                    self.assertIn(f"`--resume {session}`", last)
                else:
                    self.assertNotIn("--resume", last)
        self.assertNotIn("--resume", self.run_dispatch("work", "--files", "tracked.txt").stdout)
        self.env["DISPATCH_TEST_MODE"] = "fail"
        self.assertNotIn("--resume", self.run_dispatch("review", *GPT).stdout.strip().splitlines()[-1])

    def test_new_git_work_tree_attaches_staged_and_untracked_files(self):
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")
        (self.cwd / ".gitignore").write_bytes(b".fable-advisor/\n")
        (self.cwd / "staged.txt").write_bytes(b"Staged before first commit.\n")
        self.git("add", ".gitignore", "staged.txt")
        (self.cwd / "new.txt").write_bytes(b"Untracked before first commit.\n")
        call, _ = self.assert_result(self.run_dispatch("review"), "review")
        self.assertIn("+Staged before first commit.", call["spec"]["objective"])
        self.assertIn("+Untracked before first commit.", call["spec"]["objective"])

    def seed_cooldown(self, lane):
        self.cooldown.mkdir(parents=True, exist_ok=True)
        date = datetime.now(timezone.utc).replace(microsecond=0)
        (self.cooldown / "seed.json").write_text(json.dumps(dict(
            lane=lane, failed_at=date.isoformat(), error_class=f"{lane}_failed",
        )), encoding="utf-8")

    def test_codex_cooldown_failure_and_force(self):
        result = self.run_dispatch("review", *GPT, env={"DISPATCH_TEST_MODE": "fail"}, slug="failed")
        _, receipt = self.assert_result(result, "review", "codex_failed")
        self.assertEqual(receipt["exit_status"], 9)
        files = list(self.cooldown.glob("*.json"))
        self.assertEqual(len(files), 1)
        record = json.loads(files[0].read_text(encoding="utf-8"))
        self.assertEqual((record["lane"], record["error_class"]), ("codex", "codex_failed"))
        end = datetime.fromisoformat(record["failed_at"].replace("Z", "+00:00")) + timedelta(seconds=300)
        blocked = self.assert_rejected("review", end.isoformat(timespec="milliseconds").replace("+00:00", "Z"), *GPT)
        self.assertIn("--force", blocked.stderr)
        call, _ = self.assert_result(self.run_dispatch("review", *GPT, "--force"), "review")
        self.assertNotIn("force", call["spec"])
        self.assertNotIn("lane", call["spec"])

    def test_codex_idle_timeout_records_cooldown(self):
        plugin = self.root / "plugin"
        scripts = plugin / "scripts"
        orchestration = plugin / "skills/orchestration"
        scripts.mkdir(parents=True)
        orchestration.mkdir(parents=True)
        for name in ("dispatch.mjs", "run-codex.mjs", "runner-common.mjs"):
            shutil.copyfile(SCRIPT.with_name(name), scripts / name)
        name = "lane-preamble-report.md"
        shutil.copyfile(SCRIPT.parents[1] / "skills/orchestration" / name, orchestration / name)
        runner = scripts / "run-codex.mjs"
        source = runner.read_text(encoding="utf-8")
        default = "const DEFAULT_IDLE_TIMEOUT_SEC = 600;"
        self.assertIn(default, source)
        runner.write_text(source.replace(default, "const DEFAULT_IDLE_TIMEOUT_SEC = 0.3;"), encoding="utf-8", newline="\n")
        self.script = scripts / "dispatch.mjs"

        result = self.run_dispatch("review", *GPT, env={"DISPATCH_TEST_MODE": "wait"})
        _, receipt = self.assert_result(result, "review", "idle_timeout")
        self.assertEqual(result.stdout.splitlines()[2], "verdict: (empty report)")
        self.assertEqual(receipt["idle_timeout_sec"], 0.3)
        records = [json.loads(file.read_bytes()) for file in self.cooldown.glob("*.json")]
        self.assertEqual([(entry["lane"], entry["error_class"]) for entry in records], [("codex", "idle_timeout")])
        self.assert_rejected("review", "after idle_timeout", *GPT, slug="retry")
        shutil.copyfile(SCRIPT.parents[1] / "skills/orchestration/lane-preamble.md", orchestration / "lane-preamble.md")
        result = self.run_dispatch("work", "--force", "--verification", "echo skipped", slug="idle-work",
                                   env={"DISPATCH_TEST_MODE": "wait"})
        self.assert_result(result, "work", "idle_timeout")
        self.assertEqual(result.stdout.splitlines()[1],
                         "verification: not run; the run ended before its 1 verification command(s)")

    def test_agy_force_is_in_spec_and_bypasses_runner_cooldown(self):
        self.seed_cooldown("agy")
        result = self.run_dispatch("plan", slug="blocked")
        self.assertEqual(result.returncode, 1)
        self.assertIn("run: cooldown: ", result.stdout)
        self.assertEqual(self.calls(), [])
        forced = self.run_dispatch("plan", "--force")
        call, _ = self.assert_result(forced, "plan")
        self.assertIs(call["spec"]["force"], True)
        self.assertEqual(call["spec"]["lane"], "agy")
        launches = [event[1][1:] for event in self.read_log(self.activity_path) if event[0] == "runner"]
        self.assertEqual(launches[-1],
                         ["--spec", str(self.control / "pending/job.json"), "--cwd", str(self.cwd), "--force"])

    def test_recursive_entry_is_rejected_before_spec(self):
        for name in ("plan", "review"):
            with self.subTest(scene=name):
                self.assert_rejected(name, "FABLE_LANE_ACTIVE=1", env={"FABLE_LANE_ACTIVE": "1"})

    def test_third_review_counts_each_finished_receipt_once(self):
        self.init_git()
        receipts = self.control / "receipts"
        receipts.mkdir(parents=True)
        for i, keys in enumerate((
            dict(codex_session_id="old-session", resumed_from="old-session"),
            dict(resumed_from="old-session"),
            dict(codex_session_id="unrelated"),
        )):
            record = dict(lane_finished_at=datetime.now(timezone.utc).isoformat(), **keys)
            (receipts / f"fixture-{i}.json").write_text(json.dumps(record), encoding="utf-8")
        # Receipts of runs whose lane never ran are not rounds.
        stopped = datetime.now(timezone.utc).isoformat()
        for i, (error, finished) in enumerate((("cooldown", None), ("agy_unavailable", None),
                                               ("interrupted", None), ("interrupted", stopped))):
            record = dict(error_class=error, resumed_from="old-session", lane_finished_at=finished)
            (receipts / f"unrun-{i}.json").write_text(json.dumps(record), encoding="utf-8")
        call, receipt = self.assert_result(self.run_dispatch("review", *GPT, "--resume", "old-session"), "review")
        self.assertTrue(call["spec"]["objective"].startswith("=== Round 3 ===\nUser objective.\n\nInstructions for review."))
        self.assertEqual(call["spec"]["resume_session_id"], "old-session")
        self.assertIn("resume", call["args"])
        self.assertEqual(receipt["resumed_from"], "old-session")

    def test_tier_defaults_and_overrides(self):
        self.init_git()
        for name, flags, model, effort in (
            ("review", (), "gpt-6.3-astra", "high"),
            ("review", ("--tier", "crux"), "gpt-6.3-astra", "high"),
            ("review", GEMINI, "gemini-4-neon", None),
            ("plan", (), "gemini-4-neon", "xhigh"),
            ("plan", ("--tier", "crux"), "gemini-4-neon", "xhigh"),
            ("work", ("--tier", "crux"), "gpt-6.3-astra", "high"),
            ("review", ("--effort", "low"), "gpt-6.3-astra", "low"),
            ("review", ("--tier", "crux", *GPT, "--effort", "high"), "gpt-6.3-astra", "high"),
            ("review", ("--model", "gpt-6.2-sol", "--effort", "low"), "gpt-6.2-sol", "low"),
            ("review", ("--model", "gpt-6.2-sol"), "gpt-6.2-sol", None),
            ("plan", ("--model", "gemini-4-neon-xhigh"), "gemini-4-neon-xhigh", None),
            ("work", ("--model", "future-model"), "future-model", None),
        ):
            with self.subTest(name=name, flags=flags):
                result = self.run_dispatch(name, *flags)
                call, receipt = self.assert_result(result, name)
                self.assertEqual(call["spec"]["model"], model)
                self.assertEqual(call["lane"], "agy" if model.startswith("gemini-") else "codex")
                self.assertEqual(receipt["verification"], [])
                if flags == GEMINI:
                    self.assertEqual(receipt["effort"], "xhigh")
                if effort is None:
                    self.assertNotIn("effort", call["spec"])
                else:
                    self.assertEqual(call["spec"]["effort"], effort)
                if model == "future-model":
                    self.assertIn("future-model is not on the known list", result.stderr)
                    self.assertNotIn("--effort", call["args"])
                if model == "gpt-6.2-sol" and effort is None:
                    self.assertEqual(call["args"][call["args"].index("--effort") + 1], "high")

    def test_pending_slug_collision_preserves_original(self):
        file = self.control / "pending/job.json"
        file.parent.mkdir(parents=True)
        raw = b'{"existing":true}\n'
        file.write_bytes(raw)
        self.assert_rejected("review", "Choose a different --slug")
        self.assertEqual(file.read_bytes(), raw)

    def test_pending_collision_precedes_large_diff_collection(self):
        self.init_git()
        (self.cwd / "large.txt").write_bytes(b"large" * 15_000 + b"\n")
        pending = self.control / "pending/job.json"
        pending.parent.mkdir(parents=True)
        pending.write_bytes(b"existing pending spec\n")
        self.assert_rejected("review", "Choose a different --slug")
        self.assertEqual(pending.read_bytes(), b"existing pending spec\n")

    @unittest.skipIf(os.name == "nt", "POSIX signal delivery")
    def test_forward_signals_and_remove_diff_after_interruption(self):
        self.init_git()
        (self.cwd / "large.txt").write_text("large" * 15_000, encoding="utf-8")
        for stop in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signal=stop):
                ready = self.root / "cli-ready"
                ready.unlink(missing_ok=True)
                cmd, env = self.launch_args("review", GPT, ("--objective", "Interruptible."), stop.name,
                                            {"DISPATCH_TEST_MODE": "wait"})
                with subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                      encoding="utf-8") as child:
                    try:
                        deadline = time.monotonic() + 5
                        while not ready.exists() and child.poll() is None and time.monotonic() < deadline:
                            time.sleep(0.02)
                        self.assertTrue(ready.exists())
                        child.send_signal(stop)
                        stdout, stderr = child.communicate(timeout=10)
                    finally:
                        if child.poll() is None:
                            child.terminate()
                            child.communicate(timeout=10)
                    result = subprocess.CompletedProcess(cmd, child.returncode, stdout, stderr)
                call, _ = self.assert_result(result, "review", "interrupted")
                self.assertFalse(Path(call["diff_file"]).exists())
        self.assertFalse(self.cooldown.exists())


if __name__ == "__main__":
    unittest.main()
