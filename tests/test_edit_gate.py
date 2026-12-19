#!/usr/bin/env python3
"""Exercise write decisions against host-shaped JSONL transcripts."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


HOOK = Path(__file__).resolve().parents[1] / "plugin/hooks/edit-gate.py"
CODING = "Unit: implement who=self basis=local patch"
READONLY = "Unit: review who=self basis=只读排查"
PRIVATE = "private-transcript-marker"


def user(uuid="user-1", content=PRIVATE, **fields):
    return {"type": "user", "uuid": uuid, "message": {"content": content},
            "origin": {"kind": "human"}, "promptSource": "typed", **fields}


def assistant(message_id, block):
    return {"type": "assistant", "uuid": f"row-{message_id}-{block['type']}",
            "message": {"id": message_id, "content": [block]}}


def judgment(text, message_id="message-1"):
    return assistant(message_id, {"type": "text", "text": text})


def call(name, call_id, message_id="gate-message"):
    return assistant(message_id, {"type": "tool_use", "name": name, "id": call_id, "input": {}})


def result(call_id, content, *, response=None, error=False, message_id="gate-message"):
    block = {"type": "tool_result", "tool_use_id": call_id, "content": content}
    if error:
        block["is_error"] = True
    return {"type": "user", "uuid": f"result-{call_id}", "message": {"content": [block]},
            "toolUseResult": response, "sourceToolAssistantUUID": f"row-{message_id}-tool_use"}


def answer(call_id="ask"):
    return result(call_id, "Answered", response={"questions": [], "answers": {}, "annotations": {}})


def rejected(call_id="plan"):
    return result(call_id, "User has approved your plan", response={"plan": CODING}, error=True)


class EditGate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cwd = self.root / "work"
        self.cwd.mkdir()
        self.transcript = self.root / "transcript.jsonl"
        self.home = self.root / "home"
        self.home.mkdir()
        self.state = self.home / ".fable-advisor"
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        CLAUDE_CODE_ENTRYPOINT="cli", PYTHONDONTWRITEBYTECODE="1")
        # The host path fixtures stay independent of the system temporary-directory exemption.
        self.payload = {"cwd": "/workspace/Project", "session_id": "session-1",
                        "transcript_path": str(self.transcript), "prompt_id": "",
                        "tool_name": "Write", "tool_input": {"file_path": "src/file.py"},
                        "tool_use_id": "write-1"}
        self.write(user())

    def write(self, *rows):
        self.transcript.write_bytes(b"\n".join(
            row if isinstance(row, bytes) else json.dumps(row, ensure_ascii=False).encode("utf-8")
            for row in rows
        ))

    def run_hook(self, raw=None, *, env=None, **updates):
        if raw is None:
            raw = json.dumps(dict(self.payload, **updates)).encode("utf-8")
        run = subprocess.run([sys.executable, str(HOOK)], input=raw, cwd=self.cwd,
                             env=self.env if env is None else env, capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotIn(PRIVATE.encode(), run.stdout + run.stderr)
        return json.loads(run.stdout), run.stderr

    def allowed(self, **updates):
        self.assertEqual(self.run_hook(**updates), ({}, b""))

    def denied(self, **updates):
        output, error = self.run_hook(**updates)
        self.assertEqual(error, b"")
        self.assertIn("hookSpecificOutput", output)
        decision = output["hookSpecificOutput"]
        self.assertEqual(decision["hookEventName"], "PreToolUse")
        self.assertEqual(decision["permissionDecision"], "deny")
        reason = decision["permissionDecisionReason"]
        for fragment in ("Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>",
                         "in a message before the write", "same message", "new feature",
                         "two or more modules", "GPT lane", "wait for user approval"):
            self.assertIn(fragment, reason)
        self.assertNotIn("retry", reason.lower())
        return reason

    def test_exempt_entries_and_paths(self):
        self.allowed(env=dict(self.env, CLAUDE_CODE_ENTRYPOINT="sdk-cli"))
        self.allowed(agent_id=None)
        self.allowed(tool_name="Bash")
        for target in ("", "../outside.py", "/WORKSPACE/PROJECT-other/file.py", "C:/files/write",
                       ".ScRaTcH/task/a", ".memory/state", ".fable-advisor/state",
                       ".trellis/task", "src/../.scratch/task", ".ClAuDe-x/Projects/one/Memory/file",
                       ".claude/PLANS/file", "inside/TeMp/file", "inside/Scratchpad/file"):
            with self.subTest(target=target):
                self.allowed(tool_input={"file_path": target})
        self.allowed(cwd="/", tool_input={"file_path": "/TMP/foo"})
        self.allowed(cwd=r"C:\Repo", tool_input={"file_path": r"c:/REPO/.SCRATCH\state"})
        self.allowed(tool_name="NotebookEdit", tool_input={"notebook_path": ".scratch/book"})
        self.assertFalse(self.state.exists())

    def test_write_matchers_and_windows_relative_paths(self):
        for name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            with self.subTest(name=name):
                field = "notebook_path" if name == "NotebookEdit" else "file_path"
                target = r"c:/rEpO\src\not-temp\book" if name == "Edit" else r"src\book"
                self.denied(tool_name=name, tool_input={field: target},
                            cwd=r"C:\Repo", session_id=name)

    def test_missing_unit_denied_until_judgment(self):
        self.assertIn("No Unit: judgment", self.denied())
        self.denied(tool_use_id="write-2")
        self.write(user(), judgment(CODING))
        self.allowed(tool_use_id="write-3")
        self.write(user(), judgment(CODING), user("user-2", origin=None))
        self.denied(tool_use_id="write-4")
        self.assertFalse(self.state.exists())

    def test_launch_root_after_cd(self):
        self.write({}, {"cwd": 1}, {"cwd": ""}, {"cwd": r"\\?\C:\Repo"}, user(cwd="C:/repo/a"))
        with self.subTest("scratch"):
            self.allowed(cwd="c:/repo/.scratch/x", tool_input={"file_path": "C:/repo/.scratch/x/a.md"})
        with self.subTest("sibling subtree"):
            self.denied(cwd="c:/repo/a", tool_input={"file_path": "C:/Repo/b/c.ts"})
        with self.subTest("nested coordination"):
            self.denied(cwd="c:/repo/a", tool_input={"file_path": ".scratch/x"}, session_id="nested")

    def test_current_root_outside_launch_or_without_cwd(self):
        for header in ({"cwd": "/workspace/project"}, {}):
            with self.subTest(header=header):
                self.write(header, user())
                cwd = "/workspace/sibling"
                self.allowed(cwd=cwd, tool_input={"file_path": "../outside/a"})
                self.allowed(cwd=cwd, tool_input={"file_path": ".scratch/x"})
                for index in range(2):
                    self.denied(cwd=cwd, tool_input={"file_path": cwd + "/src/d.ts"},
                                tool_use_id=str(index), session_id=str(header))

    def test_coordination_paths_only_at_root(self):
        for target in (".agent-discuss/x", "docs/adr/x", "docs/agents/x",
                       "CONTEXT.md", "AGENTS.md", "CLAUDE.md"):
            with self.subTest(target=target):
                self.allowed(tool_input={"file_path": target}, session_id=target)
        for target in ("docs/zh/x.md", "src/CLAUDE.md", "docs/adr-other/x"):
            self.denied(tool_input={"file_path": target}, session_id=target)

    def test_unit_fields_and_wrapping(self):
        for text in ("- " + CODING, "* " + CODING, "+ " + CODING, "1. " + CODING,
                     "1) " + CODING, "`" + CODING + "`", "Unit: fix   who=worker   basis=patch",
                     "Unit: fix basis=code dial=diagnose who=advisor files=a",
                     "Unit: fix who=explorer who=bogus files=x basis=patch",
                     "```\n- " + CODING + "\n```"):
            with self.subTest(text=text):
                self.write(user(), judgment(text))
                self.allowed(session_id=text)
        for text in ("Unit: fix who=bogus who=self basis=patch", "Unit: fix who=self basis=",
                     "Unit: who=self basis=patch", "Unit: fix basis=patch files=read-only who=self"):
            with self.subTest(text=text):
                self.write(user(), judgment(text))
                self.denied(session_id=text)

    def test_queued_human_only_resets_scope(self):
        for origin in ("peer", "task-notification", "human"):
            row = {"type": "attachment", "attachment": {
                "type": "queued_command", "origin": {"kind": origin}}}
            self.write(user(), judgment(CODING), row)
            if origin == "human":
                self.denied()
            else:
                self.allowed()

    def test_absolute_aliases_still_gate_workspace_writes(self):
        for cwd in (r"C:\Repo", "/workspace/Project"):
            self.allowed(cwd=cwd, tool_input={"file_path": r"\\server\share\a.py"})
        self.assertFalse(self.state.exists())
        for cwd, target in (
            (r"C:\Repo", r"\\?\C:\Repo\src\a.py"),
            ("/workspace/Project", "//workspace/Project/src/a.py"),
        ):
            with self.subTest(cwd=cwd):
                self.denied(cwd=cwd, tool_input={"file_path": target}, session_id=cwd)

    def test_latest_judgment_wins_and_basis_controls_readonly(self):
        self.write(user(), judgment(CODING), judgment(READONLY, "message-2"))
        self.assertIn("read-only work", self.denied())
        self.write(user(), judgment(READONLY + "\nUnit: 诊断 who=self basis=implement"))
        self.allowed(session_id="new-session")

    def test_known_non_user_rows_do_not_reset_scope(self):
        ignored = [
            user("notice", "<task-notification>done", origin={"kind": "task-notification"}),
            user("legacy-notice", "<task-notification>done", origin=None),
            user("interrupted", "[Request interrupted by user]", origin=None, rowSource="harness"),
            user("legacy-interrupted", "[Request interrupted by user]", origin=None),
            user("summary", "This session is being continued", origin=None, isCompactSummary=True),
            user("meta", "Injected skill", origin=None, isMeta=True),
            result("other-tool", PRIVATE, response={"plan": CODING}),
            {"type": "attachment", "message": {"content": PRIVATE}},
        ]
        for row in ignored:
            with self.subTest(row=row["type"]):
                self.write(user(), judgment(CODING), row)
                self.allowed()
        self.assertFalse(self.state.exists())
        self.write(user())
        self.denied()
        self.write(user(), *ignored)
        self.denied()

    def test_gate_requires_fresh_judgment_on_every_write(self):
        for name, gate_result, call_id in (
            ("AskUserQuestion", answer(), "ask"), ("ExitPlanMode", rejected(), "plan"),
        ):
            with self.subTest(name=name):
                self.write(user(), judgment(CODING), call(name, call_id), gate_result)
                self.assertIn("requires a new Unit:", self.denied(session_id=name))
                self.write(user(), judgment(CODING), call(name, call_id),
                           gate_result, call("AskUserQuestion", "later"), answer("later"))
                self.denied(session_id=name)
        self.write(user(), call("AskUserQuestion", "ask"), answer(), judgment(CODING))
        self.allowed(session_id="judged-after-answer")

    def test_out_of_order_tool_results_use_latest_result(self):
        self.write(user(), call("AskUserQuestion", "ask"), call("ExitPlanMode", "plan"),
                   result("plan", "Approved", response={"plan": CODING}), answer())
        self.denied()

    def test_rejected_exit_plan_mode_still_denies(self):
        self.denied()
        self.write(user(), call("ExitPlanMode", "plan"),
                   result("plan", "The user doesn't want to proceed with this tool use", error=True))
        self.denied(tool_use_id="write-2")

    def test_approved_plan_paths_and_latest_real_user(self):
        approved = result("plan", "Alternate approval wording", response={"plan": CODING})
        fallback = result("plan", "User has approved your plan and wants to proceed")
        for approval in (approved, fallback):
            self.write(user(), call("ExitPlanMode", "plan"), approval, judgment(READONLY))
            self.allowed()
        self.write({"type": "system"}, user("clear", "Implement the following plan:",
                                           origin=None, planContent=CODING))
        self.allowed()
        self.assertFalse(self.state.exists())
        self.write(user("clear", origin=None, planContent=CODING), user("follow-up"))
        self.denied()

    def test_judgments_visible_on_next_write_until_answer(self):
        for session, text_id in (("split", "rejected-write"), ("unrelated", "correction")):
            with self.subTest(session=session):
                self.write(user())
                self.denied(session_id=session)
                self.write(user(), judgment(CODING, text_id), call("Write", "write-1", "rejected-write"),
                           result("write-1", "PreToolUse:Write hook error", error=True,
                                  message_id="rejected-write"))
                self.allowed(session_id=session, tool_use_id="write-2")
                self.allowed(session_id=session, tool_use_id="write-3")
                self.write(user(), call("AskUserQuestion", "ask"), answer())
                self.denied(session_id=session, tool_use_id="write-4")

    def test_parallel_writes_both_denied(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda n: self.run_hook(tool_use_id=f"write-{n}"), (1, 2)))
        self.assertEqual([error for _, error in results], [b"", b""])
        self.assertEqual(sum(output.get("hookSpecificOutput", {}).get("permissionDecision") == "deny"
                             for output, _ in results), 2)

    def test_bad_payload_or_transcript_fails_open_with_one_diagnostic(self):
        for kwargs in ({"raw": b"[broken"}, {"raw": b"\xff"}, {"transcript_path": None},
                       {"transcript_path": str(self.root / "missing.jsonl")}):
            with self.subTest(kwargs=kwargs):
                output, error = self.run_hook(**kwargs)
                self.assertEqual(output, {})
                self.assertEqual(len(error.splitlines()), 1)
        self.assertFalse(self.state.exists())

    def test_malformed_transcript_structures_do_not_disable_gate(self):
        for index, malformed in enumerate((
            assistant("missing-text", {"type": "text"}),
            assistant("nonstring-text", {"type": "text", "text": [CODING]}),
            {"type": "assistant", "message": ["malformed"]},
            assistant([], {"type": "text", "text": CODING}),
            call("Write", []),
            result([], PRIVATE),
        )):
            with self.subTest(index=index):
                self.write(user(), malformed)
                self.assertIn("No Unit: judgment", self.denied(session_id=f"malformed-{index}"))
        self.write(user(), judgment(CODING), user("wrong-boundary", content=[{"type": []}]))
        self.allowed(session_id="valid-judgment-before-bad-record")

    def test_chunked_reverse_scan_keeps_utf8_and_stops_at_user(self):
        hook = runpy.run_path(str(HOOK))
        row = judgment(f"Unit: {'中' * 60_000} invalid-byte who=self basis=code")
        unit = json.dumps(row, ensure_ascii=False).encode("utf-8").replace(b"invalid-byte", b"\xff")
        tail = b"\n".join((json.dumps(user()).encode("utf-8"), unit, b"{\xffbroken"))
        prefix = b"x" * (256 * 1024) + b"\n"

        class TailOnly(BytesIO):
            def read(self, size=-1):
                if size < 0 or self.tell() < len(prefix) - 64 * 1024:
                    raise AssertionError("read reached history before the latest user")
                return super().read(size)

        with patch("builtins.open", return_value=TailOnly(prefix + tail)):
            scope = hook["TranscriptScope"]().read("transcript")
        self.assertEqual(scope.outer["uuid"], "user-1")
        self.assertIsNone(scope.reason())

    def test_existing_state_directory_preserves_deny(self):
        self.state.mkdir()
        output, error = self.run_hook()
        self.assertEqual(output["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(error, b"")


if __name__ == "__main__":
    unittest.main()
