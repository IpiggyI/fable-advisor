#!/usr/bin/env python3
"""Offline batch scheduler tests with a stub Codex runner."""
import hashlib
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from test_runner_contract import base_spec, copy_runner, fake_git, fake_report_cli

ROOT = Path(__file__).resolve().parents[1]
SCHEDULER = ROOT / "plugin/scripts/run-batch.mjs"
GATE = ROOT / "plugin/hooks/receipt-gate.py"
STUB = r'''
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";

const [, , , specPath, , cwd] = process.argv;
const raw = fs.readFileSync(specPath);
const spec = JSON.parse(raw);
const id = path.basename(specPath, ".json");
const runner = path.basename(process.argv[1], ".mjs");
assert.equal(process.argv[2], "--spec");
assert.equal(process.argv[4], "--cwd");
assert.equal(id, spec.objective);
const hash = createHash("sha256").update(raw).digest("hex");
const marker = path.join(cwd, ".fable-advisor", "running", hash + ".json");
const record = (event) => fs.appendFileSync(process.env.EVENTS,
  JSON.stringify({ event, id, runner, cwd }) + "\n");
fs.mkdirSync(path.dirname(marker), { recursive: true });
if (spec.handoff) {
  record("before-takeover");
  while (!fs.existsSync(path.join(process.env.CONTROLS, id + "-takeover"))) {
    await new Promise((resolve) => setTimeout(resolve, 10));
  }
}
const owner = JSON.stringify({ runner: "codex", pid: process.pid });
try {
  fs.writeFileSync(marker, owner, { flag: "wx" });
} catch (error) {
  if (error.code !== "EEXIST") throw error;
  const batch = JSON.parse(fs.readFileSync(marker));
  assert.equal(batch.runner, "batch");
  assert.equal(String(batch.pid), process.env.FABLE_BATCH_PID);
  fs.writeFileSync(marker, owner, { flag: "r+" });
  fs.truncateSync(marker, owner.length);
}
function finish(status) {
  if (status === "ungraceful_exit") process.exit(1);
  if (status === "no_receipt") {
    fs.unlinkSync(marker);
    record("finish");
    process.exit(1);
  }
  const directory = path.join(cwd, ".fable-advisor", "receipts");
  fs.mkdirSync(directory, { recursive: true });
  const output_log = `.fable-advisor/receipts/${hash}.verification-1.log`;
  fs.writeFileSync(path.join(cwd, output_log), "all output for " + id + "\n");
  fs.writeFileSync(path.join(directory, hash + ".json"), JSON.stringify({
    error_class: status, spec_hash: hash, verification: [{ output_log }],
  }));
  if (status === "complete") fs.unlinkSync(specPath);
  if (cwd.includes(path.join(".fable-advisor", "worktrees"))) {
    const mainMarker = path.join(cwd, "..", "..", "..", ".fable-advisor", "running", hash + ".json");
    fs.appendFileSync(process.env.EVENTS, JSON.stringify({
      event: "main-marker", id, runner, cwd, exists: fs.existsSync(mainMarker),
    }) + "\n");
  }
  fs.unlinkSync(marker);
  record("finish");
  process.exit(status === "complete" ? 0 : 1);
}
process.on("SIGINT", () => {
  record("signal");
  setTimeout(() => finish("interrupted"), 100);
});
record("start");
if (spec.hold) {
  const timer = setInterval(() => {
    if (!fs.existsSync(path.join(process.env.CONTROLS, id))) return;
    clearInterval(timer);
    finish(spec.result);
  }, 20);
} else {
  setTimeout(() => finish(spec.result), 30);
}
'''


class Batch:
    def __init__(self, temporary, fast_heartbeat):
        self.root = Path(temporary)
        self.cwd = self.root / "workspace with spaces"
        self.pending = self.cwd / ".fable-advisor/pending"
        self.pending.mkdir(parents=True)
        self.events_path = self.root / "events.jsonl"
        self.controls = self.root / "controls"
        self.controls.mkdir()
        self.manifest = self.root / "jobs.json"
        self.scheduler = self.root / SCHEDULER.name
        source = SCHEDULER.read_text(encoding="utf-8")
        if fast_heartbeat:
            original = "const HEARTBEAT_MS = 60_000;"
            assert original in source
            source = source.replace(original, "const HEARTBEAT_MS = 100;")
        self.scheduler.write_text(source, encoding="utf-8")
        (self.root / "run-codex.mjs").write_text(STUB, encoding="utf-8")
        self.contracts = []
        self.wide_checks = []
        self.process = None

    def contract(self, id_, *, runner="codex", needs=(), isolate=False, files=None,
                 result="complete", hold=False, mode="implement", handoff=False):
        spec_path = self.pending / f"{id_}.json"
        spec_path.write_text(json.dumps(dict(objective=id_, result=result, hold=hold, mode=mode, handoff=handoff,
                                            files=[f"{id_}.txt"] if files is None else files)))
        self.contracts.append(dict(spec=spec_path.relative_to(self.cwd).as_posix(),
                                   runner=runner, needs=list(needs), isolate=isolate))
        return spec_path

    def start(self, max_parallel=None, extra_env=None):
        manifest = dict(contracts=self.contracts, wide_checks=self.wide_checks)
        if max_parallel is not None:
            manifest["max_parallel"] = max_parallel
        self.manifest.write_text(json.dumps(manifest))
        self.process = subprocess.Popen(
            ["node", str(self.scheduler), "--batch", self.manifest.name, "--cwd", str(self.cwd)],
            cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={**os.environ, "HOME": str(self.root), "USERPROFILE": str(self.root),
                 "EVENTS": str(self.events_path), "CONTROLS": str(self.controls), **(extra_env or {})},
        )

    def finish(self, status):
        _, stderr = self.process.communicate(timeout=10)
        assert self.process.returncode == (0 if status == "complete" else 1), stderr.decode()
        receipt = json.loads((self.cwd / ".fable-advisor/batches/jobs.receipt.json").read_bytes())
        assert receipt["status"] == status, (receipt, stderr.decode())
        return receipt

    def events(self):
        if not self.events_path.exists():
            return []
        data = self.events_path.read_bytes().split(b"\n")
        return [json.loads(line) for line in data[:-1]]

    def wait_event(self, id_, event="start"):
        return wait_for(lambda: any(item["event"] == event and item["id"] == id_
                                    for item in self.events()), (id_, event))

    def allow_finish(self, id_):
        (self.controls / id_).touch()

    def marker(self, spec):
        return self.cwd / ".fable-advisor/running" / (hashlib.sha256(spec.read_bytes()).hexdigest() + ".json")


def wait_for(condition, detail):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.02)
    raise AssertionError(detail)


@contextmanager
def batch(fast_heartbeat=False):
    with tempfile.TemporaryDirectory() as temporary:
        fixture = Batch(temporary, fast_heartbeat)
        try:
            yield fixture
        finally:
            if fixture.process is not None and fixture.process.poll() is None:
                for contract in fixture.contracts:
                    fixture.allow_finish(Path(contract["spec"]).stem)
                fixture.process.terminate()
                try:
                    fixture.process.communicate(timeout=10)
                except subprocess.TimeoutExpired:
                    fixture.process.kill()
                    fixture.process.communicate()


def case_schedule():
    with batch() as fixture:
        fixture.contract("dependent", needs=["first", "second"])
        for id_ in ("first", "second", "third"):
            fixture.contract(id_, hold=True)
        fixture.start()
        fixture.wait_event("first")
        fixture.wait_event("second")
        fixture.allow_finish("first")
        fixture.wait_event("third")
        fixture.allow_finish("second")
        fixture.wait_event("dependent")
        fixture.allow_finish("third")
        receipt = fixture.finish("complete")
        running = set()
        finished = set()
        peak = 0
        for item in fixture.events():
            id_ = item["id"]
            if item["event"] == "start":
                if id_ == "dependent":
                    assert {"first", "second"} <= finished, item
                    assert item["runner"] == "run-codex", item
                running.add(id_)
                peak = max(peak, len(running))
            else:
                running.remove(id_)
                finished.add(id_)
        assert peak == 2 and len(finished) == 4 and not running, fixture.events()
        assert all((fixture.cwd / row["receipt_path"]).exists() for row in receipt["contracts"])
        assert not list((fixture.cwd / ".fable-advisor/running").iterdir())


def case_invalid(kind):
    with batch() as fixture:
        fixture.contract("a", files=["src"], needs=["b"] if kind == "cycle" else [],
                         isolate=kind == "covers_isolated")
        spec = fixture.contract("b", files=["other/../src/b.js"] if kind == "overlap" else ["b"],
                                needs=["unknown" if kind == "unknown" else "a"],
                                runner="invalid" if kind == "runner" else "codex")
        if kind == "missing":
            spec.unlink()
        if kind == "covers":
            fixture.wide_checks.append(dict(name="lint", command="exit 0", covers=["unknown"]))
        if kind == "covers_isolated":
            fixture.wide_checks.append(dict(name="lint", command="exit 0", covers=["a", "b"]))
        fixture.start(max_parallel=0 if kind == "limit" else None)
        result = fixture.finish("batch_invalid")
        assert result["reason"] and fixture.events() == [], result
        if kind == "cycle":
            assert "dependency cycle: a, b" in result["reason"], result
            assert "remove a needs entry on each cycle" in result["reason"], result
        if kind == "covers_isolated":
            assert "covers isolated contract a" in result["reason"], result
        assert [row["id"] for row in result["contracts"]] == ["a", "b"], result
        assert not (fixture.cwd / ".fable-advisor/running").exists()


def case_removed_runner_is_invalid():
    with batch() as fixture:
        invalid_runner = "grok"
        (fixture.root / f"run-{invalid_runner}.mjs").write_text(STUB, encoding="utf-8")
        fixture.contract("valid")
        fixture.contract("removed", runner=invalid_runner)
        fixture.start()
        receipt = fixture.finish("batch_invalid")
        assert receipt["reason"] == f"removed: invalid runner: {invalid_runner}; runner must be codex", receipt
        assert not fixture.events()
        assert not (fixture.cwd / ".fable-advisor/running").exists()


def case_failure():
    with batch(fast_heartbeat=True) as fixture:
        fixture.contract("bad", result="verification_failed")
        blocked = fixture.contract("blocked", needs=["bad"])
        fixture.contract("transitive", needs=["blocked"])
        fixture.contract("independent", hold=True)
        fixture.wide_checks = [dict(name="skipped", command="exit 1", covers=["bad"]),
                               dict(name="eligible", command="echo eligible", covers=["independent"])]
        marker = fixture.marker(blocked)
        fixture.start(max_parallel=1)
        fixture.wait_event("independent")
        assert not marker.exists(), "blocked marker is still allowing the receipt gate"
        fixture.allow_finish("independent")
        receipt = fixture.finish("partial")
        assert {entry["id"]: entry["error_class"] for entry in receipt["contracts"]} == {
            "bad": "verification_failed", "blocked": "blocked",
            "transitive": "blocked", "independent": "complete",
        }, receipt
        assert {event["id"] for event in fixture.events()} == {"bad", "independent"}
        skipped, passed = receipt["wide_checks"]
        assert skipped["status"] == "skipped" and "bad" in skipped["reason"] and not skipped["log_path"]
        assert passed["status"] == "passed", passed


def case_marker(isolate):
    with batch(fast_heartbeat=True) as fixture:
        if isolate:
            subprocess.run(["git", "init", "-q", str(fixture.cwd)], check=True)
            tracked = fixture.cwd / "tracked.txt"
            tracked.write_text("from HEAD")
            subprocess.run(["git", "add", "tracked.txt"], cwd=fixture.cwd, check=True)
            subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                            "-c", "commit.gpgSign=false", "commit", "--quiet", "-m", "fixture"],
                           cwd=fixture.cwd, check=True)
            tracked.write_text("uncommitted")
            spec = fixture.contract("job", isolate=True, hold=True)
        else:
            fixture.contract("first", hold=True)
            spec = fixture.contract("job", needs=["first"])
        marker = fixture.marker(spec)
        raw = spec.read_bytes()
        fixture.start(max_parallel=1)
        fixture.wait_event("job" if isolate else "first")
        owner = json.loads(marker.read_bytes())
        assert owner["runner"] == "batch" and owner["pid"] == fixture.process.pid, owner
        old = time.time() - 190
        os.utime(marker, (old, old))
        wait_for(lambda: marker.stat().st_mtime > old + 180, "batch marker was not refreshed")
        gate = subprocess.run(["python3", str(GATE)], input=json.dumps({"cwd": str(fixture.cwd)}),
                              capture_output=True, text=True,
                              env={**os.environ, "HOME": str(fixture.root), "USERPROFILE": str(fixture.root)})
        assert gate.returncode == 0, gate.stderr
        if isolate:
            worktree = fixture.cwd / ".fable-advisor/worktrees/job"
            assert (worktree / "tracked.txt").read_text() == "from HEAD"
            assert (worktree / ".fable-advisor/pending/job.json").read_bytes() == raw
            assert (worktree / ".fable-advisor/running" / marker.name).exists()
        fixture.allow_finish("job" if isolate else "first")
        job = fixture.finish("complete")["contracts"][-1]
        assert not marker.exists() and not spec.exists(), job
        receipt_file = fixture.cwd / job["receipt_path"]
        assert receipt_file.name == marker.name
        receipt = json.loads(receipt_file.read_bytes())
        if isolate:
            assert fixture.cwd / job["worktree_path"] == worktree and worktree.is_dir(), job
            assert receipt_file.read_bytes() == (worktree / job["receipt_path"]).read_bytes()
        assert (fixture.cwd / receipt["verification"][0]["output_log"]).read_text() == "all output for job\n"


def git_repo(cwd):
    subprocess.run(["git", "init", "-q", str(cwd)], check=True)
    (cwd / "tracked.txt").write_text("from HEAD")
    subprocess.run(["git", "add", "tracked.txt"], cwd=cwd, check=True)
    subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                    "-c", "commit.gpgSign=false", "commit", "--quiet", "-m", "fixture"],
                   cwd=cwd, check=True)


def case_marker_after_exit():
    with batch(fast_heartbeat=True) as fixture:
        failed = fixture.contract("failed", result="verification_failed")
        fixture.contract("holder", hold=True)
        marker = fixture.marker(failed)
        fixture.start(max_parallel=2)
        fixture.wait_event("failed", "finish")
        time.sleep(0.5)
        assert not marker.exists(), "marker refreshed after its runner exited"
        gate = subprocess.run(["python3", str(GATE)], input=json.dumps({"cwd": str(fixture.cwd)}),
                              capture_output=True, text=True,
                              env={**os.environ, "HOME": str(fixture.root), "USERPROFILE": str(fixture.root)})
        assert gate.returncode == 2, (gate.returncode, gate.stdout, gate.stderr)
        fixture.allow_finish("holder")
        receipt = fixture.finish("partial")
        assert failed.exists() and not marker.exists(), receipt


def case_marker_handoff():
    with batch(fast_heartbeat=True) as fixture:
        fixture.contract("prerequisite", hold=True)
        spec = fixture.contract("handoff", needs=["prerequisite"], handoff=True, hold=True)
        marker = fixture.marker(spec)
        fixture.start(max_parallel=1)
        wait_for(marker.exists, "scheduler claimed the queued marker")

        def sample():
            try:
                snapshot = marker.stat()
            except FileNotFoundError as error:
                raise AssertionError("running marker disappeared during handoff") from error
            assert time.time() - snapshot.st_mtime < 180, snapshot
            return snapshot

        def sampled_event(id_, event):
            sample()
            return any(row["id"] == id_ and row["event"] == event for row in fixture.events())

        queued = sample()
        wait_for(lambda: sampled_event("prerequisite", "start"), "prerequisite started")
        fixture.allow_finish("prerequisite")
        wait_for(lambda: sampled_event("handoff", "before-takeover"), "runner paused before takeover")
        paused = sample()
        owner = json.loads(marker.read_bytes())
        assert owner["runner"] == "batch" and owner["pid"] == fixture.process.pid, owner
        for _ in range(15):
            assert sample().st_mtime_ns == paused.st_mtime_ns
            time.sleep(0.02)
        fixture.allow_finish("handoff-takeover")
        wait_for(lambda: sampled_event("handoff", "start"), "runner took over")
        assert sample().st_ino == queued.st_ino
        assert json.loads(marker.read_bytes())["runner"] == "codex"
        fixture.allow_finish("handoff")
        fixture.finish("complete")
        assert not list(marker.parent.iterdir())
    print("ASSERT shared marker stays fresh through handoff, stops scheduler heartbeats and is removed")


def case_real_marker_handoff():
    with batch() as fixture:
        runner = copy_runner(fixture.root, "run-codex.mjs")
        shutil.copy2(SCHEDULER.with_name("telemetry.mjs"), runner.parent)
        fixture.scheduler = Path(shutil.copy2(fixture.scheduler, runner.parent))
        bin_dir = fixture.root / "bin"
        bin_dir.mkdir()
        fake_report_cli(bin_dir)
        fake_git(bin_dir)
        calls = fixture.root / "calls"
        env = {"PATH": str(bin_dir) + os.pathsep + os.environ["PATH"], "CALL_LOG": str(calls),
               "PROMPT_LOG": str(fixture.root / "prompt")}
        good = fixture.contract("valid")
        bad = fixture.contract("invalid")
        good.write_text(json.dumps(base_spec()))
        bad.write_text(json.dumps(base_spec(title="Title 1")))
        marker = fixture.marker(good)

        marker.parent.mkdir()
        marker.write_text(json.dumps({"runner": "batch", "pid": os.getpid()}))
        for pid in (None, str(os.getpid() + 1)):
            standalone_env = {**os.environ, **env, "HOME": str(fixture.root),
                              "USERPROFILE": str(fixture.root)}
            standalone_env.pop("FABLE_BATCH_PID", None)
            if pid is not None:
                standalone_env["FABLE_BATCH_PID"] = pid
            result = subprocess.run(["node", str(runner), "--spec", str(good), "--cwd", str(fixture.cwd)],
                                    env=standalone_env, capture_output=True, timeout=10)
            assert result.returncode == 1 and not result.stdout, result
            assert b"another runner is running this spec" in result.stderr, result
            assert not calls.exists()
            assert not (fixture.cwd / ".fable-advisor/receipts").exists()
        marker.unlink()

        fixture.start(max_parallel=1, extra_env=env)
        receipt = fixture.finish("partial")
        assert [row["error_class"] for row in receipt["contracts"]] == ["complete", "spec_invalid"], receipt
        assert calls.exists()
        assert not list(marker.parent.iterdir())
    print("ASSERT real runner takes over only for its scheduler, and invalid specs leave no marker")


def case_ungraceful_marker_cleanup():
    with batch() as fixture:
        spec = fixture.contract("ungraceful", result="ungraceful_exit")
        marker = fixture.marker(spec)
        fixture.start()
        receipt = fixture.finish("partial")
        assert receipt["contracts"][0]["error_class"] == "no_receipt", receipt
        assert not marker.exists(), marker
    print("ASSERT scheduler removes a shared runner's marker after ungraceful exit")


def case_isolated_marker_and_files():
    with batch() as fixture:
        git_repo(fixture.cwd)
        fixture.contract("shared", files=["src"])
        isolated = fixture.contract("isolated", files=["src/a.js"], isolate=True)
        marker = fixture.marker(isolated)
        fixture.start()
        receipt = fixture.finish("complete")
        assert [row["error_class"] for row in receipt["contracts"]] == ["complete", "complete"], receipt
        seen, = [event for event in fixture.events() if event["event"] == "main-marker"]
        assert seen["id"] == "isolated" and seen["exists"], seen
        assert not marker.exists() and not isolated.exists(), receipt


def case_foreign_marker():
    with batch() as fixture:
        spec = fixture.contract("owned")
        marker = fixture.marker(spec)
        marker.parent.mkdir(parents=True)
        marker.write_text('{"runner":"codex","pid":42}')
        before = marker.stat().st_mtime_ns
        fixture.start()
        receipt = fixture.finish("partial")
        assert receipt["contracts"][0]["error_class"] == "marker_conflict", receipt
        assert marker.stat().st_mtime_ns == before and fixture.events() == []


def case_stale_receipt():
    with batch() as fixture:
        spec = fixture.contract("old", result="no_receipt")
        fixture.contract("blocked", needs=["old"])
        marker = fixture.marker(spec)
        marker.parent.mkdir(parents=True)
        marker.write_text('{"runner":"codex","pid":42}')
        old = time.time() - 190
        os.utime(marker, (old, old))
        previous_receipt = fixture.cwd / ".fable-advisor/receipts" / marker.name
        previous_receipt.parent.mkdir(parents=True)
        previous_receipt.write_text('{"error_class":"complete"}')
        fixture.start()
        result = fixture.finish("partial")
        assert [(row["id"], row["error_class"]) for row in result["contracts"]] == [
            ("old", "no_receipt"), ("blocked", "blocked"),
        ], result
        assert [event["id"] for event in fixture.events()] == ["old", "old"]
        assert not marker.exists()


def case_wide(fails):
    with batch() as fixture:
        fixture.contract("a")
        fixture.contract("b", hold=True)
        command = ('node -e "require(\'node:fs\').appendFileSync(\'count\', \'1\'); '
                   'process.stdout.write(\'a\'.repeat(131072)); '
                   f'process.stderr.write(\'b\'.repeat(131072)); process.exitCode = {int(fails)}"')
        fixture.wide_checks = [dict(name="lint", command=command, covers=["a", "b"])]
        fixture.start()
        fixture.wait_event("a", "finish")
        log = fixture.cwd / ".fable-advisor/batches/jobs/lint.log"
        assert not log.exists()
        fixture.allow_finish("b")
        result, = fixture.finish("partial" if fails else "complete")["wide_checks"]
        assert result["status"] == ("failed" if fails else "passed") and result["exit_code"] == int(fails), result
        assert fixture.cwd / result["log_path"] == log
        contents = log.read_bytes()
        assert contents.count(b"a") == contents.count(b"b") == 131072
        assert (fixture.cwd / "count").read_text() == "1"


def case_interrupt(signum):
    with batch() as fixture:
        fixture.contract("active", hold=True)
        queued = fixture.contract("queued")
        fixture.wide_checks = [dict(name="skip", command="exit 0", covers=[])]
        marker = fixture.marker(queued)
        fixture.start(max_parallel=1)
        fixture.wait_event("active")
        fixture.process.send_signal(signum)
        receipt = fixture.finish("interrupted")
        assert [(event["id"], event["event"]) for event in fixture.events()] == [
            ("active", "start"), ("active", "signal"), ("active", "finish"),
        ]
        assert [row["error_class"] for row in receipt["contracts"]] == ["interrupted", "interrupted"]
        assert (fixture.cwd / receipt["contracts"][0]["receipt_path"]).exists()
        assert queued.exists() and not marker.exists()
        assert receipt["wide_checks"][0]["reason"] == "batch interrupted", receipt


if __name__ == "__main__":
    if shutil.which("node") is None:
        raise SystemExit("node is required")
    case_schedule()
    print("PASS dependency order, runner routing and default concurrency cap")
    for kind in ("cycle", "overlap", "unknown", "runner", "missing", "covers", "covers_isolated", "limit"):
        case_invalid(kind)
    case_removed_runner_is_invalid()
    print("PASS pre-launch validation")
    case_failure()
    print("PASS failure propagation and independent continuation")
    case_marker(isolate=False)
    case_marker(isolate=True)
    case_marker_after_exit()
    case_marker_handoff()
    case_real_marker_handoff()
    case_ungraceful_marker_cleanup()
    case_isolated_marker_and_files()
    case_foreign_marker()
    case_stale_receipt()
    print("PASS marker freshness and ownership, isolated copy-back and stale receipt rejection")
    case_wide(fails=False)
    case_wide(fails=True)
    print("PASS wide checks run once and retain full output")
    if os.name != "nt":
        for signum in (signal.SIGINT, signal.SIGTERM):
            case_interrupt(signum)
        print("PASS SIGINT and SIGTERM interruption")
