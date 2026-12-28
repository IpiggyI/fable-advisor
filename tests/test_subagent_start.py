#!/usr/bin/env python3
"""Offline tests for the SubagentStart hook and its shell entry."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


PLUGIN = Path(__file__).resolve().parents[1] / "plugin"
HOOK = PLUGIN / "hooks/subagent-start.py"
PREAMBLES = PLUGIN / "skills/orchestration"


def payload(agent_type):
    return {"hook_event_name": "SubagentStart", "agent_type": agent_type}


def run_hook(data, hook=HOOK):
    raw = json.dumps(data) if isinstance(data, dict) else data
    return subprocess.run([sys.executable, str(hook)], input=raw, capture_output=True,
                          encoding="utf-8", timeout=10)


def hook_entries(event):
    return json.loads((PLUGIN / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"][event]


def run_shell_hook(entry, payload, *, expect_no_python=False):
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(PLUGIN), HOME=tmp, USERPROFILE=tmp)
        if expect_no_python:
            called = Path(tmp) / "called"
            env.update(PATH=tmp + os.pathsep + env["PATH"], PYTHON_CALLED=str(called))
            for name in ("py", "python3", "python"):
                shim = Path(tmp) / name
                shim.write_text('#!/bin/sh\nprintf "called\\n" >> "$PYTHON_CALLED"\nexit 1\n')
                shim.chmod(0o700)
        result = subprocess.run(
            [shutil.which("sh"), "-c", entry["hooks"][0]["command"]],
            input=json.dumps(payload, ensure_ascii=False), capture_output=True,
            encoding="utf-8", env=env, timeout=10,
        )
        if expect_no_python:
            assert not called.exists(), result
        return result


def expected_context(filename):
    text = (PREAMBLES / filename).read_bytes().decode("utf-8")
    if filename == "lane-preamble.md":
        return text
    review = (PREAMBLES / "scenes/review.md").read_bytes().decode("utf-8")
    return text + "\n## Findings" + review.split("\n## Findings", 1)[1]


def assert_injected(result, filename):
    assert result.returncode == 0 and not result.stderr, result
    assert json.loads(result.stdout) == {
        "hookSpecificOutput": {
            "hookEventName": "SubagentStart",
            "additionalContext": expected_context(filename),
        },
    }, result


def case_role_pool():
    names = [
        re.search(r"^name: (\S+)$", file.read_text(encoding="utf-8"), re.MULTILINE)[1]
        for file in sorted((PLUGIN / "agents").glob("*.md"))
    ]
    assert names == ["advisor", "worker"], names
    for name in names:
        filename = "lane-preamble.md" if name == "worker" else "lane-preamble-report.md"
        result = run_hook(payload("fable-advisor:" + name))
        assert_injected(result, filename)
        assert ("`blocking`" in result.stdout) == (name == "advisor"), result


def case_unrelated():
    for name in ("general-purpose", "Explore", "saprobe:scout", "other:fable-advisor:worker", "fable-advisor:worker-mainstay"):
        result = run_hook(payload(name))
        assert result.returncode == 0 and not result.stderr and json.loads(result.stdout) == {}, result


def case_fail_open():
    with tempfile.TemporaryDirectory() as tmp:
        hooks = Path(tmp) / "hooks"
        hooks.mkdir()
        copied = Path(shutil.copy2(HOOK, hooks))
        for result in (run_hook(payload("fable-advisor:worker"), copied), run_hook("{invalid")):
            assert result.returncode == 0 and json.loads(result.stdout) == {}, result
            lines = result.stderr.splitlines()
            assert len(lines) == 1 and lines[0].startswith("fable-advisor SubagentStart skipped:"), result


def case_missing_findings():
    for review in (None, "Review.\n### Findings\nSee ## Findings\n", "Review.\r\n## Findings\r\nRules.\r\n"):
        with tempfile.TemporaryDirectory() as tmp:
            scenes = Path(tmp) / "skills/orchestration/scenes"
            scenes.mkdir(parents=True)
            (Path(tmp) / "hooks").mkdir()
            copied = Path(shutil.copy2(HOOK, Path(tmp) / "hooks"))
            (scenes.parent / "lane-preamble-report.md").write_bytes(b"Preamble.\n")
            if review is not None:
                (scenes / "review.md").write_bytes(review.encode())
            result = run_hook(payload("fable-advisor:advisor"), copied)
            assert result.returncode == 0, result
            if review and "\r\n" in review:
                context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
                assert context == "Preamble.\n\n## Findings\r\nRules.\r\n", result
            else:
                assert json.loads(result.stdout) == {}, result
                assert result.stderr.startswith("fable-advisor SubagentStart skipped:"), result


def case_wiring():
    entry, = hook_entries("SubagentStart")
    assert_injected(run_shell_hook(entry, payload("fable-advisor:worker")), "lane-preamble.md")
    result = run_shell_hook(entry, payload("Explore"), expect_no_python=True)
    assert result.returncode == 0 and not result.stderr and json.loads(result.stdout) == {}, result


CASES = [
    ("both plugin agents receive their exact preamble", case_role_pool),
    ("unrelated agent types are ignored", case_unrelated),
    ("invalid input and missing preambles fail open", case_fail_open),
    ("a missing Findings section fails open", case_missing_findings),
    ("SubagentStart hook command under sh", case_wiring),
]

if __name__ == "__main__":
    for name, case in CASES:
        case()
        print("PASS " + name)
    print(f"{len(CASES)}/{len(CASES)} passed")
