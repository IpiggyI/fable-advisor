#!/usr/bin/env node

import { spawn } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";
import { createWriteStream } from "node:fs";
import { mkdir, open, readFile, readdir, stat, unlink, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { performance } from "node:perf_hooks";
import path from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";
import { parseCodexReuseWindow, parseRoutingProfile, validateRoute } from "./routing-profile.mjs";

const DEFAULT_MODEL = "gpt-6.2-astra";
const DEFAULT_EFFORTS = new Map([
  ["gpt-6.2-astra", "medium"],
  ["gpt-6.2-sol", "high"],
  ["gpt-6-astra", "medium"],
  ["gpt-6.1-sol", "high"],
  ["gpt-6.1-terra", "high"],
]);
// An older model runs as requested; the route check reads it as the profile model it stands in for.
const ROUTE_MODELS = new Map([
  ["gpt-6-astra", "gpt-6.2-astra"],
  ["gpt-6.1-sol", "gpt-6.2-sol"],
  ["gpt-6.1-terra", "gpt-6.2-sol"],
]);
const DEFAULT_IDLE_TIMEOUT_SEC = 600;
const interruption = new AbortController();
const SESSION_TIMEOUT_MS = 30_000;
const OUTPUT_TAIL_LENGTH = 2_000;
const LOG_QUEUE_LIMIT = 16 * 1024 * 1024;
const MAX_TIMER_DELAY_MS = 2_147_483_647;
const PROCESS_GRACE_MS = 2_000;
// A stopped CLI gets this long after SIGINT to close its session before SIGKILL.
const INTERRUPT_GRACE_MS = 5_000;
// The receipt gate treats a running marker older than MARKER_STALE_MS as dead; keep both values in step with hooks/receipt-gate.py.
const HEARTBEAT_MS = 60_000;
const MARKER_STALE_MS = 180_000;
// The batch scheduler names itself in FABLE_BATCH_PID so this runner can take over its marker;
// the CLI and the verification commands inherit the environment, so the variable is removed before either starts.
const BATCH_PID = process.env.FABLE_BATCH_PID;
delete process.env.FABLE_BATCH_PID;
const progress = { phase: "preparing", events: 0, lastEventAt: null, sessionId: null };
let releaseRunningMarker = async () => {};
let forcedCleanup = false;
const IS_WINDOWS = process.platform === "win32";
const VALID_MODELS = new Set(DEFAULT_EFFORTS.keys());
const VALID_EFFORTS = new Set(["low", "medium", "high", "xhigh", "max"]);
const VALID_SERVICE_TIERS = new Set(["fast"]);
const PREAMBLE_DIR = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  "..",
  "skills",
  "orchestration",
);
const PREAMBLE_PATH = path.join(PREAMBLE_DIR, "lane-preamble.md");
const REPORT_PREAMBLE_PATH = path.join(PREAMBLE_DIR, "lane-preamble-report.md");
const ROUTING_PROFILE_PATH = path.join(PREAMBLE_DIR, "routing-profile.md");
const SPEC_KEYS = new Set([
  "role",
  "tier",
  "basis",
  "mode",
  "objective",
  "files",
  "interfaces",
  "constraints",
  "verification",
  "model",
  "effort",
  "service_tier",
  "profile",
  "timeout_sec",
  "idle_timeout_sec",
  "resume_session_id",
  "allow_stale_reuse_reason",
  "title",
]);

function diagnostic(message) {
  process.stderr.write(`[run-codex] ${message}\n`);
}

function errorMessage(error) {
  return error instanceof Error ? error.message : String(error);
}

function parseArguments(argv) {
  let specPath;
  let cwd;

  for (let index = 0; index < argv.length; index += 1) {
    const argument = argv[index];
    if (argument !== "--spec" && argument !== "--cwd") {
      return { specPath, cwd, error: `Remove unknown argument ${argument}; use --spec <file> and optionally --cwd <repo>` };
    }

    const value = argv[index + 1];
    if (!value || value.startsWith("--")) {
      return { specPath, cwd, error: `Pass ${argument} followed by ${argument === "--spec" ? "the spec file path" : "the repository path"}` };
    }
    if (argument === "--spec") {
      if (specPath !== undefined) {
        return { specPath, cwd, error: "Keep one --spec <file> argument" };
      }
      specPath = value;
    } else {
      if (cwd !== undefined) {
        return { specPath, cwd, error: "Keep one --cwd <repo> argument" };
      }
      cwd = value;
    }
    index += 1;
  }

  if (specPath === undefined) {
    return { specPath, cwd, error: "Pass --spec <file> with the path to the JSON spec" };
  }
  return { specPath, cwd, error: null };
}

const CLAUDE_LANE_NEXT_ACTION = "This contract cannot run on the codex lane: delete the pending spec, tell the user, and dispatch it on the claude lane (SKILL.md \"Re-routing\").";

// A spec_invalid cause that no spec edit fixes: the contract belongs on the claude lane.
function claudeLaneError(message) {
  const error = new Error(message);
  error.nextAction = CLAUDE_LANE_NEXT_ACTION;
  return error;
}

function requireString(value, name, { nonEmpty = false } = {}) {
  if (typeof value !== "string" || (nonEmpty && value.trim() === "")) {
    throw new Error(`Set ${name} to ${nonEmpty ? "a non-empty string" : "a string"}`);
  }
}

function requireStringArray(value, name, { nonEmptyItems = false, minLength = 0 } = {}) {
  if (!Array.isArray(value) || value.length < minLength) {
    throw new Error(`Set ${name} to an array of strings with at least ${minLength} item(s)`);
  }
  for (const item of value) {
    requireString(item, `${name} item`, { nonEmpty: nonEmptyItems });
  }
}

function requirePositiveNumber(value, name) {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) {
    throw new Error(`Set ${name} to a finite number greater than zero`);
  }
}

function normalizeSpec(value) {
  if (value === null || typeof value !== "object" || Array.isArray(value)) {
    throw new Error("Write the spec as a JSON object");
  }

  const unknownKeys = Object.keys(value).filter((key) => !SPEC_KEYS.has(key));
  if (unknownKeys.length > 0) {
    throw new Error(`Remove unknown top-level key(s): ${unknownKeys.join(", ")}; allowed keys: ${[...SPEC_KEYS].join(", ")}`);
  }

  if (value.mode !== undefined) {
    if (!["implement", "report"].includes(value.mode)) {
      throw new Error("Set mode to implement or report");
    }
  }
  const mode = value.mode ?? "implement";
  const role = mode === "implement" ? "worker" : "advisor";
  if (mode === "report" && value.role === "explorer") {
    throw claudeLaneError("The routing profile's explorer row has no GPT candidate; dispatch the explorer on the claude lane");
  }
  if (value.role !== role) {
    throw new Error(`Set role to ${role} for ${mode} mode`);
  }
  if (!["mainstay", "crux", "rescue"].includes(value.tier)) {
    throw new Error("Set tier to mainstay, crux, or rescue");
  }
  requireString(value.objective, "objective", { nonEmpty: true });
  requireStringArray(value.files, "files");
  requireString(value.interfaces, "interfaces");
  requireString(value.constraints, "constraints");
  requireStringArray(value.verification, "verification", {
    nonEmptyItems: true,
    minLength: mode === "report" ? 0 : 1,
  });

  if (value.model !== undefined) {
    if (!VALID_MODELS.has(value.model)) {
      throw new Error(`Set model to one of: ${[...VALID_MODELS].join(", ")}`);
    }
  }
  if (value.effort !== undefined) {
    if (!VALID_EFFORTS.has(value.effort)) {
      throw new Error(`Set effort to one of: ${[...VALID_EFFORTS].join(", ")}`);
    }
  }
  if (value.service_tier !== undefined) {
    if (!VALID_SERVICE_TIERS.has(value.service_tier)) {
      throw new Error(`Set service_tier to one of: ${[...VALID_SERVICE_TIERS].join(", ")}`);
    }
  }
  if (value.profile !== undefined) {
    requireString(value.profile, "profile", { nonEmpty: true });
  }
  if (value.timeout_sec !== undefined) {
    requirePositiveNumber(value.timeout_sec, "timeout_sec");
  }
  if (value.idle_timeout_sec !== undefined) {
    requirePositiveNumber(value.idle_timeout_sec, "idle_timeout_sec");
  }
  if (value.resume_session_id !== undefined) {
    requireString(value.resume_session_id, "resume_session_id", { nonEmpty: true });
  }
  if (value.allow_stale_reuse_reason !== undefined) {
    requireString(value.allow_stale_reuse_reason, "allow_stale_reuse_reason", { nonEmpty: true });
  }
  if (value.title !== undefined) {
    validateTitle(value.title);
  }

  const model = value.model ?? DEFAULT_MODEL;

  return {
    role: value.role,
    tier: value.tier,
    basis: value.basis,
    objective: value.objective,
    mode,
    files: value.files,
    interfaces: value.interfaces,
    constraints: value.constraints,
    verification: value.verification,
    model,
    effort: value.effort ?? DEFAULT_EFFORTS.get(model),
    service_tier: value.service_tier ?? null,
    profile: value.profile ?? null,
    timeout_sec: value.timeout_sec ?? null,
    idle_timeout_sec: value.idle_timeout_sec ?? DEFAULT_IDLE_TIMEOUT_SEC,
    resume_session_id: value.resume_session_id ?? null,
    allow_stale_reuse_reason: value.allow_stale_reuse_reason ?? null,
    title: value.title ?? null,
  };
}

function validateTitle(title) {
  const words = typeof title === "string" ? title.match(/[^\s\p{White_Space}]+/gu) : null;
  let rule;
  if (!words) rule = "must be a non-empty string";
  else if (/[\r\n\u2028\u2029]/u.test(title)) rule = "must fit on one line";
  else if (/\p{Nd}/u.test(title)) rule = "must contain no decimal digits";
  else if (/[\p{P}\p{S}]/u.test(title)) rule = "must contain no punctuation or symbols";
  else if (/[\p{sc=Han}\p{sc=Hiragana}\p{sc=Katakana}\p{sc=Hangul}]/u.test(title)) {
    if ([...words.join("")].length > 12) rule = "must contain at most 12 non-whitespace characters";
  } else if (words.length > 6) {
    rule = "must contain at most 6 words";
  }
  if (rule) throw new Error(`title ${rule}. Use a title like "Token renewal API", or omit title to use the spec slug.`);
}

function renderPrompt(spec) {
  const files = spec.files.map((file) => `- ${file}`).join("\n");
  const verification = spec.verification.join("\n");
  const sections = [
    "# Objective",
    spec.objective,
    "# Files",
    files,
    "# Interfaces",
    spec.interfaces,
    "# Constraints",
    spec.constraints,
    "# Verification",
    `\`\`\`bash\n${verification}\n\`\`\``,
  ];
  if (spec.verification.length > 0) {
    sections.push(
      "The runner runs these commands itself after you exit and records their exit codes and output in the receipt; that run is the receipt's evidence, and a non-zero exit is your failure. Before you exit, run once each listed command you have not seen pass since your last relevant edit; fix a failure inside your scope, and report under GAPS a failure that a reserved operation or the environment blocks.",
    );
  }
  return sections.join("\n\n");
}

function isSessionId(value) {
  return typeof value === "string" && value.trim() !== "";
}

const SESSION_EXTRACTORS = [
  (event) => event.thread_id,
  (event) => event.session_id,
  (event) => event.rollout_id,
  (event) => event.session?.session_id,
  (event) => event.session?.thread_id,
  (event) => event.msg?.session_id,
  (event) => event.msg?.thread_id,
  (event) => event.msg?.session?.session_id,
  (event) => event.msg?.session?.thread_id,
  (event) => event.msg?.payload?.session_id,
  (event) => event.msg?.payload?.thread_id,
  (event) => event.payload?.session_id,
  (event) => event.payload?.thread_id,
  (event) => event.payload?.session?.session_id,
  (event) => event.payload?.session?.thread_id,
];

function extractSessionId(event) {
  for (const extract of SESSION_EXTRACTORS) {
    const candidate = extract(event);
    if (isSessionId(candidate)) {
      return candidate;
    }
  }
  return null;
}

function createDeadlineTimer(delayMs, callback) {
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

function monitorProcess(child, onExit = () => {}) {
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
      forcedCleanup = true;
      diagnostic(`process ${child.pid ?? "unstarted"} cleanup deadline reached; exit observed: ${result.stopped}; closing pipes, later output will be discarded`);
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

async function captureProcess(command, args, options = {}, timeoutMs = null) {
  let child;
  try {
    child = spawn(command, args, { ...options, stdio: ["ignore", "pipe", "pipe"] });
  } catch (error) {
    return { code: null, stdout: "", stderr: "", error };
  }

  let stdout = "";
  let stderr = "";
  let timeoutError = null;
  const lifecycle = monitorProcess(child);
  const timer = timeoutMs === null ? null : setTimeout(() => {
    timeoutError = new Error(`${command} termination deadline reached`);
    lifecycle.stop();
    child.kill("SIGKILL");
  }, timeoutMs);
  child.stdout.setEncoding("utf8");
  child.stderr.setEncoding("utf8");
  child.stdout.on("data", (chunk) => { stdout += chunk; });
  child.stderr.on("data", (chunk) => { stderr += chunk; });
  const result = await lifecycle.done;
  clearTimeout(timer);
  return { code: result.code, stdout, stderr, error: timeoutError ?? result.spawnError };
}

// shell:true on Windows concatenates args without escaping, so quoting is manual.
function quoteForShell(argument) {
  return /[\s"^&|<>()%!]/u.test(argument) ? `"${argument.replace(/"/gu, '""')}"` : argument;
}

async function codexIsAvailable() {
  const result = await captureProcess("codex", ["--version"], { shell: IS_WINDOWS });
  return result.error === null;
}

async function killProcessTree(child) {
  if (!child.pid) {
    return;
  }

  if (process.platform === "win32") {
    const result = await captureProcess(
      "taskkill", ["/pid", String(child.pid), "/T", "/F"], {}, PROCESS_GRACE_MS,
    );
    if (result.error || result.code !== 0) {
      diagnostic(`taskkill failed: ${errorMessage(result.error ?? result.stderr.trim())}`);
    }
    return;
  }

  if (!signalProcessGroup(child, "SIGINT")) return;
  if (await processGroupExits(child.pid, INTERRUPT_GRACE_MS)) return;
  signalProcessGroup(child, "SIGKILL");
}

// Returns false when the process group is already gone.
function signalProcessGroup(child, signal) {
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

async function processGroupExits(pid, waitMs) {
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

function observeCodexEvents(child, state, onEvent) {
  const lines = createInterface({ input: child.stdout, crlfDelay: Infinity });
  lines.on("line", (line) => {
    let event;
    try {
      event = JSON.parse(line);
    } catch {
      return;
    }

    const observedAt = performance.now();
    state.maxIdleMs = Math.max(
      state.maxIdleMs ?? 0,
      Math.floor(observedAt - state.lastEventAt),
    );
    state.lastEventAt = observedAt;
    state.eventObserved = true;
    progress.events += 1;
    progress.lastEventAt = Date.now();
    onEvent();

    if (state.codexSessionId === null) {
      const sessionId = extractSessionId(event);
      if (sessionId !== null) {
        state.codexSessionId = sessionId;
        progress.sessionId = sessionId;
      }
    }
    if (event.type === "item.completed" && event.item?.type === "agent_message") {
      if (typeof event.item.text === "string") {
        state.codexFinalMessage = event.item.text;
      }
    }
    if (event.type === "turn.completed") {
      state.terminalEventAt = Date.now();
    }
  });
  return lines;
}

async function executeCodex(spec, cwd, promptContents) {
  const state = {
    codexSessionId: spec.resume_session_id,
    codexFinalMessage: null,
    laneFinishedAt: null,
    terminalEventAt: null,
    maxIdleMs: null,
    lastEventAt: null,
    eventObserved: false,
    resumed: spec.resume_session_id !== null,
  };
  // `codex exec resume` does not accept --profile, so it follows `exec` on both paths.
  const profileArgs = spec.profile === null ? [] : ["--profile", spec.profile];
  const args = spec.resume_session_id === null
    ? [
      "exec",
      ...profileArgs,
      "--json",
      "--model", spec.model,
      "-c", `model_reasoning_effort=${spec.effort}`,
      // workspace-write on Windows raises Win32 1312 (no logon session for the restricted token).
      "--sandbox", spec.mode === "report"
        ? "read-only"
        : IS_WINDOWS ? "danger-full-access" : "workspace-write",
      "--skip-git-repo-check",
      "--cd", cwd,
    ]
    : [
      "exec",
      ...profileArgs,
      ...(spec.mode === "report" ? ["--sandbox", "read-only"] : []),
      "resume",
      "--json",
      "--model", spec.model,
      "-c", `model_reasoning_effort=${spec.effort}`,
      "--skip-git-repo-check",
    ];
  if (spec.service_tier !== null) {
    args.push("-c", `service_tier=${spec.service_tier}`);
  }
  if (spec.resume_session_id !== null) {
    args.push(spec.resume_session_id, "-");
  }
  if (interruption.signal.aborted) {
    return { ...state, childExitCode: null, errorClass: "interrupted", endToCloseMs: null };
  }
  state.lastEventAt = performance.now();
  const child = spawn("codex", IS_WINDOWS ? args.map(quoteForShell) : args, {
    cwd,
    detached: process.platform !== "win32",
    shell: IS_WINDOWS,
    stdio: ["pipe", "pipe", "pipe"],
  });

  let failure = null;
  let exited = false;
  let termination = Promise.resolve();
  let clearIdleTimer = () => {};
  let clearSessionTimer = () => {};
  const lifecycle = monitorProcess(child, (exitedAt = null) => {
    state.laneFinishedAt = exitedAt;
    exited = true;
    clearWallTimer();
    clearIdleTimer();
    clearSessionTimer();
  });
  const failAndKill = (errorClass) => {
    if (failure !== null || exited) return;
    failure = errorClass;
    lifecycle.stop(process.platform === "win32"
      ? PROCESS_GRACE_MS
      : INTERRUPT_GRACE_MS + PROCESS_GRACE_MS);
    termination = killProcessTree(child);
  };
  const armIdleTimer = () => {
    if (failure !== null || exited) return;
    clearIdleTimer();
    clearIdleTimer = createDeadlineTimer(
      spec.idle_timeout_sec * 1_000,
      () => failAndKill("idle_timeout"),
    );
  };
  const onInterrupt = () => failAndKill("interrupted");
  interruption.signal.addEventListener("abort", onInterrupt, { once: true });
  const clearWallTimer = spec.timeout_sec === null
    ? () => {}
    : createDeadlineTimer(
      spec.timeout_sec * 1_000,
      () => failAndKill("timeout"),
    );
  if (state.resumed) {
    armIdleTimer();
  } else {
    clearSessionTimer = createDeadlineTimer(
      SESSION_TIMEOUT_MS,
      () => {
        if (!state.eventObserved) failAndKill("preparation_stalled");
      },
    );
  }

  const events = observeCodexEvents(child, state, () => {
    clearSessionTimer();
    armIdleTimer();
  });
  child.stderr.pipe(process.stderr);
  child.stdin.on("error", (error) => diagnostic(`codex stdin failed: ${errorMessage(error)}`));
  child.stdin.end(promptContents);

  const result = await lifecycle.done;
  events.close();
  child.stderr.unpipe(process.stderr);
  exited = true;
  interruption.signal.removeEventListener("abort", onInterrupt);
  clearWallTimer();
  clearIdleTimer();
  clearSessionTimer();
  const endToCloseMs = state.terminalEventAt === null || result.closedAt === null
    ? null
    : Math.max(0, result.closedAt - state.terminalEventAt);
  await termination;

  if (failure === null && (result.spawnError || result.code !== 0)) {
    failure = "codex_failed";
  } else if (failure === null && !state.eventObserved) {
    failure = "preparation_stalled";
  }

  return {
    ...state,
    childExitCode: result.code,
    failureReason: result.spawnError
      ? `The Codex CLI could not start (${errorMessage(result.spawnError)}).`
      : result.signal
        ? `The Codex CLI exited on signal ${result.signal}.`
        : result.code !== null && result.code !== 0
          ? `The Codex CLI exited with code ${result.code}.`
          : null,
    processStopped: result.stopped,
    processPid: child.pid,
    errorClass: failure,
    endToCloseMs,
  };
}

function parseChangedFiles(output) {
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

async function collectChangedFiles(cwd) {
  const result = await captureProcess("git", ["-C", cwd, "status", "--porcelain"]);
  if (result.error || result.code !== 0) {
    diagnostic(`git status unavailable: ${errorMessage(result.error ?? result.stderr.trim())}`);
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

function openVerificationLog(cwd, logPath) {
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

async function runVerificationCommand(command, cwd, logPath) {
  const log = openVerificationLog(cwd, logPath);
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

  const lifecycle = monitorProcess(child);
  child.stdout.setEncoding("utf8");
  child.stderr.setEncoding("utf8");
  child.stdout.on("data", record);
  child.stderr.on("data", record);
  const result = await lifecycle.done;
  if (result.spawnError) record(errorMessage(result.spawnError));
  return { command, exit_code: result.code ?? 1, output_tail: outputTail, output_log: await log.close() };
}

async function runVerification(commands, cwd, specHash) {
  const receiptDirectory = path.join(cwd, ".fable-advisor", "receipts");
  try {
    await mkdir(receiptDirectory, { recursive: true });
  } catch (error) {
    diagnostic(`could not create receipt directory ${receiptDirectory}: ${errorMessage(error)}`);
  }
  const results = [];
  for (const [index, command] of commands.entries()) {
    const logPath = `.fable-advisor/receipts/${specHash}.verification-${index + 1}.log`;
    results.push(await runVerificationCommand(command, cwd, logPath));
  }
  return results;
}

function initialState(startedAt) {
  return {
    specHash: null,
    mode: "implement",
    role: null,
    tier: null,
    basis: null,
    laneFinishedAt: null,
    cwd: process.cwd(),
    model: DEFAULT_MODEL,
    modelRequested: DEFAULT_MODEL,
    modelUsed: DEFAULT_MODEL,
    fallbackReason: null,
    effort: DEFAULT_EFFORTS.get(DEFAULT_MODEL),
    service_tier: null,
    profile: null,
    codexSessionId: null,
    resumedFrom: null,
    staleReuseReason: null,
    endToCloseMs: null,
    maxIdleMs: null,
    idleTimeoutSec: null,
    timeoutSec: null,
    childExitCode: null,
    startedAt,
    errorClass: null,
    reason: null,
    nextAction: null,
    dirtyBaseline: null,
    changedFiles: [],
    verification: [],
    codexFinalMessage: null,
  };
}

function receiptGuidance(state) {
  const resume = state.codexSessionId ? ` with resume_session_id=${state.codexSessionId}` : "";
  const reroute = "Delete the pending spec, tell the user, and re-route the contract unchanged to the next candidate in the cell, in the profile's lane order (SKILL.md \"Re-routing\"); this is not a capability failure.";
  // A rework ticket is a new pending file; the old one stays without a complete receipt and blocks the receipt gate.
  const clock = !resume
    ? `A clock cut the lane before it reported a session id, so it cannot resume. ${reroute}`
    : state.mode === "report"
      ? `A clock cut the read-only lane before it answered. Within the reuse window, delete the old pending spec and queue the same question${resume}.`
      : `A clock cut the lane and verification did not run. Within the reuse window, delete the old pending spec and queue a rework ticket${resume} so the lane finishes its own verification; do not hand-verify the working tree.`;
  switch (state.errorClass) {
    case "complete":
      return [null, null];
    case "spec_invalid":
      return [state.reason, state.nextAction ?? "Fix the spec as reason says and run the runner again; the pending spec stays."];
    case "codex_unavailable":
      return ["The Codex CLI is unavailable on PATH.", reroute];
    case "preparation_stalled":
      return [`The Codex CLI emitted no event before it exited or reached the ${SESSION_TIMEOUT_MS / 1_000}-second preparation cap.`, reroute];
    case "codex_failed":
      return [
        state.reason ?? "The Codex CLI ended without an exit code.",
        resume
          ? `Read the CLI failure in the runner's stderr; for an environment cause, fix it, delete the old pending spec and resume${resume} within the reuse window; otherwise count it as a failed attempt (SKILL.md "Escalation").`
          : reroute,
      ];
    case "idle_timeout": {
      const measured = state.maxIdleMs === null ? "" : ` Measured max_idle_ms: ${state.maxIdleMs}.`;
      return [`The Codex CLI emitted no events for ${state.idleTimeoutSec} seconds.${measured}`, clock];
    }
    case "timeout":
      return [`The Codex CLI reached the ${state.timeoutSec}-second time cap.`, clock];
    case "interrupted":
      return [
        "The runner received an interrupt.",
        `To correct the contract, delete the old pending spec and queue the corrected one${resume}; to abandon it, delete the pending spec and tell the user.`,
      ];
    case "verification_failed": {
      const failures = state.verification.flatMap(({ exit_code }, index) =>
        exit_code === 0 ? [] : [`command ${index + 1} exited with code ${exit_code}`]);
      return [
        `Verification failed: ${failures.join("; ")}.`,
        "Read each failing command's output_log and re-run only its failing cases; then delete the old pending spec and queue a rework ticket whose Objective is the defect, or a corrected contract for a contract gap.",
      ];
    }
    case "no_diff":
      return [
        "The spec's files array was non-empty, but the working tree had no changes.",
        "On an ordinary spec, investigate a silent no-op. On a rework ticket the defect may not reproduce: read the report, delete the pending spec and say so.",
      ];
    case "unexpected_diff":
      return [
        `The read-only lane left changes in: ${state.changedFiles.join(", ")}.`,
        "A read-only lane changed the working tree, which is a failure: inspect and revert its changes, then run this pending spec again, or delete it, tell the user and re-route.",
      ];
    case "empty_report":
      return ["The Codex CLI returned an empty report.", "The read-only lane returned no answer: run this pending spec again, or delete it, tell the user and re-route."];
    case "git_status_failed":
      return ["Git status failed while checking the working tree for changes.", "The runner could not tell what changed: check that --cwd is a git working tree and run the runner again."];
  }
}

function buildReceipt(state) {
  const exitStatus = state.childExitCode ?? null;
  const [reason, nextAction] = receiptGuidance(state);
  return {
    receipt_version: 1,
    mode: state.mode,
    role: state.role,
    tier: state.tier,
    basis: state.basis,
    lane_finished_at: state.laneFinishedAt,
    report: state.mode === "report" ? (state.codexFinalMessage ?? "") : null,
    spec_hash: state.specHash,
    cwd: state.cwd,
    producer: "codex",
    model: state.model,
    model_requested: state.modelRequested,
    model_used: state.modelUsed,
    fallback_reason: state.fallbackReason,
    effort: state.effort,
    service_tier: state.service_tier,
    profile: state.profile,
    codex_session_id: state.codexSessionId,
    resumed_from: state.resumedFrom,
    allow_stale_reuse_reason: state.staleReuseReason,
    end_to_close_ms: state.endToCloseMs,
    max_idle_ms: state.maxIdleMs,
    idle_timeout_sec: state.idleTimeoutSec,
    timeout_sec: state.timeoutSec,
    started_at: state.startedAt,
    finished_at: new Date().toISOString(),
    exit_status: exitStatus,
    error_class: state.errorClass,
    reason,
    next_action: state.processStopped === false
      ? `Exit of Codex CLI process (pid ${state.processPid}) was not observed; confirm and stop any surviving process before resuming or dispatching another writer. ${nextAction ?? ""}`
      : nextAction,
    dirty_baseline: state.dirtyBaseline,
    changed_files: state.changedFiles,
    verification: state.verification,
    codex_final_message: state.codexFinalMessage,
  };
}

async function emitReceipt(state) {
  const receipt = buildReceipt(state);
  const json = `${JSON.stringify(receipt, null, 2)}\n`;

  if (state.specHash !== null) {
    const receiptDirectory = path.join(state.cwd, ".fable-advisor", "receipts");
    const receiptPath = path.join(receiptDirectory, `${state.specHash}.json`);
    try {
      await mkdir(receiptDirectory, { recursive: true });
      await writeFile(receiptPath, json, "utf8");
    } catch (error) {
      diagnostic(`could not write receipt ${receiptPath}: ${errorMessage(error)}`);
    }
  }

  process.stdout.write(json);
  await recordReceipt(receipt);
  return receipt.error_class === "complete" ? 0 : 1;
}

async function recordReceipt(receipt) {
  try {
    const { appendEvent } = await import("./telemetry.mjs");
    const {
      spec_hash, cwd, codex_session_id, resumed_from, role, tier, basis, model_used,
      effort, mode, error_class, started_at, finished_at, changed_files, verification, report,
    } = receipt;
    const fields = {
      spec_hash, cwd, lane: "codex", lane_session_id: codex_session_id, resumed_from,
      role, tier, basis: typeof basis?.kind === "string" ? basis.kind : null,
      model_used, effort, mode, error_class, started_at, finished_at, changed_files,
      verification_passed: verification.length ? verification.every(({ exit_code }) => exit_code === 0) : null,
    };
    if (mode === "report" && role === "advisor") {
      fields.verdict = report.match(/\b(?:ACCEPT-WITH-REWORK|REJECT|ACCEPT)\b/)?.[0] ?? null;
      const markers = report.matchAll(/^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(?:\*\*|`|\[)?(blocking|suggestion)(?:\*\*|`|\]|[ \t]*:|[ \t]*$)/gim);
      fields.blocking_count = 0;
      fields.suggestion_count = 0;
      for (const [, marker] of markers) fields[`${marker.toLowerCase()}_count`] += 1;
    }
    await appendEvent("runner_receipt", fields);
  } catch {
    diagnostic("telemetry append failed");
  }
}

async function loadSpec(specPath, state) {
  let raw;
  try {
    raw = await readFile(specPath);
  } catch (error) {
    throw new Error(`Make the spec readable at ${specPath} or pass --spec with a readable file path (${errorMessage(error)})`);
  }
  state.specHash = createHash("sha256").update(raw).digest("hex");
  let value;
  try {
    value = JSON.parse(raw.toString("utf8"));
  } catch (error) {
    throw new Error(`Correct the JSON syntax in ${specPath} (${errorMessage(error)})`);
  }
  state.role = value?.role ?? null;
  state.tier = value?.tier ?? null;
  state.basis = value?.basis ?? null;
  const reuseReason = value?.allow_stale_reuse_reason;
  if (typeof reuseReason === "string" && reuseReason.trim()) state.staleReuseReason = reuseReason;
  return normalizeSpec(value);
}

async function latestLaneActivity(cwd, sessionId) {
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
      if (receipt?.codex_session_id !== sessionId || typeof receipt.lane_finished_at !== "string") continue;
      const finishedAt = Date.parse(receipt.lane_finished_at);
      if (Number.isFinite(finishedAt) && (latest === null || finishedAt > latest)) latest = finishedAt;
    } catch {
      // Unreadable or malformed receipts cannot establish session activity.
      continue;
    }
  }
  return latest;
}

async function rejectSpec(state, reason, nextAction = null) {
  state.errorClass = "spec_invalid";
  state.reason = reason;
  state.nextAction = nextAction;
  diagnostic(`invalid spec: ${reason}`);
  return emitReceipt(state);
}

async function writePromptFile(contents) {
  const suffix = randomBytes(16).toString("hex");
  const promptPath = path.join(tmpdir(), `codex-prompt-${process.pid}-${suffix}.md`);
  await writeFile(promptPath, contents, { encoding: "utf8", mode: 0o600, flag: "wx" });
  return promptPath;
}

async function removePromptFile(promptPath) {
  try {
    await unlink(promptPath);
  } catch (error) {
    diagnostic(`could not remove prompt file ${promptPath}: ${errorMessage(error)}`);
  }
}

function formatDuration(ms) {
  const seconds = Math.floor(ms / 1_000);
  return `${Math.floor(seconds / 60)}m${String(seconds % 60).padStart(2, "0")}s`;
}

async function claimMarker(markerPath, contents) {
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
      if (!BATCH_PID) return false;
      const raw = await file.readFile("utf8");
      let marker;
      try {
        marker = JSON.parse(raw);
      } catch (error) {
        if (error instanceof SyntaxError) return false;
        throw error;
      }
      if (marker?.runner !== "batch" || String(marker.pid) !== BATCH_PID) return false;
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
async function acquireRunningMarker(state, specPath) {
  const markerDirectory = path.join(state.cwd, ".fable-advisor", "running");
  const markerPath = path.join(markerDirectory, `${state.specHash}.json`);
  const startedMs = Date.now();
  const render = () => `${JSON.stringify({
    runner: "codex",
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
    if (!(await claimMarker(markerPath, render()))) {
      diagnostic(`another runner is running this spec (marker ${markerPath}); wait for that runner to exit instead of starting a second one`);
      return null;
    }
  } catch (error) {
    diagnostic(`could not write running marker ${markerPath}: ${errorMessage(error)}; the receipt gate will not see this run`);
    return async () => {};
  }

  let pendingWrite;
  const heartbeat = setInterval(() => {
    const lastEvent = progress.lastEventAt === null
      ? "none yet"
      : `${formatDuration(Date.now() - progress.lastEventAt)} ago`;
    diagnostic(`running ${formatDuration(Date.now() - startedMs)}; phase ${progress.phase}; ${progress.events} events; last event ${lastEvent}`);
    if (pendingWrite) return;
    pendingWrite = writeFile(markerPath, render(), "utf8").catch((error) => {
      diagnostic(`could not refresh running marker ${markerPath}: ${errorMessage(error)}`);
    }).finally(() => {
      pendingWrite = undefined;
    });
  }, HEARTBEAT_MS);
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

async function main() {
  const state = initialState(new Date().toISOString());
  const parsedArguments = parseArguments(process.argv.slice(2));
  if (parsedArguments.cwd !== undefined) {
    state.cwd = path.resolve(parsedArguments.cwd);
  }
  if (parsedArguments.error) {
    return rejectSpec(state, parsedArguments.error);
  }

  let spec;
  try {
    spec = await loadSpec(parsedArguments.specPath, state);
    state.mode = spec.mode;
    state.role = spec.role;
    state.tier = spec.tier;
    state.basis = spec.basis ?? null;
    state.model = spec.model;
    state.modelRequested = spec.model;
    state.modelUsed = spec.model;
    state.effort = spec.effort;
    state.service_tier = spec.service_tier;
    state.profile = spec.profile;
    state.codexSessionId = spec.resume_session_id;
    state.resumedFrom = spec.resume_session_id;
    state.idleTimeoutSec = spec.idle_timeout_sec;
    state.timeoutSec = spec.timeout_sec;
  } catch (error) {
    return rejectSpec(state, errorMessage(error), error?.nextAction ?? null);
  }

  let profile;
  try {
    profile = await readFile(ROUTING_PROFILE_PATH, "utf8");
  } catch (error) {
    return rejectSpec(state, `Make the routing profile readable at ${ROUTING_PROFILE_PATH} (${errorMessage(error)})`);
  }
  try {
    const tables = parseRoutingProfile(profile);
    const routeModel = ROUTE_MODELS.get(spec.model) ?? spec.model;
    const verdict = validateRoute(spec.role, spec.tier, `${routeModel}[${spec.effort}]`, spec.basis, tables);
    if (!verdict.valid) throw verdict.claudeLane ? claudeLaneError(verdict.message) : new Error(verdict.message);
  } catch (error) {
    return rejectSpec(state, `Routing profile ${ROUTING_PROFILE_PATH}: ${errorMessage(error)}`, error?.nextAction ?? null);
  }
  if (spec.resume_session_id !== null && spec.allow_stale_reuse_reason === null) {
    let windowMs;
    let latest;
    try {
      windowMs = parseCodexReuseWindow(profile);
      latest = await latestLaneActivity(state.cwd, spec.resume_session_id);
    } catch (error) {
      return rejectSpec(state, errorMessage(error));
    }
    if (latest === null || Date.now() - latest > windowMs) {
      const wholeHours = windowMs % 3_600_000 === 0;
      const units = windowMs / (wholeHours ? 3_600_000 : 60_000);
      const window = `${units} ${wholeHours ? "hour" : "minute"}${units === 1 ? "" : "s"}`;
      const activity = latest === null ? "No matching lane activity was found"
        : `Last lane activity was at ${new Date(latest).toISOString()}`;
      return rejectSpec(state,
        `${activity} for session ${spec.resume_session_id}; the Codex reuse window is ${window}, so omit resume_session_id or set allow_stale_reuse_reason to a non-empty note explaining the past-window reuse.`,
        'Omit resume_session_id and dispatch a fresh session at the same tier and dial, carrying the defect, the original contract, the prior report and the receipt; or set allow_stale_reuse_reason to the past-window note SKILL.md "Session reuse" requires.');
    }
  }

  progress.sessionId = spec.resume_session_id;
  const release = await acquireRunningMarker(state, parsedArguments.specPath);
  if (release === null) return 1;
  releaseRunningMarker = release;

  let preamble;
  const preamblePath = spec.mode === "report" ? REPORT_PREAMBLE_PATH : PREAMBLE_PATH;
  try {
    preamble = await readFile(preamblePath, "utf8");
  } catch (error) {
    diagnostic(`could not read lane preamble ${preamblePath}: ${errorMessage(error)}`);
    return 1;
  }

  if (!(await codexIsAvailable())) {
    diagnostic("codex is not available on PATH");
    state.errorClass = "codex_unavailable";
    return emitReceipt(state);
  }

  const baseline = await collectChangedFiles(state.cwd);
  state.dirtyBaseline = baseline.failed ? null : baseline.files.length > 0;

  let promptPath;
  try {
    const slug = path.basename(parsedArguments.specPath, ".json");
    const prompt = `[车道] ${spec.title ?? slug}\n\n${preamble}\n\n${renderPrompt(spec)}`;
    promptPath = await writePromptFile(prompt);
    const promptContents = await readFile(promptPath);
    progress.phase = "cli";
    const codexResult = await executeCodex(spec, state.cwd, promptContents);
    state.codexSessionId = codexResult.codexSessionId;
    state.codexFinalMessage = codexResult.codexFinalMessage;
    state.childExitCode = codexResult.childExitCode;
    state.laneFinishedAt = codexResult.laneFinishedAt ?? null;
    state.errorClass = codexResult.errorClass;
    state.reason = codexResult.failureReason ?? null;
    state.endToCloseMs = codexResult.endToCloseMs;
    state.maxIdleMs = codexResult.maxIdleMs;
    state.processStopped = codexResult.processStopped;
    state.processPid = codexResult.processPid;
  } catch (error) {
    diagnostic(`codex execution failed: ${errorMessage(error)}`);
    state.errorClass = "codex_failed";
    state.reason = `The Codex runner could not execute the CLI (${errorMessage(error)}).`;
  } finally {
    if (promptPath !== undefined) {
      await removePromptFile(promptPath);
    }
  }

  let changedFilesResult = await collectChangedFiles(state.cwd);
  state.changedFiles = changedFilesResult.files;
  if (interruption.signal.aborted) state.errorClass = "interrupted";
  if (state.errorClass !== "preparation_stalled"
    && state.errorClass !== "timeout"
    && state.errorClass !== "idle_timeout"
    && state.errorClass !== "interrupted") {
    progress.phase = "verifying";
    state.verification = await runVerification(spec.verification, state.cwd, state.specHash);
    if (spec.mode === "report" && spec.verification.length > 0) {
      changedFilesResult = await collectChangedFiles(state.cwd);
      state.changedFiles = changedFilesResult.files;
    }
    // shortcut: report mode skips unexpected_diff when the tree was dirty at start, and never raises git_status_failed; ceiling: a lane write on an already-dirty or non-git tree goes undetected (the read-only sandbox is the only guard); replace when: a report-mode lane writes under dirty_baseline true or when git is unavailable, or implement mode misreports because of pre-existing dirt twice.
    if (spec.mode === "report" && state.changedFiles.length > 0 && state.dirtyBaseline !== true) {
      state.errorClass = "unexpected_diff";
    }
    if (state.errorClass === null) {
      if (!state.verification.every((result) => result.exit_code === 0)) {
        state.errorClass = "verification_failed";
      } else if (changedFilesResult.failed && spec.mode !== "report") {
        state.errorClass = "git_status_failed";
      } else if (spec.mode === "report" && !(state.codexFinalMessage ?? "").trim()) {
        state.errorClass = "empty_report";
      } else if (spec.mode === "implement"
        && spec.files.length > 0 && state.changedFiles.length === 0) {
        state.errorClass = "no_diff";
      } else {
        state.errorClass = "complete";
      }
    }
  }

  const exitCode = await emitReceipt(state);
  if (state.errorClass === "complete") {
    const resolvedSpecPath = path.resolve(parsedArguments.specPath);
    const pendingDirectory = path.resolve(state.cwd, ".fable-advisor", "pending");
    const relativeSpecPath = path.relative(pendingDirectory, resolvedSpecPath);
    const isPendingSpec = relativeSpecPath !== ""
      && relativeSpecPath !== ".."
      && !relativeSpecPath.startsWith(`..${path.sep}`)
      && !path.isAbsolute(relativeSpecPath);
    if (isPendingSpec) {
      try {
        await unlink(resolvedSpecPath);
        diagnostic(`cleared pending spec ${resolvedSpecPath}`);
      } catch (error) {
        diagnostic(`could not clear pending spec ${resolvedSpecPath}: ${errorMessage(error)}`);
      }
    }
  }
  return exitCode;
}

const onInterrupt = () => interruption.abort();
process.on("SIGTERM", onInterrupt);
process.on("SIGINT", onInterrupt);
try {
  process.exitCode = await main();
} finally {
  await releaseRunningMarker();
  process.removeListener("SIGTERM", onInterrupt);
  process.removeListener("SIGINT", onInterrupt);
}

if (process.platform === "win32" && forcedCleanup) {
  // Windows can retain a pending stdin shutdown after its pipe is destroyed.
  // Flush the receipt and diagnostics after main finishes all file cleanup.
  await Promise.all([process.stdout, process.stderr].map((stream) => new Promise(
    (resolve, reject) => stream.write("", (error) => error ? reject(error) : resolve()),
  )));
  process.exit(process.exitCode);
}
