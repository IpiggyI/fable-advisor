#!/usr/bin/env python3
"""Exercise the output reminder against host-shaped payloads and transcripts."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HOOK = Path(__file__).resolve().parents[1] / "plugin/hooks/output-reminder.py"
PRIVATE = "private-output-marker"


def call(size, tool="Bash"):
    return {"tool_name": tool, "tool_input": {}, "tool_use_id": "call",
            "tool_response": (PRIVATE + "x" * size)[:size]}


def prompt(prompt_id, kind="human"):
    return {"type": "user", "promptId": prompt_id, "origin": {"kind": kind},
            "message": {"content": "text"}}


def tool_result(prompt_id, text="result"):
    return {"type": "user", "promptId": prompt_id,
            "message": {"content": [{"type": "tool_result", "content": text}]}}


class OutputReminder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.transcript = self.home / "transcript.jsonl"
        self.state = self.home / ".fable-advisor/reminded/session-1-output.json"
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        CLAUDE_CODE_ENTRYPOINT="cli", PYTHONDONTWRITEBYTECODE="1")
        self.write(prompt("one"))

    def write(self, *rows):
        self.transcript.write_bytes(b"\n".join(
            row if isinstance(row, bytes) else json.dumps(row).encode() for row in rows))

    def run_hook(self, *calls, raw=None, env=None, **updates):
        if raw is None:
            raw = json.dumps({"session_id": "session-1", "transcript_path": str(self.transcript),
                              "prompt_id": "one", "tool_calls": calls, **updates}).encode()
        run = subprocess.run([sys.executable, str(HOOK)], input=raw, env=env or self.env,
                             capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotIn(PRIVATE.encode(), run.stdout + run.stderr)
        self.assertNotIn(b'"decision"', run.stdout)
        self.assertNotIn(b'"continue"', run.stdout)
        return json.loads(run.stdout), run.stderr

    def silent(self, *calls, **updates):
        self.assertEqual(self.run_hook(*calls, **updates), ({}, b""))

    def reminded(self, *calls, **updates):
        output, error = self.run_hook(*calls, **updates)
        self.assertEqual(error, b"")
        message = output["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(output, {"hookSpecificOutput": {
            "hookEventName": "PostToolBatch", "additionalContext": message}})
        self.assertTrue(message.startswith("fable-advisor output reminder: "))
        self.assertIn("`Explore` with `model: haiku` and `effort: high`", message)

    def test_accumulates_and_reminds_once(self):
        self.silent(call(60_000), call(40_000, "Read"))
        self.reminded(call(1, "Grep"))
        self.silent(call(200_000, "Glob"))

    def test_counts_only_visible_text_of_the_four_tools(self):
        image = {"type": "image", "source": {"data": "x" * 200_000}}
        self.silent({**call(0, "Read"), "tool_response": [image]}, call(200_000, "Agent"),
                    call(200_000, "WebFetch"), {**call(0), "tool_response": None})
        self.assertFalse(self.state.exists())
        self.reminded({**call(0, "Read"), "tool_response": [image, {"type": "text", "text": "x" * 100_001}]})

    def test_user_message_resets_the_count(self):
        self.reminded(call(100_001))
        self.write(prompt("one"), prompt("two"), tool_result("two", "x" * 200_000), b"{broken")
        self.silent(call(100_000), prompt_id="two")
        self.reminded(call(1), prompt_id="two")

    def test_other_prompts_keep_the_count(self):
        rows = [prompt("one")]
        self.silent(call(60_000))
        for kind in ("task-notification", "plugin", "peer"):
            rows += [prompt(kind, kind), tool_result(kind)]
            self.write(*rows)
            self.silent(call(10_000), prompt_id=kind)
        rows.append(prompt("last", "task-notification"))
        self.write(*rows)
        self.reminded(call(10_001), prompt_id="last")
        self.write(*rows, prompt("later", "task-notification"))
        self.silent(call(200_000), prompt_id="later")

    def test_user_message_without_counted_output_still_resets(self):
        self.reminded(call(100_001))
        self.write(prompt("one"), tool_result("one"), prompt("two"), prompt("done", "task-notification"))
        self.silent(call(100_000), prompt_id="done")
        self.reminded(call(1), prompt_id="done")

    def test_sessions_are_separate(self):
        self.silent(call(60_000))
        self.silent(call(60_000), session_id="session-2")

    def test_subagents_and_sdk_sessions_are_ignored(self):
        self.silent(call(200_000), agent_id="agent-1")
        self.silent(call(200_000), env=dict(self.env, CLAUDE_CODE_ENTRYPOINT="sdk-cli"))
        self.assertFalse(self.state.exists())

    def test_bad_input_fails_open_with_one_diagnostic(self):
        self.silent(call(1))
        for updates in ({"raw": b"[broken"}, {"raw": b"\xff"}, {"session_id": "../x"},
                        {"tool_calls": None}, {"prompt_id": "two", "transcript_path": "/missing"}):
            with self.subTest(updates=updates):
                output, error = self.run_hook(call(1), **updates)
                self.assertEqual(output, {})
                self.assertEqual(len(error.splitlines()), 1)

    def test_broken_state_starts_over(self):
        self.state.parent.mkdir(parents=True)
        self.state.write_text("{broken")
        self.reminded(call(100_001))


if __name__ == "__main__":
    unittest.main()
