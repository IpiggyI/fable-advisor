#!/usr/bin/env python3
"""Exercise judgment reminders against host-shaped JSONL transcripts."""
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


HOOK = Path(__file__).resolve().parents[1] / "plugin/hooks/judgment-reminder.py"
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


class JudgmentReminder(unittest.TestCase):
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
        self.assertNotIn(b'"permissionDecision"', run.stdout)
        self.assertNotIn(b'"decision"', run.stdout)
        return json.loads(run.stdout), run.stderr

    def silent(self, **updates):
        self.assertEqual(self.run_hook(**updates), ({}, b""))

    def reminded(self, fragment="this session has no judgment line", **updates):
        output, error = self.run_hook(**updates)
        self.assertEqual(error, b"")
        message = output["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(output, {"hookSpecificOutput": {
            "hookEventName": "PostToolUse", "additionalContext": message,
        }})
        self.assertIn(fragment, message)
        self.assertTrue(message.startswith("fable-advisor judgment reminder: "))

    def test_exempt_entries_and_paths(self):
        self.silent(env=dict(self.env, CLAUDE_CODE_ENTRYPOINT="sdk-cli"))
        self.silent(agent_id=None)
        self.silent(tool_name="Bash")
        for target in ("", "../outside.py", "/WORKSPACE/PROJECT-other/file.py", "C:/files/write",
                       ".ScRaTcH/task/a", ".memory/state", ".fable-advisor/state",
                       ".trellis/task", "src/../.scratch/task", ".ClAuDe-x/Projects/one/Memory/file",
                       ".claude/PLANS/file", "inside/TeMp/file", "inside/Scratchpad/file"):
            with self.subTest(target=target):
                self.silent(tool_input={"file_path": target})
        self.silent(cwd="/", tool_input={"file_path": "/TMP/foo"})
        self.silent(cwd=r"C:\Repo", tool_input={"file_path": r"c:/REPO/.SCRATCH\state"})
        self.silent(tool_name="NotebookEdit", tool_input={"notebook_path": ".scratch/book"})
        self.assertFalse(self.state.exists())

    def test_write_matchers_and_windows_relative_paths(self):
        for name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            with self.subTest(name=name):
                field = "notebook_path" if name == "NotebookEdit" else "file_path"
                target = r"c:/rEpO\src\not-temp\book" if name == "Edit" else r"src\book"
                self.reminded(tool_name=name, tool_input={field: target},
                            cwd=r"C:\Repo", session_id=name)

    def test_once_per_session_and_per_record_and_line(self):
        self.reminded()
        self.silent(tool_use_id="write-2")
        self.reminded(session_id="session-2")
        first = judgment(CODING)
        self.write(user(), first)
        self.reminded("marked who=self")
        self.write(user(), first, user("follow-up"))
        self.silent(tool_use_id="write-3")
        second = dict(first, uuid="another-record")
        self.write(user(), first, second)
        self.reminded("marked who=self")
        self.write(user(), first, judgment(CODING + "\n" + READONLY))
        self.reminded("marked who=self")
        self.silent()
        self.assertEqual(len(list((self.state / "reminded").iterdir())), 5)

    def test_launch_root_after_cd(self):
        self.write({}, {"cwd": 1}, {"cwd": ""}, {"cwd": r"\\?\C:\Repo"}, user(cwd="C:/repo/a"))
        with self.subTest("scratch"):
            self.silent(cwd="c:/repo/.scratch/x", tool_input={"file_path": "C:/repo/.scratch/x/a.md"})
        with self.subTest("sibling subtree"):
            self.reminded(cwd="c:/repo/a", tool_input={"file_path": "C:/Repo/b/c.ts"})
        with self.subTest("nested coordination"):
            self.reminded(cwd="c:/repo/a", tool_input={"file_path": ".scratch/x"}, session_id="nested")

    def test_current_root_outside_launch_or_without_cwd(self):
        for index, header in enumerate(({"cwd": "/workspace/project"}, {})):
            with self.subTest(header=header):
                self.write(header, user())
                cwd = "/workspace/sibling"
                self.silent(cwd=cwd, tool_input={"file_path": "../outside/a"})
                self.silent(cwd=cwd, tool_input={"file_path": ".scratch/x"})
                self.reminded(cwd=cwd, tool_input={"file_path": cwd + "/src/d.ts"},
                              session_id=str(index))

    def test_coordination_paths_only_at_root(self):
        for target in (".agent-discuss/x", "docs/adr/x", "docs/agents/x",
                       "CONTEXT.md", "AGENTS.md", "CLAUDE.md"):
            with self.subTest(target=target):
                self.silent(tool_input={"file_path": target}, session_id=target.replace("/", "-"))
        for target in ("docs/zh/x.md", "src/CLAUDE.md", "docs/adr-other/x"):
            self.reminded(tool_input={"file_path": target}, session_id=target.replace("/", "-"))

    def test_unit_fields_and_wrapping(self):
        for index, text in enumerate(("- " + CODING, "* " + CODING, "+ " + CODING, "1. " + CODING,
                                      "1) " + CODING, "`" + CODING + "`", "```\n- " + CODING + "\n```",
                                      "Unit: fix basis=patch files=read-only who=self")):
            self.write(user(), judgment(text))
            self.reminded("marked who=self", session_id=str(index))
        for text in ("Unit: fix   who=worker   basis=patch",
                     "Unit: fix basis=code dial=diagnose who=advisor files=a",
                     "Unit: fix who=explorer who=bogus files=x basis=patch"):
            self.write(user(), judgment(CODING + "\n" + text))
            self.silent()
        for index, text in enumerate(("Unit: fix who=bogus who=self basis=patch",
                                      "Unit: fix who=self basis=", "Unit: who=self basis=patch")):
            self.write(user(), judgment(text))
            self.reminded(session_id=f"invalid-{index}")

    def test_latest_main_thread_judgment_spans_user_turns(self):
        worker = judgment("Unit: work who=worker basis=patch", "worker")
        self.write(user(), judgment(CODING), worker, user("follow-up", planContent=CODING),
                   dict(judgment(CODING), sessionId="other"), dict(judgment(CODING), isSidechain=True),
                   dict(judgment(CODING), agentId="subagent"))
        self.silent()
        self.assertFalse(self.state.exists())

    def test_absolute_aliases_of_workspace_writes(self):
        for cwd in (r"C:\Repo", "/workspace/Project"):
            self.silent(cwd=cwd, tool_input={"file_path": r"\\server\share\a.py"})
        self.assertFalse(self.state.exists())
        for cwd, target in (
            (r"C:\Repo", r"\\?\C:\Repo\src\a.py"),
            ("/workspace/Project", "//workspace/Project/src/a.py"),
        ):
            with self.subTest(cwd=cwd):
                self.reminded(cwd=cwd, tool_input={"file_path": target}, session_id=str(len(cwd)))

    def test_parallel_writes_claim_one_marker(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda n: self.run_hook(tool_use_id=f"write-{n}"), (1, 2)))
        self.assertEqual([error for _, error in results], [b"", b""])
        self.assertEqual(sum(bool(output) for output, _ in results), 1)

    def test_missing_session_or_unwritable_directory(self):
        del self.payload["session_id"]
        output, error = self.run_hook()
        self.assertEqual(output, {})
        self.assertIn(b"session_id", error)
        self.state.mkdir()
        (self.state / "reminded").touch()
        output, error = self.run_hook(session_id="session-1")
        self.assertEqual(output, {})
        self.assertIn(b"reminded", error)

    def test_bad_payload_or_transcript_fails_open_with_one_diagnostic(self):
        for kwargs in ({"raw": b"[broken"}, {"raw": b"\xff"}, {"transcript_path": None},
                       {"transcript_path": str(self.root / "missing.jsonl")}):
            with self.subTest(kwargs=kwargs):
                output, error = self.run_hook(**kwargs)
                self.assertEqual(output, {})
                self.assertEqual(len(error.splitlines()), 1)
        self.assertFalse(self.state.exists())

    def test_malformed_transcript_structures_are_skipped(self):
        for index, malformed in enumerate((
            assistant("missing-text", {"type": "text"}),
            assistant("nonstring-text", {"type": "text", "text": [CODING]}),
            {"type": "assistant", "message": ["malformed"]},
            assistant([], {"type": "text", "text": CODING}),
        )):
            with self.subTest(index=index):
                self.write(user(), malformed)
                self.reminded(session_id=f"malformed-{index}")
        self.write(user(), judgment(CODING), user("wrong-boundary", content=[{"type": []}]))
        self.reminded("marked who=self")

    def test_chunked_reverse_scan_keeps_utf8_and_stops_at_judgment(self):
        hook = runpy.run_path(str(HOOK))
        row = judgment(f"Unit: {'中' * 60_000} invalid-byte who=self basis=code")
        unit = json.dumps(row, ensure_ascii=False).encode("utf-8").replace(b"invalid-byte", b"\xff")
        tail = b"\n".join((json.dumps(user()).encode("utf-8"), unit, b"{\xffbroken"))
        prefix = b"x" * (256 * 1024) + b"\n"

        class TailOnly(BytesIO):
            def read(self, size=-1):
                if size < 0 or self.tell() < len(prefix) - 64 * 1024:
                    raise AssertionError("read reached history before the latest judgment")
                return super().read(size)

        with patch("builtins.open", return_value=TailOnly(prefix + tail)):
            who, (uuid, line) = hook["latest_judgment"]("transcript", "session-1")
        self.assertEqual(who, "self")
        self.assertEqual(uuid, row["uuid"])
        self.assertIn("中" * 60_000, line)


if __name__ == "__main__":
    unittest.main()
