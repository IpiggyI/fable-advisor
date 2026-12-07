#!/usr/bin/env node

import { fork, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import {
  closeSync, fstatSync, ftruncateSync, futimesSync, mkdirSync, openSync, readFileSync, statSync,
  unlinkSync, writeFileSync,
} from "node:fs";
import { copyFile, mkdir, open, readdir, rename, writeFile } from "node:fs/promises";
import { parseArgs } from "node:util";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HEARTBEAT_MS = 60_000;
const MARKER_STALE_MS = 180_000;
const WINDOWS = process.platform === "win32";
const PENDING = ".fable-advisor/pending";
const RECEIPTS = ".fable-advisor/receipts";
const BATCHES = ".fable-advisor/batches";
const startedAt = new Date().toISOString();

function requireValid(condition, message) {
  if (!condition) throw new Error(message);
}

function strings(value) {
  return Array.isArray(value) && value.every((item) => typeof item === "string");
}

function filename(value) {
  return typeof value === "string" && value !== "." && value !== ".."
    && /^[^/\\:\x00-\x1f<>"|?*]+$/u.test(value) && !/[ .]$/u.test(value);
}

function filesystemKey(value) {
  return WINDOWS ? value.toLowerCase() : value;
}

function readJson(file, label) {
  let raw;
  try {
    raw = readFileSync(file);
  } catch (error) {
    throw new Error(`Make the ${label} readable at ${file} (${error.message})`);
  }
  try {
    return { raw, value: JSON.parse(raw.toString("utf8")) };
  } catch (error) {
    throw new Error(`Correct the JSON syntax in the ${label} at ${file} (${error.message})`);
  }
}

function loadContract(entry, cwd) {
  const specPath = typeof entry?.spec === "string" && path.resolve(cwd, entry.spec);
  const id = specPath && path.basename(specPath, ".json");
  requireValid(id && filename(id) && specPath.endsWith(".json")
    && path.dirname(specPath) === path.join(cwd, PENDING), `invalid pending spec path: ${entry?.spec}; set spec to ${PENDING}/<name>.json under --cwd`);
  requireValid(entry.runner === "codex", `${id}: invalid runner: ${entry.runner}; runner must be codex`);
  requireValid(strings(entry.needs), `${id}: set needs to an array of contract ids, or [] for no dependencies`);
  requireValid(typeof entry.isolate === "boolean", `${id}: set isolate to true or false`);
  const { raw, value: spec } = readJson(specPath, "pending spec");
  requireValid(strings(spec?.files), `${id}: set files in the spec to an array of paths, or [] for no files`);
  const hash = createHash("sha256").update(raw).digest("hex");
  return {
    id, specPath, raw, hash, runner: entry.runner, needs: entry.needs, isolate: entry.isolate,
    reportOnly: spec.mode === "report",
    files: spec.files.map((file) => filesystemKey(path.resolve(cwd, file))),
    markerPath: path.join(cwd, ".fable-advisor", "running", `${hash}.json`),
    error_class: null, receipt_path: null, worktree_path: null, refreshMarker: false,
  };
}

function validateGraph(contracts, byId) {
  const pending = new Set(contracts);
  for (const contract of contracts) {
    for (const id of contract.needs) {
      requireValid(byId.has(id), `${contract.id}: unknown dependency: ${id}; remove it from needs or add the contract with that id`);
    }
  }
  while (pending.size) {
    const size = pending.size;
    for (const contract of pending) {
      if (contract.needs.every((id) => !pending.has(byId.get(id)))) pending.delete(contract);
    }
    requireValid(pending.size < size, `dependency cycle: ${[...pending].map(({ id }) => id).join(", ")}; remove a needs entry on each cycle so the remaining dependencies are acyclic`);
  }
}

function pathsIntersect(a, b) {
  return a === b || a.startsWith(b.endsWith(path.sep) ? b : b + path.sep)
    || b.startsWith(a.endsWith(path.sep) ? a : a + path.sep);
}

function validateFiles(contracts) {
  const shared = contracts.filter(({ isolate }) => !isolate);
  for (const [index, contract] of shared.entries()) {
    for (const other of shared.slice(index + 1)) {
      requireValid(!contract.files.some((a) => other.files.some((b) => pathsIntersect(a, b))),
        `intersecting Files: ${contract.id}, ${other.id}; give the specs disjoint files or set isolate to true for one contract`);
    }
  }
}

function validateManifest(manifest, cwd) {
  const maxParallel = manifest?.max_parallel === undefined ? 2 : manifest.max_parallel;
  requireValid(Number.isSafeInteger(maxParallel) && maxParallel > 0, `Set max_parallel to an integer from 1 to ${Number.MAX_SAFE_INTEGER}, or omit it to use 2`);
  requireValid(Array.isArray(manifest?.contracts), "Set contracts to an array of entries with spec, runner, needs, and isolate");
  requireValid(Array.isArray(manifest.wide_checks), "Set wide_checks to an array of entries with name, command, and covers, or []");
  const contracts = manifest.contracts.map((entry) => loadContract(entry, cwd));
  const byId = new Map(contracts.map((contract) => [contract.id, contract]));
  requireValid(new Set(contracts.map(({ id }) => filesystemKey(id))).size === contracts.length, "duplicate contract id; use distinct spec file names and update needs and covers to match");
  requireValid(new Set(contracts.map(({ hash }) => hash)).size === contracts.length, "duplicate spec hash; remove the duplicate entry or give each contract distinct spec content");
  validateGraph(contracts, byId);
  validateFiles(contracts);
  const names = new Set();
  for (const check of manifest.wide_checks) {
    requireValid(filename(check?.name), `invalid wide check name: ${check?.name}; set name to a valid file name such as checks`);
    const key = filesystemKey(check.name);
    requireValid(!names.has(key), `duplicate wide check name: ${check.name}; give each wide check a distinct name`);
    names.add(key);
    requireValid(typeof check.command === "string" && check.command.trim(), `${check.name}: set command to a non-empty shell command string`);
    requireValid(strings(check.covers) && check.covers.every((id) => byId.has(id)), `${check.name}: set covers to an array of ids from contracts, or []`);
    const isolated = check.covers.find((id) => byId.get(id).isolate);
    requireValid(isolated === undefined, `${check.name}: covers isolated contract ${isolated}; remove it from covers and put the check in that spec's verification, or set isolate to false`);
  }
  return { contracts, byId, maxParallel, wideChecks: manifest.wide_checks };
}

function statIfPresent(file, options) {
  return statSync(file, { ...options, throwIfNoEntry: false });
}

function claimMarker(contract) {
  const { markerPath, specPath } = contract;
  const contents = JSON.stringify({ runner: "batch", pid: process.pid, spec: specPath, started_at: startedAt }) + "\n";
  try {
    writeFileSync(markerPath, contents, { flag: "wx" });
  } catch (error) {
    if (error.code !== "EEXIST") throw error;
    let fd;
    try {
      fd = openSync(markerPath, "r+");
    } catch (openError) {
      if (openError.code === "ENOENT") return false;
      throw openError;
    }
    try {
      if (Date.now() - fstatSync(fd).mtimeMs < MARKER_STALE_MS) return false;
      ftruncateSync(fd, 0);
      writeFileSync(fd, contents);
    } finally {
      closeSync(fd);
    }
  }
  contract.refreshMarker = true;
  return true;
}

function withOwnedMarker(contract, action, runner = "batch", pid = process.pid) {
  try {
    const fd = openSync(contract.markerPath, "r+");
    try {
      const marker = JSON.parse(readFileSync(fd, "utf8"));
      if (marker?.runner === runner && marker.pid === pid) {
        action?.(fd);
        return true;
      }
    } finally {
      closeSync(fd);
    }
  } catch (error) {
    if (error.code !== "ENOENT" && !(error instanceof SyntaxError)) throw error;
  }
  return false;
}

function releaseMarker(contract) {
  contract.refreshMarker = false;
  return withOwnedMarker(contract, () => unlinkSync(contract.markerPath));
}

function diagnostic(message) {
  process.stderr.write(`[run-batch] ${message}\n`);
}

function refreshMarkers(contracts) {
  const now = new Date();
  for (const contract of contracts) {
    if (!contract.refreshMarker) continue;
    try {
      if (!withOwnedMarker(contract, (fd) => futimesSync(fd, now, now))) {
        contract.refreshMarker = false;
        diagnostic(`${contract.id}: lost running marker`);
      }
    } catch (error) {
      diagnostic(`${contract.id}: could not refresh running marker: ${error.message}`);
    }
  }
}

// Windows terminates a child when ChildProcess.kill receives SIGINT. Deliver the
// event inside the Node child so its SIGINT handler can finish before exit.
const WINDOWS_INTERRUPT = `data:text/javascript,${encodeURIComponent(`
  process.on("message", (message) => {
    if (message !== "SIGINT") return;
    if (process.listenerCount("SIGINT")) {
      process.emit("SIGINT");
    } else {
      process.on("newListener", function deliver(event) {
        if (event !== "SIGINT") return;
        process.off("newListener", deliver);
        queueMicrotask(() => process.emit("SIGINT"));
      });
    }
  });
  process.channel.unref();
`)}`;

class BatchProcesses {
  interrupted = false;
  runners = new Set();
  wideChild = null;

  interrupt = () => {
    if (this.interrupted) return;
    this.interrupted = true;
    for (const child of this.runners) {
      if (WINDOWS) {
        if (child.connected) child.send("SIGINT", (error) => {
          if (error) diagnostic(`could not interrupt runner ${child.pid}: ${error.message}`);
        });
      } else {
        child.kill("SIGINT");
      }
    }
    const child = this.wideChild;
    if (!child?.pid) return;
    if (WINDOWS) {
      const stop = spawn("taskkill", ["/pid", String(child.pid), "/T", "/F"], { stdio: "ignore" });
      stop.on("error", (error) => {
        diagnostic(`could not stop wide check process tree: ${error.message}`);
        child.kill();
      });
      stop.on("exit", (code) => {
        if (code !== 0 && child.exitCode === null) child.kill();
      });
    } else {
      try {
        process.kill(-child.pid, "SIGKILL");
      } catch (error) {
        if (error.code !== "ESRCH") diagnostic(`could not stop wide check: ${error.message}`);
      }
    }
  };
}

function waitForChild(child) {
  return new Promise((resolve, reject) => {
    child.once("error", reject);
    child.once("close", (code) => resolve(code ?? 1));
  });
}

async function prepareWorktree(contract, cwd) {
  const worktreePath = `.fable-advisor/worktrees/${contract.id}`;
  const worktree = path.resolve(cwd, worktreePath);
  await mkdir(path.dirname(worktree), { recursive: true });
  const code = await waitForChild(spawn("git", ["worktree", "add", "--detach", worktree, "HEAD"], {
    cwd, stdio: ["ignore", "inherit", "inherit"],
  }));
  requireValid(code === 0, `git worktree add exited with code ${code}`);
  contract.worktree_path = worktreePath;
  const specPath = path.join(worktree, PENDING, `${contract.id}.json`);
  await mkdir(path.dirname(specPath), { recursive: true });
  await writeFile(specPath, contract.raw);
  return { cwd: worktree, specPath };
}

function receiptVersion(file) {
  const info = statIfPresent(file, { bigint: true });
  return info && `${info.ino}:${info.size}:${info.mtimeNs}:${info.ctimeNs}`;
}

async function copyReceipt(contract, source, cwd, relativeReceipt) {
  const sourceDir = path.join(source, RECEIPTS);
  const targetDir = path.join(cwd, RECEIPTS);
  await mkdir(targetDir, { recursive: true });
  for (const file of await readdir(sourceDir)) {
    if (new RegExp(`^${contract.hash}\\.verification-\\d+\\.log$`).test(file)) {
      await copyFile(path.join(sourceDir, file), path.join(targetDir, file));
    }
  }
  const target = path.join(cwd, relativeReceipt);
  const temporary = `${target}.${process.pid}.tmp`;
  try {
    await copyFile(path.join(source, relativeReceipt), temporary);
    await rename(temporary, target);
  } finally {
    if (statIfPresent(temporary)) unlinkSync(temporary);
  }
}

async function runContract(contract, workspace, processes) {
  const run = contract.isolate ? await prepareWorktree(contract, workspace) : {
    cwd: workspace, specPath: contract.specPath,
  };
  if (processes.interrupted) return "interrupted";
  const relativeReceipt = `${RECEIPTS}/${contract.hash}.json`;
  const receiptFile = path.join(run.cwd, relativeReceipt);
  const before = receiptVersion(receiptFile);
  if (!withOwnedMarker(contract)) return "marker_conflict";
  const env = { ...process.env };
  delete env.FABLE_BATCH_PID;
  if (!contract.isolate) {
    contract.refreshMarker = false;
    env.FABLE_BATCH_PID = String(process.pid);
  }

  const script = fileURLToPath(new URL(`./run-${contract.runner}.mjs`, import.meta.url));
  const args = ["--spec", run.specPath, "--cwd", run.cwd];
  const stdio = ["ignore", "inherit", "inherit"];
  const child = WINDOWS
    ? fork(script, args, { env, execArgv: ["--import", WINDOWS_INTERRUPT], stdio: [...stdio, "ipc"] })
    : spawn(process.execPath, [script, ...args], { env, detached: true, stdio });
  processes.runners.add(child);
  child.once("exit", () => { contract.refreshMarker = false; });
  try {
    await waitForChild(child);
  } finally {
    processes.runners.delete(child);
  }
  if (!contract.isolate && child.pid) {
    withOwnedMarker(contract, () => unlinkSync(contract.markerPath), contract.runner, child.pid);
  }

  const after = receiptVersion(receiptFile);
  if (!after || after === before) return processes.interrupted ? "interrupted" : "no_receipt";
  const receipt = JSON.parse(readFileSync(receiptFile, "utf8"));
  requireValid(typeof receipt?.error_class === "string" && receipt.error_class, "invalid runner receipt");
  if (contract.isolate) {
    await copyReceipt(contract, run.cwd, workspace, relativeReceipt);
  }
  contract.receipt_path = relativeReceipt;
  if (contract.isolate && receipt.error_class === "complete") {
    const pending = readFileSync(contract.specPath);
    requireValid(pending.equals(contract.raw), "pending spec changed while the runner was active");
    unlinkSync(contract.specPath);
  }
  return receipt.error_class;
}

function finishContract(contract, errorClass) {
  contract.error_class = errorClass;
  try {
    releaseMarker(contract);
  } catch (error) {
    diagnostic(`${contract.id}: could not release running marker: ${error.message}`);
    contract.error_class = "scheduler_failed";
  }
}

function claimMarkers(contracts, cwd) {
  if (!contracts.length) return;
  try {
    mkdirSync(path.join(cwd, ".fable-advisor", "running"), { recursive: true });
  } catch (error) {
    diagnostic(`could not create running marker directory: ${error.message}`);
    for (const contract of contracts) contract.error_class = "scheduler_failed";
    return;
  }
  for (const contract of contracts) {
    try {
      if (!claimMarker(contract)) contract.error_class = "marker_conflict";
    } catch (error) {
      diagnostic(`${contract.id}: could not claim running marker: ${error.message}`);
      contract.error_class = "scheduler_failed";
    }
  }
}

function canShare(contract, active) {
  return contract.isolate || [...active.keys()].every((other) => other.isolate
    || (!contract.reportOnly && !other.reportOnly));
}

async function schedule(manifest, cwd, processes) {
  const { contracts, byId, maxParallel } = manifest;
  claimMarkers(contracts, cwd);
  const queued = new Set(contracts.filter((contract) => contract.refreshMarker));
  const active = new Map();
  const heartbeat = setInterval(() => refreshMarkers(contracts), HEARTBEAT_MS);
  try {
    while (queued.size || active.size) {
      for (const contract of queued) {
        const dependencies = contract.needs.map((id) => byId.get(id).error_class);
        const blocked = dependencies.some((status) => status !== null && status !== "complete");
        if (processes.interrupted || blocked) {
          queued.delete(contract);
          finishContract(contract, processes.interrupted ? "interrupted" : "blocked");
        } else if (active.size < maxParallel && dependencies.every((status) => status === "complete")
          && canShare(contract, active)) {
          queued.delete(contract);
          const done = runContract(contract, cwd, processes).then(
            (status) => finishContract(contract, status),
            (error) => {
              diagnostic(`${contract.id}: ${error.message}`);
              finishContract(contract, "scheduler_failed");
            },
          ).finally(() => active.delete(contract));
          active.set(contract, done);
        }
      }
      if (active.size) await Promise.race(active.values());
    }
  } finally {
    clearInterval(heartbeat);
  }
}

async function runWideCheck(check, manifest, cwd, batchName, processes) {
  const { name, command, covers } = check;
  const incomplete = covers.filter((id) => manifest.byId.get(id).error_class !== "complete");
  const reason = processes.interrupted ? "batch interrupted"
    : incomplete.length ? `contracts incomplete: ${incomplete.join(", ")}` : null;
  const result = { name, status: "skipped", exit_code: null, log_path: null, reason };
  if (reason) return result;
  try {
    const logPath = `${BATCHES}/${batchName}/${name}.log`;
    await mkdir(path.dirname(path.join(cwd, logPath)), { recursive: true });
    const log = await open(path.join(cwd, logPath), "w");
    try {
      if (processes.interrupted) return { ...result, reason: "batch interrupted" };
      result.log_path = logPath;
      const child = spawn(command, { cwd, shell: true, detached: !WINDOWS, stdio: ["ignore", log.fd, log.fd] });
      processes.wideChild = child;
      result.exit_code = await waitForChild(child);
      result.status = result.exit_code === 0 ? "passed" : "failed";
      if (processes.interrupted) result.reason = "batch interrupted";
    } finally {
      processes.wideChild = null;
      await log.close();
    }
  } catch (error) {
    result.status = "failed";
    result.reason = error.message;
  }
  return result;
}

async function runBatch(batchPath, cwd, batchName, processes) {
  const receipt = { status: "batch_invalid", contracts: [], wide_checks: [] };
  let input;
  let manifest;
  try {
    input = readJson(batchPath, "batch manifest").value;
    manifest = validateManifest(input, cwd);
  } catch (error) {
    receipt.reason = error.message;
    diagnostic(receipt.reason);
    if (Array.isArray(input?.contracts)) {
      receipt.contracts = input.contracts.map((entry) => ({
        id: typeof entry?.spec === "string" ? path.basename(entry.spec, ".json") : null,
        error_class: "batch_invalid", receipt_path: null, worktree_path: null,
      }));
    }
    if (Array.isArray(input?.wide_checks)) {
      receipt.wide_checks = input.wide_checks.map((check) => ({
        name: check?.name ?? null, status: "skipped", exit_code: null, log_path: null, reason: receipt.reason,
      }));
    }
    return receipt;
  }

  await schedule(manifest, cwd, processes);
  receipt.contracts = manifest.contracts.map(({ id, error_class, receipt_path, worktree_path }) => ({
    id, error_class, receipt_path, worktree_path,
  }));
  for (const check of manifest.wideChecks) {
    receipt.wide_checks.push(await runWideCheck(check, manifest, cwd, batchName, processes));
  }
  const complete = receipt.contracts.every(({ error_class }) => error_class === "complete")
    && receipt.wide_checks.every(({ status }) => status === "passed");
  receipt.status = complete ? "complete" : "partial";
  return receipt;
}

async function main() {
  const { values } = parseArgs({ options: { batch: { type: "string" }, cwd: { type: "string" } } });
  requireValid(values.batch && values.cwd, "usage: run-batch.mjs --batch <manifest> --cwd <workspace>");
  const batchPath = path.resolve(values.batch);
  const batchName = path.basename(batchPath, path.extname(batchPath));
  requireValid(filename(batchName), `invalid batch name: ${batchName}; pass --batch with a manifest file name such as batch.json`);
  const cwd = path.resolve(values.cwd);
  const processes = new BatchProcesses();
  process.on("SIGINT", processes.interrupt);
  process.on("SIGTERM", processes.interrupt);
  try {
    const receipt = await runBatch(batchPath, cwd, batchName, processes);
    const directory = path.join(cwd, BATCHES);
    await mkdir(directory, { recursive: true });
    if (processes.interrupted) receipt.status = "interrupted";
    writeFileSync(path.join(directory, `${batchName}.receipt.json`), `${JSON.stringify(receipt, null, 2)}\n`);
    try {
      const { appendEvent } = await import("./telemetry.mjs");
      await appendEvent("batch_receipt", {
        batch: batchName,
        status: receipt.status,
        contracts: receipt.contracts.map(({ id, error_class }) => ({ id, error_class })),
        wide_checks: receipt.wide_checks.map(({ name, status }) => ({
          name: typeof name === "string" ? name : null, status,
        })),
      });
    } catch {
      diagnostic("telemetry append failed");
    }
    return receipt.status === "complete" ? 0 : 1;
  } finally {
    process.off("SIGINT", processes.interrupt);
    process.off("SIGTERM", processes.interrupt);
  }
}

try {
  process.exitCode = await main();
} catch (error) {
  diagnostic(error.message);
  process.exitCode = 1;
}
