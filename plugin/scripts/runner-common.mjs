import { spawn } from "node:child_process";
// Cooldown policy follows agent-cast (MIT).
import { createHash, randomUUID } from "node:crypto";
import { createWriteStream } from "node:fs";
import { lstat, mkdir, open, readFile, readdir, realpath, rename, stat, unlink, writeFile } from "node:fs/promises";
import { homedir } from "node:os";
import path from "node:path";

const OUTPUT_TAIL_LENGTH = 2_000;
const LOG_QUEUE_LIMIT = 16 * 1024 * 1024;
const MAX_TIMER_DELAY_MS = 2_147_483_647;
export const PROCESS_GRACE_MS = 2_000;
// A stopped CLI gets this long after SIGINT to close its session before SIGKILL.
export const INTERRUPT_GRACE_MS = 5_000;
// The receipt gate treats a running marker older than MARKER_STALE_MS as dead; keep both values in step with hooks/receipt-gate.py.
export const MARKER_STALE_MS = 180_000;
// An older GPT model runs as requested; the route check reads it as the profile model it stands in for.
export const CODEX_ROUTE_MODELS = new Map(
  ["gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-astra", "gpt-6.1-sol", "gpt-6.1-terra"].map((model) => [model, "gpt-6.3-astra"]),
);

// The batch scheduler names itself in FABLE_BATCH_PID so this runner can take over its marker;
// the CLI and the verification commands inherit the environment, so the variable is removed before either starts.
export function takeBatchPid() {
  const batchPid = process.env.FABLE_BATCH_PID;
  delete process.env.FABLE_BATCH_PID;
  return batchPid;
}

export function errorMessage(error) {
  return error instanceof Error ? error.message : String(error);
}

export function requireString(value, name, { nonEmpty = false } = {}) {
  if (typeof value !== "string" || (nonEmpty && value.trim() === "")) {
    throw new Error(`Set ${name} to ${nonEmpty ? "a non-empty string" : "a string"}`);
  }
}

export function requireStringArray(value, name, { nonEmptyItems = false, minLength = 0 } = {}) {
  if (!Array.isArray(value) || value.length < minLength) {
    throw new Error(`Set ${name} to an array of strings with at least ${minLength} item(s)`);
  }
  for (const item of value) {
    requireString(item, `${name} item`, { nonEmpty: nonEmptyItems });
  }
}

export function requirePositiveNumber(value, name) {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) {
    throw new Error(`Set ${name} to a finite number greater than zero`);
  }
}

export function validateTitle(title, slug, diagnostic) {
  if (title === undefined) return slug;
  const text = typeof title === "string" ? title : "";
  const line = text.replace(/[\s\p{White_Space}]+/gu, (space) => /[\r\n\u2028\u2029]/u.test(space) ? " " : space);
  if (line !== text) diagnostic("Merged title lines into one line.");
  if (!/[^\s\p{White_Space}]/u.test(line)) {
    diagnostic("Used the spec slug for a blank title.");
    return slug;
  }
  const points = [...line];
  if (points.length <= 80) return line;
  diagnostic("Truncated title to 80 Unicode code points.");
  return points.slice(0, 79).join("") + "…";
}

export function hashSpec(raw) {
  return createHash("sha256").update(raw).digest("hex");
}

export function createDeadlineTimer(delayMs, callback) {
  const deadline = Date.now() + delayMs;
  let handle;

  const schedule = () => {
    const remaining = deadline - Date.now();
    if (remaining <= 0) {
      callback();
      return;
    }
    handle = setTimeout(schedule, Math.min(remaining, MAX_TIMER_DELAY_MS));
  };

  schedule();
  return () => clearTimeout(handle);
}

export function monitorProcess(runtime, child, onExit = () => {}) {
  const result = { code: null, signal: null, spawnError: null, stopped: false, closedAt: null };
  let drainTimer;
  let drainDeadline = Infinity;
  let settled = false;
  let resolveDone;
  const done = new Promise((resolve) => { resolveDone = resolve; });
  const finish = (closedAt = null) => {
    if (settled) return;
    settled = true;
    clearTimeout(drainTimer);
    result.closedAt = closedAt;
    if (closedAt === null) {
      runtime.forcedCleanup = true;
      runtime.diagnostic(`process ${child.pid ?? "unstarted"} cleanup deadline reached; exit observed: ${result.stopped}; closing pipes, later output will be discarded`);
      for (const stream of child.stdio) stream?.destroy();
      child.unref();
    }
    resolveDone(result);
  };
  const stop = (delayMs = PROCESS_GRACE_MS) => {
    // A descendant can retain pipes after exit, or survive a tree-kill attempt.
    // A later call only brings the deadline forward.
    const deadline = Date.now() + delayMs;
    if (settled || deadline >= drainDeadline) return;
    clearTimeout(drainTimer);
    drainDeadline = deadline;
    drainTimer = setTimeout(() => finish(), delayMs);
  };
  child.once("exit", (code, signal) => {
    result.code = code;
    result.signal = signal;
    result.stopped = true;
    onExit(new Date().toISOString());
    stop();
  });
  child.once("error", (error) => {
    result.spawnError = error;
    if (!child.pid) {
      result.stopped = true;
      onExit();
      stop();
    }
  });
  child.once("close", (code, signal) => {
    result.code = code;
    result.signal = signal;
    finish(Date.now());
  });
  return { done, stop };
}

export async function captureProcess(runtime, command, args, options = {}, timeoutMs = null) {
  let child;
  try {
    child = spawn(command, args, { ...options, stdio: ["ignore", "pipe", "pipe"] });
  } catch (error) {
    return { code: null, stdout: "", stderr: "", error };
  }

  const stdout = [];
  let stderr = "";
  let timeoutError = null;
  const lifecycle = monitorProcess(runtime, child);
  const timer = timeoutMs === null ? null : setTimeout(() => {
    timeoutError = new Error(`${command} termination deadline reached`);
    lifecycle.stop();
    child.kill("SIGKILL");
  }, timeoutMs);
  child.stderr.setEncoding("utf8");
  child.stdout.on("data", (chunk) => { stdout.push(chunk); });
  child.stderr.on("data", (chunk) => { stderr += chunk; });
  const result = await lifecycle.done;
  clearTimeout(timer);
  const bytes = Buffer.concat(stdout);
  return { code: result.code, stdout: options.rawOutput ? bytes : bytes.toString("utf8"), stderr, error: timeoutError ?? result.spawnError };
}

export async function killProcessTree(runtime, child) {
  const { diagnostic } = runtime;
  if (!child.pid) {
    return;
  }

  if (process.platform === "win32") {
    const result = await captureProcess(
      runtime, "taskkill", ["/pid", String(child.pid), "/T", "/F"], {}, PROCESS_GRACE_MS,
    );
    if (result.error || result.code !== 0) {
      diagnostic(`taskkill failed: ${errorMessage(result.error ?? result.stderr.trim())}`);
    }
    return;
  }

  if (!signalProcessGroup(runtime, child, "SIGINT")) return;
  if (await processGroupExits(child.pid, INTERRUPT_GRACE_MS)) return;
  signalProcessGroup(runtime, child, "SIGKILL");
}

// Returns false when the process group is already gone.
export function signalProcessGroup({ diagnostic }, child, signal) {
  try {
    process.kill(-child.pid, signal);
    return true;
  } catch (error) {
    if (error?.code === "ESRCH") return false;
    diagnostic(`process-group ${signal} failed: ${errorMessage(error)}`);
    try {
      child.kill(signal);
    } catch (fallbackError) {
      diagnostic(`child ${signal} failed: ${errorMessage(fallbackError)}`);
    }
    return true;
  }
}

export async function processGroupExits(pid, waitMs) {
  const deadline = Date.now() + waitMs;
  for (;;) {
    try {
      process.kill(-pid, 0);
    } catch (error) {
      if (error?.code === "ESRCH") return true;
    }
    if (Date.now() >= deadline) return false;
    await new Promise((resolve) => { setTimeout(resolve, 100); });
  }
}

function relativePath(root, file) {
  const rel = path.relative(root, file);
  if (rel === ".." || rel.startsWith(`..${path.sep}`) || path.isAbsolute(rel)) {
    throw new Error(`Path escapes workspace: ${file}`);
  }
  return rel.split(path.sep).join("/");
}

async function inspectPath(root, rel) {
  let file = root;
  for (const part of rel.split("/")) {
    file = path.join(file, part);
    const info = await lstat(file).catch((error) => {
      if (error.code !== "ENOENT") throw error;
      return null;
    });
    if (!info) return null;
    if (info.isSymbolicLink()) relativePath(root, await realpath(file));
  }
  const info = await stat(file);
  if (!(info.mode & 0o444) || (!info.isDirectory() && !info.isFile())) {
    throw new Error(`Cannot read scoped path: ${file}`);
  }
  return info;
}

async function expandScopedFiles(cwd, entries) {
  requireStringArray(entries, "files", { nonEmptyItems: true });
  const root = await realpath(cwd);
  const paths = new Set();
  const ancestors = new Set();
  async function visit(rel) {
    if (rel.split("/").some((part) => part === ".git" || part === ".fable-advisor")) return;
    const info = await inspectPath(root, rel);
    if (!info?.isDirectory()) {
      paths.add(rel);
      return;
    }
    const dir = await realpath(path.join(root, rel));
    if (ancestors.has(dir)) throw new Error(`Directory cycle: ${rel}`);
    ancestors.add(dir);
    for (const name of await readdir(dir)) await visit(path.posix.join(rel, name));
    ancestors.delete(dir);
  }
  for (const entry of entries) await visit(relativePath(cwd, path.resolve(cwd, entry)));
  return [...paths].sort();
}

async function readScopedFile(cwd, file) {
  try {
    return await readFile(path.join(cwd, file));
  } catch (error) {
    if (error.code === "ENOENT") return null;
    throw error;
  }
}

export async function digestFiles(cwd, files) {
  const digests = new Map();
  for (const file of await expandScopedFiles(cwd, files)) {
    const bytes = await readScopedFile(cwd, file);
    digests.set(file, bytes === null ? "<deleted>" : hashSpec(bytes));
  }
  return digests;
}

export function compareFileDigests(before, after) {
  const files = new Set([...before.keys(), ...after.keys()]);
  return [...files].filter((file) => (before.get(file) ?? "<deleted>") !== (after.get(file) ?? "<deleted>")).sort();
}

export function parseChangedFiles(output) {
  return output.split(/\r?\n/u).flatMap((line) => {
    if (line.length < 4) return [];
    const status = line.slice(0, 2);
    let file = line.slice(3);
    if (status.includes("R") || status.includes("C")) {
      const renameSeparator = file.lastIndexOf(" -> ");
      if (renameSeparator !== -1) {
        file = file.slice(renameSeparator + 4);
      }
    }
    return file === "" ? [] : [file];
  });
}

export async function collectChangedFiles(runtime, cwd) {
  const result = await captureProcess(runtime, "git", ["-C", cwd, "status", "--porcelain"]);
  if (result.error || result.code !== 0) {
    runtime.diagnostic(`git status unavailable: ${errorMessage(result.error ?? result.stderr.trim())}`);
    return { files: [], failed: true };
  }
  return { files: parseChangedFiles(result.stdout), failed: false };
}

function appendTail(current, chunk) {
  const combined = current + chunk;
  return combined.length <= OUTPUT_TAIL_LENGTH
    ? combined
    : combined.slice(-OUTPUT_TAIL_LENGTH);
}

function openVerificationLog({ diagnostic }, cwd, logPath) {
  const stream = createWriteStream(path.join(cwd, logPath));
  const closed = new Promise((resolve) => { stream.once("close", resolve); });
  let failure = null;
  let fellBehind = false;
  stream.on("error", (error) => { failure ??= error; });
  return {
    write(chunk) {
      if (failure !== null) return;
      stream.write(chunk);
      // shortcut: a log that falls behind the command's output is dropped rather than slowing the command it records; ceiling: when disk writes lag the output by more than LOG_QUEUE_LIMIT bytes, output_log is null; replace when: a receipt shows output_log null with a "fell more than" diagnostic.
      if (stream.writableLength > LOG_QUEUE_LIMIT) {
        fellBehind = true;
        failure = new Error(`writing fell more than ${LOG_QUEUE_LIMIT} bytes behind the output`);
        stream.destroy();
      }
    },
    async close() {
      stream.end();
      await closed;
      if (failure === null) return logPath;
      diagnostic(`could not write verification log ${logPath}: ${errorMessage(failure)}`);
      if (fellBehind) {
        try {
          await unlink(path.join(cwd, logPath));
        } catch (error) {
          diagnostic(`could not remove partial verification log ${logPath}: ${errorMessage(error)}`);
        }
      }
      return null;
    },
  };
}

async function runVerificationCommand(runtime, command, cwd, logPath) {
  const log = openVerificationLog(runtime, cwd, logPath);
  let outputTail = "";
  const record = (chunk) => {
    outputTail = appendTail(outputTail, chunk);
    log.write(chunk);
  };
  let child;
  try {
    child = spawn(command, { cwd, shell: true, stdio: ["ignore", "pipe", "pipe"] });
  } catch (error) {
    record(errorMessage(error));
    return { command, exit_code: 1, output_tail: outputTail, output_log: await log.close() };
  }

  const lifecycle = monitorProcess(runtime, child);
  child.stdout.setEncoding("utf8");
  child.stderr.setEncoding("utf8");
  child.stdout.on("data", record);
  child.stderr.on("data", record);
  const result = await lifecycle.done;
  if (result.spawnError) record(errorMessage(result.spawnError));
  return { command, exit_code: result.code ?? 1, output_tail: outputTail, output_log: await log.close() };
}

export async function runVerification(runtime, commands, cwd, specHash) {
  const receiptDirectory = path.join(cwd, ".fable-advisor", "receipts");
  try {
    await mkdir(receiptDirectory, { recursive: true });
  } catch (error) {
    runtime.diagnostic(`could not create receipt directory ${receiptDirectory}: ${errorMessage(error)}`);
  }
  const results = [];
  for (const [index, command] of commands.entries()) {
    const logPath = `.fable-advisor/receipts/${specHash}.verification-${index + 1}.log`;
    results.push(await runVerificationCommand(runtime, command, cwd, logPath));
  }
  return results;
}

export async function emitReceipt(runtime, receipt) {
  const { exitCode } = await emitReceiptWithStatus(runtime, receipt);
  return exitCode;
}

export async function emitReceiptWithStatus(runtime, receipt) {
  const json = `${JSON.stringify(receipt, null, 2)}\n`;
  let written = false;

  if (receipt.spec_hash !== null) {
    const receiptDirectory = path.join(receipt.cwd, ".fable-advisor", "receipts");
    const receiptPath = path.join(receiptDirectory, `${receipt.spec_hash}.json`);
    try {
      await mkdir(receiptDirectory, { recursive: true });
      await writeFile(receiptPath, json, "utf8");
      written = true;
    } catch (error) {
      runtime.diagnostic(`could not write receipt ${receiptPath}: ${errorMessage(error)}`);
    }
  }

  process.stdout.write(json);
  return { exitCode: receipt.error_class === "complete" ? 0 : 1, written };
}

export async function latestLaneActivity(cwd, sessionId, sessionIdKey) {
  const directory = path.join(cwd, ".fable-advisor", "receipts");
  let entries;
  try {
    entries = await readdir(directory, { withFileTypes: true });
  } catch (error) {
    if (error.code === "ENOENT") return null;
    throw new Error(`Make the receipt directory ${directory} readable (${errorMessage(error)})`);
  }
  let latest = null;
  for (const entry of entries) {
    if (!entry.isFile() || !entry.name.endsWith(".json")) continue;
    try {
      const receipt = JSON.parse(await readFile(path.join(directory, entry.name), "utf8"));
      if (receipt?.[sessionIdKey] !== sessionId || typeof receipt.lane_finished_at !== "string") continue;
      const finishedAt = Date.parse(receipt.lane_finished_at);
      if (Number.isFinite(finishedAt) && (latest === null || finishedAt > latest)) latest = finishedAt;
    } catch {
      // Unreadable or malformed receipts cannot establish session activity.
      continue;
    }
  }
  return latest;
}

function formatDuration(ms) {
  const seconds = Math.floor(ms / 1_000);
  return `${Math.floor(seconds / 60)}m${String(seconds % 60).padStart(2, "0")}s`;
}

export async function claimMarker(markerPath, contents, batchPid) {
  try {
    await writeFile(markerPath, contents, { encoding: "utf8", flag: "wx" });
    return true;
  } catch (error) {
    if (error?.code !== "EEXIST") throw error;
  }
  let file;
  try {
    file = await open(markerPath, "r+");
  } catch (error) {
    if (error.code === "EACCES" || error.code === "EPERM") {
      const { mtimeMs } = await stat(markerPath);
      if (Date.now() - mtimeMs < MARKER_STALE_MS) return false;
    }
    throw error;
  }
  try {
    const { mtimeMs } = await file.stat();
    if (Date.now() - mtimeMs < MARKER_STALE_MS) {
      if (!batchPid) return false;
      const raw = await file.readFile("utf8");
      let marker;
      try {
        marker = JSON.parse(raw);
      } catch (error) {
        if (error instanceof SyntaxError) return false;
        throw error;
      }
      if (marker?.runner !== "batch" || String(marker.pid) !== batchPid) return false;
    }
    const bytes = Buffer.from(contents, "utf8");
    const { bytesWritten } = await file.write(bytes, 0, bytes.length, 0);
    if (bytesWritten !== bytes.length) throw new Error("incomplete running marker write");
    await file.truncate(bytes.length);
    return true;
  } finally {
    await file.close();
  }
}

// The running marker tells the receipt gate and a second runner that this spec is in flight.
export async function acquireRunningMarker(runtime, state, specPath, progress) {
  const { runner, batchPid, diagnostic, heartbeatMs } = runtime;
  const markerDirectory = path.join(state.cwd, ".fable-advisor", "running");
  const markerPath = path.join(markerDirectory, `${state.specHash}.json`);
  const startedMs = Date.now();
  const render = () => `${JSON.stringify({
    runner,
    pid: process.pid,
    spec: path.resolve(specPath),
    started_at: state.startedAt,
    heartbeat_at: new Date().toISOString(),
    phase: progress.phase,
    events: progress.events,
    session_id: progress.sessionId,
  }, null, 2)}\n`;
  try {
    await mkdir(markerDirectory, { recursive: true });
    if (!(await claimMarker(markerPath, render(), batchPid))) {
      diagnostic(`another runner is running this spec (marker ${markerPath}); wait for that runner to exit instead of starting a second one`);
      return null;
    }
  } catch (error) {
    diagnostic(`could not write running marker ${markerPath}: ${errorMessage(error)}; the receipt gate will not see this run`);
    return async () => {};
  }

  let pendingWrite;
  const writeMarker = () => writeFile(markerPath, render(), "utf8").catch((error) => {
      diagnostic(`could not refresh running marker ${markerPath}: ${errorMessage(error)}`);
  });
  const refresh = (immediate = false) => {
    if (pendingWrite && !immediate) return;
    const write = pendingWrite ? pendingWrite.then(writeMarker) : writeMarker();
    pendingWrite = write;
    void write.then(() => {
      if (pendingWrite === write) pendingWrite = undefined;
    });
  };
  runtime.onMarkerReady?.(() => refresh(true));
  const heartbeat = setInterval(() => {
    const lastEvent = progress.lastEventAt === null
      ? "none yet"
      : `${formatDuration(Date.now() - progress.lastEventAt)} ago`;
    diagnostic(`running ${formatDuration(Date.now() - startedMs)}; phase ${progress.phase}; ${progress.events} events; last event ${lastEvent}`);
    refresh();
  }, heartbeatMs);
  heartbeat.unref();
  return async () => {
    clearInterval(heartbeat);
    await pendingWrite;
    try {
      await unlink(markerPath);
    } catch (error) {
      diagnostic(`could not remove running marker ${markerPath}: ${errorMessage(error)}`);
    }
  };
}

export const COOLDOWN_MS = 300_000;

function cooldownDirectory() {
  return path.join(homedir(), ".fable-advisor", "cooldown");
}

async function ignoreMissing(operation) {
  try {
    return await operation();
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
  }
}

async function cooldownFiles(directory) {
  const entries = await ignoreMissing(() => readdir(directory, { withFileTypes: true }));
  return (entries ?? []).filter((entry) => entry.isFile()).map((entry) => entry.name);
}

async function readCooldownRecord(file, strict = true) {
  const raw = await ignoreMissing(() => readFile(file, "utf8"));
  if (raw === undefined) return;
  try {
    const data = JSON.parse(raw);
    const { lane, failed_at, error_class } = data ?? {};
    const timestamp = typeof failed_at === "string" ? Date.parse(failed_at) : NaN;
    if (typeof lane !== "string" || !lane.trim() || !Number.isFinite(timestamp)
        || typeof error_class !== "string" || !error_class.trim()) {
      throw new Error("Expected lane, failed_at and error_class");
    }
    // A record written by this host is never later than now; a far-future time
    // would also overflow the cooldown end date.
    if (timestamp > Date.now() + COOLDOWN_MS) throw new Error("failed_at is in the future");
    return { lane, failed_at, error_class, timestamp };
  } catch (error) {
    if (strict) throw new Error(`Invalid cooldown record ${file}: ${errorMessage(error)}`);
  }
}

export async function readCooldown(lane) {
  const directory = cooldownDirectory();
  let latest;
  for (const name of (await cooldownFiles(directory)).sort()) {
    if (!name.endsWith(".json")) continue;
    const record = await readCooldownRecord(path.join(directory, name));
    if (record?.lane === lane && (!latest || record.timestamp > latest.timestamp)) {
      latest = record;
    }
  }
  if (!latest || Date.now() - latest.timestamp >= COOLDOWN_MS) return null;
  return { failed_at: latest.failed_at, error_class: latest.error_class };
}

async function pruneCooldown(directory, lane) {
  const cutoff = Date.now() - COOLDOWN_MS;
  for (const name of await cooldownFiles(directory)) {
    const file = path.join(directory, name);
    let timestamp;
    if (name.endsWith(".json")) {
      // Leave malformed records for the reader to report.
      const record = await readCooldownRecord(file, false);
      if (record?.lane !== lane) continue;
      timestamp = record.timestamp;
    } else if (name.endsWith(".tmp")) {
      timestamp = (await ignoreMissing(() => stat(file)))?.mtimeMs;
    }
    if (timestamp < cutoff) await ignoreMissing(() => unlink(file));
  }
}

export async function recordCooldown(lane, errorClass) {
  const record = { lane, failed_at: new Date().toISOString(), error_class: errorClass };
  const directory = cooldownDirectory();
  const id = randomUUID();
  const temporary = path.join(directory, `${id}.tmp`);
  const file = path.join(directory, `${id}.json`);
  await mkdir(directory, { recursive: true });
  try {
    await writeFile(temporary, `${JSON.stringify(record)}\n`, { flag: "wx", mode: 0o600 });
    await rename(temporary, file);
  } finally {
    await ignoreMissing(() => unlink(temporary));
  }
  await pruneCooldown(directory, lane);
}

function reviewGitOutput(result, action, codes = [0]) {
  if (!result.error && codes.includes(result.code)) return result.stdout;
  const detail = result.error ? errorMessage(result.error) : result.stderr.trim() || `git exited with ${result.code}`;
  throw new Error(`${action}: ${detail}`);
}

async function reviewBaseTree(git, root, base) {
  const resolved = await git(root, ["rev-parse", "--verify", "--end-of-options", `${base}^{tree}`]);
  if (base === "HEAD" && resolved.code !== 0 && !resolved.error) {
    const branch = await git(root, ["status", "--porcelain=v2", "--branch", "--untracked-files=no"]);
    if (branch.code === 0 && !branch.error && /^# branch\.oid \(initial\)\r?$/m.test(branch.stdout)) {
      return reviewGitOutput(await git(root, ["hash-object", "-t", "tree", "--stdin"]), "Find the empty Git tree").trim();
    }
  }
  return reviewGitOutput(resolved, `Pass an existing Git revision as --diff (received ${base})`).trim();
}

function decodeDiff(file, bytes) {
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch (error) {
    if (!(error instanceof TypeError)) throw error;
    return `${file}: invalid UTF-8 encoding. Inspect the original bytes.`;
  }
}

async function nearestRepository(dir) {
  for (;;) {
    try {
      const info = await stat(path.join(dir, ".git"));
      if (info.isDirectory() || info.isFile()) return dir;
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
    if (path.dirname(dir) === dir) return null;
    dir = path.dirname(dir);
  }
}

async function scopedReviewDiff(git, cwd, base, files) {
  const chunks = [];
  const trees = new Map();
  for (const file of await expandScopedFiles(cwd, files)) {
    const absolute = path.resolve(cwd, file);
    const root = await nearestRepository(path.dirname(absolute));
    if (root && !trees.has(root)) {
      const ref = base ?? "HEAD";
      const result = await git(root, ["rev-parse", "--quiet", "--verify", "--end-of-options", `${ref}^{tree}`]);
      const tree = reviewGitOutput(result, `Pass an existing Git revision as --diff (received ${ref})`, base ? [0] : [0, 1]);
      trees.set(root, tree.trim());
    }
    const tree = trees.get(root);
    const rel = root && relativePath(root, absolute);
    if (tree && reviewGitOutput(await git(root, ["ls-tree", "-z", tree, "--", rel]), `Check ${file}`)) {
      const args = ["diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames", tree, "--", rel];
      const patch = reviewGitOutput(await git(root, args, true), `Collect changes from ${base ?? "HEAD"}`);
      if (!patch.length) continue;
      const text = decodeDiff(file, patch);
      chunks.push(/^Binary files .* differ$/m.test(text) ? `${file}: Binary file changed.` : `File: ${file}\n${text}`);
    } else {
      const bytes = await readScopedFile(cwd, file);
      if (bytes === null) chunks.push(`${file}: <deleted>`);
      else if (bytes.includes(0)) chunks.push(`${file}: Binary file. Inspect the original bytes.`);
      else chunks.push(`File: ${file}\n${decodeDiff(file, bytes)}`);
    }
  }
  return chunks.join("\n\n");
}

export async function collectReviewDiff(runtime, cwd, base, files) {
  const env = { ...process.env, LC_ALL: "C", GIT_OPTIONAL_LOCKS: "0" };
  const git = (directory, args, rawOutput = false) => captureProcess(runtime, "git", args, { cwd: directory, env, rawOutput });
  if (files?.length) {
    env.GIT_LITERAL_PATHSPECS = "1";
    return scopedReviewDiff(git, cwd, base, files);
  }
  base ??= "HEAD";
  const inside = await git(cwd, ["rev-parse", "--is-inside-work-tree"]);
  if (!inside.error && /^fatal: not a git repository\b/.test(inside.stderr)) return null;
  if (reviewGitOutput(inside, "Make Git available and pass a readable --cwd").trim() !== "true") return null;

  const root = reviewGitOutput(await git(cwd, ["rev-parse", "--show-toplevel"]), "Find the Git working tree").replace(/\r?\n$/, "");
  const tree = await reviewBaseTree(git, root, base);
  const diff = ["diff", "--no-ext-diff", "--no-textconv", "--no-color", "--binary"];
  const patches = [reviewGitOutput(await git(root, [...diff, tree, "--"]), `Collect changes from ${base}`)];
  const untracked = reviewGitOutput(await git(root, ["ls-files", "--others", "--exclude-standard", "-z"]), "List untracked files");
  for (const file of untracked.split("\0").filter(Boolean)) {
    const patch = await git(root, [...diff, "--no-index", "--", "/dev/null", `./${file}`]);
    // Git returns 1 for a no-index error as well as for a difference.
    const codes = /^(?:fatal|error):/m.test(patch.stderr) || (patch.stderr && !patch.stdout) ? [0] : [0, 1];
    patches.push(reviewGitOutput(patch, `Collect untracked file ${JSON.stringify(file)}`, codes));
  }
  return patches.join("");
}
