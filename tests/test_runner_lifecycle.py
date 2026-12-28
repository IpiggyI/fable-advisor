#!/usr/bin/env python3
"""Offline regressions for inherited pipes after a lane process exits."""
import contextlib
import io
import json
import os
import signal
import subprocess
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from test_runner_contract import (
    base_spec, copy_runner, fake_git, process_is_running, run_runner,
    write_executable,
)


def skewed_clock(tmp, rate):
    """Run the system clock at another rate; durations the runner measures must not follow it."""
    preload = Path(tmp) / "skewed-clock.cjs"
    preload.write_text(
        "const now = Date.now, start = now();\n"
        f"Date.now = () => start + Math.round((now() - start) * {rate});\n", encoding="utf-8")
    return {"NODE_OPTIONS": "--require=" + str(preload)}


def case_inherited_pipes(mode="inherited"):
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        fake_git(bin_dir)
        write_executable(bin_dir, "codex", '''#!/usr/bin/env python3
import json, os, signal, subprocess, sys, time
from pathlib import Path
args = sys.argv[1:]
if args == ["--version"]:
    raise SystemExit(0)
sys.stdin.read()
mode = os.environ["PIPE_MODE"]
late = {"type": "item.completed", "item": {"type": "agent_message", "text": "tail report"}}
child_code = ("import time; time.sleep(0.2); print(%r, flush=True)" % json.dumps(late)
              if mode == "drain" else "import time; time.sleep(60)")
descendant = subprocess.Popen(
    [sys.executable, "-c", child_code],
    stdin=subprocess.DEVNULL, start_new_session=True,
    **({"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
       if os.environ["PIPE_MODE"] == "redirected" else {}),
)
Path(os.environ["PIDS"]).write_text(json.dumps([os.getpid(), descendant.pid]))
if mode == "kill_failed":
    time.sleep(60)
    raise SystemExit(0)
print(json.dumps({"type": "thread.started", "thread_id": "pipe-session"}))
print(json.dumps({"type": "turn.completed"}))
sys.stdout.flush()
if mode == "interrupt":
    os.kill(os.getppid(), signal.SIGTERM)
if mode in ("timeout", "idle", "interrupt"):
    time.sleep(60)
raise SystemExit(7 if mode == "nonzero" else 0)
''')
        runner = copy_runner(tmp, "run-codex.mjs")
        env_extra = {"PIDS": str(Path(tmp) / "pids.json"), "PIPE_MODE": mode}
        if mode in ("drain", "timeout"):
            env_extra.update(skewed_clock(tmp, 0.01))
        if mode == "kill_failed":
            preload = Path(tmp) / "kill-failed.cjs"
            preload.write_text("process.kill = () => true;\n", encoding="utf-8")
            env_extra["NODE_OPTIONS"] = "--require=" + str(preload)
            runner.write_text(runner.read_text().replace(
                "const SESSION_TIMEOUT_MS = 30_000;", "const SESSION_TIMEOUT_MS = 100;",
            ))
        cwd = Path(tmp) / "work"
        cwd.mkdir()
        pids_path = Path(tmp) / "pids.json"
        try:
            started = time.monotonic()
            result, receipt = run_runner(
                runner, cwd,
                base_spec(
                    model="gpt-6.2-astra" if mode == "kill_failed" else "gpt-6.2-sol",
                    **({"timeout_sec": 0.3} if mode == "timeout" else {}),
                    **({"idle_timeout_sec": 0.3} if mode == "idle" else {}),
                    **({"timeout_sec": 0.5, "idle_timeout_sec": 0.3}
                       if mode in ("inherited", "nonzero") else {}),
                    **({"mode": "report", "verification": []} if mode == "drain" else
                       {"verification": ["echo verified"]}),
                ),
                bin_dir, env_extra,
                pending=True, timeout=12 if mode == "kill_failed" else 6,
            )
            elapsed = time.monotonic() - started
            expected = {
                "timeout": "timeout", "idle": "idle_timeout", "interrupt": "interrupted",
                "nonzero": "codex_failed", "kill_failed": "preparation_stalled",
            }.get(mode, "complete")
            assert (result.returncode == 0) == (expected == "complete"), (result.stderr, receipt)
            assert receipt["error_class"] == expected, receipt
            assert receipt["model_used"] == (
                "gpt-6.2-astra" if mode == "kill_failed" else "gpt-6.2-sol"
            ), receipt
            if mode == "nonzero":
                assert receipt["exit_status"] == 7, receipt
                assert receipt["reason"] == "The Codex CLI exited with code 7.", receipt
                assert ("dispatch the same contract again with `--resume pipe-session` if that session has been idle "
                        "for under an hour" in receipt["next_action"]), receipt
            elif expected == "complete":
                assert receipt["exit_status"] == 0, receipt
            if mode == "timeout":
                assert receipt["reason"] == "The Codex CLI reached the 0.3-second time cap.", receipt
            if mode in ("timeout", "idle", "interrupt", "kill_failed"):
                assert receipt["verification"] == [], receipt
                assert receipt["fallback_reason"] is None, receipt
            if mode == "drain":
                assert receipt["report"] == "tail report", receipt
                assert receipt["end_to_close_ms"] >= 150, receipt
            elif mode != "redirected":
                assert receipt["end_to_close_ms"] is None, receipt
                assert "cleanup deadline reached" in result.stderr, result.stderr
            # kill_failed waits out the SIGINT grace (5 s) and then the cleanup bound (2 s).
            assert elapsed < (9 if mode == "kill_failed" else 5), elapsed
            if mode == "kill_failed":
                assert elapsed >= 7, elapsed
                assert "exit observed: false" in result.stderr, result.stderr
            parent, descendant = json.loads(pids_path.read_text())
            assert process_is_running(parent) == (mode == "kill_failed"), parent
            assert process_is_running(descendant) == (mode != "drain"), descendant
            assert (cwd / ".fable-advisor/pending/job.json").exists() == (expected != "complete")
            receipts = list((cwd / ".fable-advisor/receipts").glob("*.json"))
            assert len(receipts) == 1 and json.loads(receipts[0].read_text()) == receipt
            assert list((cwd / ".fable-advisor/running").glob("*")) == []
            print("PASS pipes: %s %s completed in %.2fs" % (
                "codex", mode, elapsed,
            ))
        except subprocess.TimeoutExpired:
            parent, descendant = json.loads(pids_path.read_text())
            print("OBSERVED %s %s: parent_alive=%s descendant_alive=%s" % (
                "codex", mode, process_is_running(parent), process_is_running(descendant),
            ))
            raise
        finally:
            if pids_path.exists():
                for pid in json.loads(pids_path.read_text()):
                    if process_is_running(pid):
                        os.kill(pid, signal.SIGKILL)


def case_auxiliary_pipes(stage):
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        fixture = '''#!/usr/bin/env python3
import json, os, subprocess, sys
from pathlib import Path
name = Path(sys.argv[0]).name
preflight = sys.argv[1:] == ["--version"]
if (os.environ["STAGE"] == "preflight" and preflight) or name == os.environ["STAGE"]:
    child = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdin=subprocess.DEVNULL, start_new_session=True,
    )
    with open(os.environ["PIDS"], "a") as handle:
        handle.write(str(child.pid) + "\\n")
if preflight:
    raise SystemExit(0)
elif name == "verify":
    print("verification output")
    raise SystemExit(17)
elif name == "codex":
    sys.stdin.read()
    print(json.dumps({"type": "thread.started", "thread_id": "aux-session"}))
    print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "Report."}}))
    print(json.dumps({"type": "turn.completed"}))
'''
        for name in ("codex", "git", "verify"):
            write_executable(bin_dir, name, fixture)
        runner = copy_runner(tmp, "run-codex.mjs")
        cwd = Path(tmp) / "work"
        cwd.mkdir()
        pids_path = Path(tmp) / "pids"
        try:
            result, receipt = run_runner(
                runner, cwd,
                base_spec(mode="report", verification=[]) if stage == "git" else
                base_spec(verification=["verify"] if stage == "verify" else ["true"]),
                bin_dir, {"PIDS": str(pids_path), "STAGE": stage},
                pending=True, timeout=8,
            )
            expected = "verification_failed" if stage == "verify" else "complete"
            assert receipt["error_class"] == expected, (receipt, result.stderr)
            assert (result.returncode == 0) == (expected == "complete")
            assert "cleanup deadline reached" in result.stderr, result.stderr
            if stage == "verify":
                assert receipt["verification"][0]["exit_code"] == 17, receipt
                assert "verification output" in receipt["verification"][0]["output_tail"]
            assert pids_path.exists()
            assert all(process_is_running(int(pid)) for pid in pids_path.read_text().split())
            print("PASS auxiliary pipes: %s %s" % ("codex", stage))
        finally:
            if pids_path.exists():
                for pid in map(int, pids_path.read_text().split()):
                    if process_is_running(pid):
                        os.kill(pid, signal.SIGKILL)


def case_sigint_grace(path, behaviour):
    with tempfile.TemporaryDirectory() as tmp:
        bin_dir = Path(tmp) / "bin"
        bin_dir.mkdir()
        fake_git(bin_dir)
        write_executable(bin_dir, "codex", """#!/usr/bin/env python3
import json, os, signal, sys, time
from pathlib import Path
args = sys.argv[1:]
if args == ["--version"]:
    raise SystemExit(0)
log = Path(os.environ["SIGNAL_LOG"])
Path(os.environ["PIDS"]).write_text(json.dumps([os.getpid()]))
def on_sigint(*_):
    log.write_text("sigint\\n")
    if os.environ["BEHAVIOUR"] == "trap":
        time.sleep(2.5)
        log.write_text("sigint\\nexited\\n")
        os._exit(130)
signal.signal(signal.SIGINT, on_sigint)
sys.stdin.read()
print(json.dumps({"type": "thread.started", "thread_id": "grace-session"}), flush=True)
if os.environ["STOP_PATH"] == "interrupt":
    os.kill(os.getppid(), signal.SIGTERM)
time.sleep(60)
""")
        runner = copy_runner(tmp, "run-codex.mjs")
        cwd = Path(tmp) / "work"
        cwd.mkdir()
        pids_path = Path(tmp) / "pids.json"
        signal_log = Path(tmp) / "signal.log"
        try:
            started = time.monotonic()
            result, receipt = run_runner(
                runner, cwd,
                base_spec(
                    **({"timeout_sec": 0.3} if path == "timeout" else {}),
                    **({"idle_timeout_sec": 0.3} if path == "idle" else {}),
                ),
                bin_dir,
                {"PIDS": str(pids_path), "SIGNAL_LOG": str(signal_log),
                 "BEHAVIOUR": behaviour, "STOP_PATH": path,
                 **(skewed_clock(tmp, 10) if behaviour == "ignore" else {})},
                pending=True, timeout=15,
            )
            elapsed = time.monotonic() - started
            expected = {"timeout": "timeout", "idle": "idle_timeout",
                        "interrupt": "interrupted"}[path]
            assert receipt["error_class"] == expected, (receipt, result.stderr)
            assert receipt["verification"] == [], receipt
            (pid,) = json.loads(pids_path.read_text())
            assert not process_is_running(pid), pid
            if behaviour == "trap":
                # The CLI finished its own SIGINT handler: no SIGKILL cut it short.
                assert signal_log.exists(), "CLI never saw SIGINT"
                assert signal_log.read_text() == "sigint\nexited\n", signal_log.read_text()
                assert receipt["exit_status"] == 130, receipt
                assert "cleanup deadline reached" not in result.stderr, result.stderr
                assert elapsed < 5, elapsed
            else:
                assert signal_log.exists(), "CLI never saw SIGINT"
                assert signal_log.read_text() == "sigint\n", signal_log.read_text()
                assert receipt["exit_status"] is None, receipt
                assert elapsed >= 5, elapsed
            print("PASS sigint grace: %s %s %s exit_status=%s completed in %.2fs" % (
                "codex", path, behaviour, receipt["exit_status"], elapsed,
            ))
        finally:
            if pids_path.exists():
                for pid in json.loads(pids_path.read_text()):
                    if process_is_running(pid):
                        os.kill(pid, signal.SIGKILL)


CASES = (
    *(("pipes", case_inherited_pipes, (mode,)) for mode in (
        "redirected", "inherited", "nonzero", "drain", "timeout", "idle", "interrupt", "kill_failed")),
    *(("sigint grace", case_sigint_grace, args) for args in (
        ("timeout", "trap"), ("idle", "trap"), ("interrupt", "trap"), ("timeout", "ignore"))),
    *(("auxiliary pipes", case_auxiliary_pipes, (stage,)) for stage in ("preflight", "git", "verify")),
)


def run_case(index):
    label, case, args = CASES[index]
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        try:
            case(*args)
            return False, output.getvalue()
        except Exception as error:
            print("FAIL %s: codex %s: %s: %s" % (label, " ".join(args), type(error).__name__, error))
            return True, output.getvalue()


def main():
    failed = 0
    # Most of each case is a fixed wait. More workers can starve the 0.3-second time caps on a small machine.
    with ProcessPoolExecutor(max_workers=4) as pool:
        for case_failed, output in pool.map(run_case, range(len(CASES))):
            failed += case_failed
            print(output, end="")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
