#!/usr/bin/env node

// Prompt-file fallback, environment filtering and failure cooldown policies follow agent-cast (MIT).
import { spawn } from "node:child_process";
import { constants } from "node:fs";
import { access, lstat, mkdtemp, readFile, realpath, rm, unlink, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { createInterface } from "node:readline";
import { parseAgyReuseWindow, parseRoutingProfile, validateRoute } from "./routing-profile.mjs";
import {
  acquireRunningMarker, COOLDOWN_MS, createDeadlineTimer, emitReceiptWithStatus, errorMessage,
  hashSpec, INTERRUPT_GRACE_MS, killProcessTree, latestLaneActivity, monitorProcess, PROCESS_GRACE_MS,
  readCooldown, recordCooldown, requirePositiveNumber, requireString, requireStringArray, takeBatchPid,
  validateTitle,
} from "./runner-common.mjs";

const WINDOWS = process.platform === "win32";
const DEFAULT_IDLE_SEC = 600;
const PROFILE = new URL("../skills/orchestration/routing-profile.md", import.meta.url);
const PREAMBLE = new URL("../skills/orchestration/lane-preamble-report.md", import.meta.url);
const SPEC_KEYS = new Set([
  "objective", "files", "interfaces", "constraints", "verification", "role", "mode", "tier", "basis",
  "model", "effort", "lane", "title", "idle_timeout_sec", "timeout_sec", "resume_session_id",
  "allow_stale_reuse_reason", "force",
]);
const EFFORT_SUFFIX = /-(low|medium|high|xhigh|max)$/;
const NOT_LOGGED_IN = /\b(?:not (?:(?:logged|signed) in|authenticated)|(?:login|sign[- ]in|authentication) (?:is )?required|(?:please|must) (?:log\s*in|sign\s*in|authenticate|be (?:logged|signed) in|run\s+[`'"]?agy\s+(?:auth\s+)?login)|no (?:active )?(?:login|authenticated session))\b/i;
const ACCOUNT_BLOCKED = /violation of Terms|PERMISSION_DENIED/;
const READ_TOOLS = new Set(["read_file", "list_dir", "grep_search", "find_by_name"]);
const WRITE_TOOLS = new Set(["write_file", "edit_file"]);
const interrupted = new AbortController();
const runtime = {
  runner: "agy", diagnostic, batchPid: null, heartbeatMs: 60_000, forcedCleanup: false, includeProducer: true,
};

function diagnostic(message) {
  process.stderr.write(`[run-agy] ${message}\n`);
}

function parseArguments(argv) {
  const options = {};
  for (let index = 0; index < argv.length; index += 1) {
    const option = argv[index];
    if (!["--spec", "--cwd", "--force"].includes(option) || Object.hasOwn(options, option)) {
      throw new Error(`Remove the unknown or repeated argument ${option}`);
    }
    if (option === "--force") {
      options[option] = true;
      continue;
    }
    const value = argv[++index];
    if (!value || value.startsWith("--")) throw new Error(`Pass a path after ${option}`);
    options[option] = value;
  }
  if (!options["--spec"]) throw new Error("Pass --spec <file> and optionally --cwd <repo> or --force");
  return { specPath: path.resolve(options["--spec"]), cwd: path.resolve(options["--cwd"] ?? "."), force: options["--force"] };
}

function normalizeSpec(spec) {
  if (!spec || typeof spec !== "object" || Array.isArray(spec)) throw new Error("Write the spec as a JSON object");
  const unknown = Object.keys(spec).filter((key) => !SPEC_KEYS.has(key));
  if (unknown.length) throw new Error(`Remove unknown spec keys: ${unknown.join(", ")}`);
  if (spec.role !== "advisor" || spec.mode !== "report") throw new Error("Set role to advisor and mode to report");
  requireString(spec.model, "model", { nonEmpty: true });
  const lane = spec.lane === undefined && spec.model.startsWith("gemini-") ? "agy" : spec.lane;
  if (lane !== "agy") throw new Error("Set lane to agy and use a Gemini model from the routing profile");
  requireString(spec.objective, "objective", { nonEmpty: true });
  requireStringArray(spec.files, "files");
  requireString(spec.interfaces, "interfaces");
  requireString(spec.constraints, "constraints");
  if (spec.verification !== undefined && (!Array.isArray(spec.verification) || spec.verification.length)) {
    throw new Error("Omit verification or set it to an empty array for the agy lane");
  }
  for (const key of ["idle_timeout_sec", "timeout_sec"]) {
    if (spec[key] !== undefined) requirePositiveNumber(spec[key], key);
  }
  for (const key of ["effort", "resume_session_id", "allow_stale_reuse_reason"]) {
    if (spec[key] !== undefined) requireString(spec[key], key, { nonEmpty: true });
  }
  if (spec.title !== undefined) validateTitle(spec.title);
  if (spec.force !== undefined && typeof spec.force !== "boolean") throw new Error("Set force to a boolean");
  const suffix = EFFORT_SUFFIX.exec(spec.model)?.[1];
  if (suffix && spec.effort !== undefined && spec.effort !== suffix) {
    throw new Error(`Set effort to ${suffix} to match the model suffix, or omit it`);
  }
  return { ...spec, effort: spec.effort ?? suffix, idle_timeout_sec: spec.idle_timeout_sec ?? DEFAULT_IDLE_SEC };
}

async function validateSpecRoute(spec, cwd) {
  const profile = await readFile(PROFILE, "utf8");
  const tables = parseRoutingProfile(profile);
  const dial = spec.effort ? `${spec.model}[${spec.effort}]` : spec.model;
  const forms = [dial];
  if (EFFORT_SUFFIX.test(spec.model)) {
    forms.push(`${spec.model.replace(EFFORT_SUFFIX, "")}[${spec.effort}]`, spec.model);
  }
  const cell = tables.claude_code.advisor[spec.tier];
  const routeDial = forms.find((form) => cell?.includes(form)) ?? dial;
  const route = validateRoute(spec.role, spec.tier, routeDial, spec.basis, tables, "agy");
  if (!route.valid) throw new Error(route.message);
  if (!spec.resume_session_id || spec.allow_stale_reuse_reason) return;
  const windowMs = parseAgyReuseWindow(profile);
  const latest = await latestLaneActivity(cwd, spec.resume_session_id, "agy_conversation_id");
  if (latest === null || Date.now() - latest > windowMs) {
    throw new Error(`No activity for conversation ${spec.resume_session_id} within the agy reuse window (${windowMs / 60_000} minutes). Omit resume_session_id or explain the stale reuse in allow_stale_reuse_reason.`);
  }
}

function childEnvironment() {
  const excluded = /^(?:CLAUDE|CODEX_|ANTIGRAVITY_)/i;
  const env = Object.fromEntries(Object.entries(process.env).filter(([name]) => !excluded.test(name) && name.toUpperCase() !== "FABLE_LANE_ACTIVE"));
  env.FABLE_LANE_ACTIVE = "1";
  if (WINDOWS) {
    for (const [name, value] of [["PYTHONUTF8", "1"], ["PYTHONIOENCODING", "utf-8"]]) {
      if (!Object.keys(env).some((key) => key.toUpperCase() === name)) env[name] = value;
    }
  }
  return env;
}

async function findAgy(env) {
  const searchPath = Object.entries(env).find(([key]) => WINDOWS ? key.toUpperCase() === "PATH" : key === "PATH")?.[1];
  const pathExt = Object.entries(env).find(([key]) => key.toUpperCase() === "PATHEXT")?.[1];
  const extensions = WINDOWS ? (pathExt ?? ".COM;.EXE;.BAT;.CMD").split(";").filter(Boolean) : [""];
  for (const directory of searchPath?.split(path.delimiter) ?? []) {
    for (const extension of extensions) {
      const candidate = path.resolve(directory.replace(/^"(.*)"$/, "$1"), `agy${extension}`);
      try {
        await access(candidate, WINDOWS ? constants.F_OK : constants.X_OK);
        if ((await lstat(await realpath(candidate))).isFile()) return candidate;
      } catch (error) {
        if (!["ENOENT", "EACCES", "EPERM", "ENOTDIR"].includes(error.code)) throw error;
      }
    }
  }
  throw new Error("Cannot find an executable agy on PATH");
}

function renderPrompt(preamble, spec, slug, cwd) {
  return `[车道] ${spec.title ?? slug}\n\n${preamble}\n\nThis run uses the workspace at ${cwd}. Read only. Do not create, modify, or delete files, or run commands that write to disk.\n\n# Objective\n\n${spec.objective}\n\n# Files\n\n${spec.files.map((file) => `- ${file}`).join("\n")}\n\n# Interfaces\n\n${spec.interfaces}\n\n# Constraints\n\n${spec.constraints}\n\n# Verification\n\nNo commands are authorized for verification.`;
}

async function promptArgument(prompt, shim, makeTemporary) {
  if (Buffer.byteLength(prompt, "utf8") <= (WINDOWS ? 20_000 : 100_000) && !(shim && /[\r\n&|<>^%"]/.test(prompt))) {
    return prompt;
  }
  const file = path.join(await makeTemporary("prompt"), "prompt.md");
  await writeFile(file, prompt, { mode: 0o600, encoding: "utf8" });
  return `Read the UTF-8 task prompt at ${file} and follow its instructions.`;
}

function cliArgs(spec, prompt) {
  const args = ["--model", spec.model];
  if (spec.effort && !EFFORT_SUFFIX.test(spec.model)) args.push("--effort", spec.effort);
  const seconds = (spec.timeout_sec ?? 0).toLocaleString("en-US", { useGrouping: false, maximumFractionDigits: 20 });
  args.push("--output-format", "stream-json", "--print-timeout", `${seconds}s`);
  if (spec.resume_session_id) args.push("--conversation", spec.resume_session_id);
  args.push(`-p=${prompt}`);
  return args;
}

function startAgy(executable, args, cwd, env, shim) {
  const options = { cwd, env, detached: !WINDOWS, stdio: ["ignore", "pipe", "pipe"] };
  if (!shim) return spawn(executable, args, options);
  // cmd expands percent expressions even inside quotes. The shim receives a short, single-line prompt.
  if ([executable, ...args].some((arg) => /[%"\r\n\0]/.test(arg))) {
    throw new Error("Use an agy executable and arguments that the Windows command shim can quote safely");
  }
  const command = [executable, ...args].map((arg) => `"${arg}"`).join(" ");
  return spawn(process.env.ComSpec ?? "cmd.exe", ["/d", "/v:off", "/s", "/c", `"${command}"`], {
    ...options, windowsVerbatimArguments: true,
  });
}

function recordTool(step, receipt, observations, seenTools) {
  if (step?.step_type !== "tool") return;
  const tool = step.tool_name;
  if (typeof tool !== "string" || READ_TOOLS.has(tool)) return;
  // ACTIVE and DONE describe the same call. Record it on the first update.
  if (Number.isInteger(step.step_index)) {
    const key = JSON.stringify([step.conversation_id, step.step_index]);
    if (seenTools.has(key)) return;
    seenTools.add(key);
  }
  const parameters = step.tool_info?.parameters;
  if (WRITE_TOOLS.has(tool)) {
    const target = parameters?.Path;
    observations.write ??= `${tool} targeted ${typeof target === "string" && target ? target : "an unspecified path"}`;
  } else if (tool === "run_command") {
    const command = parameters?.CommandLine;
    if (typeof command === "string" && !receipt.commands.includes(command)) receipt.commands.push(command);
  } else if (!receipt.unknown_tools.includes(tool)) {
    receipt.unknown_tools.push(tool);
  }
}

function observeOutput(child, receipt, progress, onActivity, onHardFailure) {
  const observed = { blocked: false, login: false, write: null, failedStatus: null };
  const seenTools = new Set();
  let stderrTail = "";
  const classify = (message) => {
    observed.blocked ||= ACCOUNT_BLOCKED.test(message);
    observed.login ||= NOT_LOGGED_IN.test(message);
    if (observed.blocked || observed.login) onHardFailure();
  };
  child.stderr.setEncoding("utf8");
  child.stderr.on("data", (chunk) => {
    classify(stderrTail + chunk);
    stderrTail = (stderrTail + chunk).slice(-256);
  });
  const lines = createInterface({ input: child.stdout, crlfDelay: Infinity });
  lines.on("line", (line) => {
    let event;
    try {
      event = JSON.parse(line);
    } catch (error) {
      classify(line);
      if (line.trim()) observed.malformed ??= errorMessage(error);
      return;
    }
    const type = event?.event;
    if (type === "error") {
      classify(line);
    } else if (type === "init" && typeof event.conversation_id === "string" && event.conversation_id.trim()) {
      progress.sessionId = receipt.agy_conversation_id = event.conversation_id;
      progress.refreshMarker?.();
    } else if (type === "step_update") {
      recordTool(event.step_update, receipt, observed, seenTools);
    } else if (type === "result") {
      const { response: report, status } = event.result ?? {};
      if (typeof report === "string") receipt.report = report;
      if (status !== "SUCCESS") observed.failedStatus ??= JSON.stringify(status) ?? "missing";
    }
    if (["init", "step_update", "result"].includes(type)) onActivity();
  });
  return { observed, lines };
}

async function executeAgy(child, spec, receipt, progress) {
  let cancelIdle = () => {};
  let terminating;
  let stopReason;
  const lifecycle = monitorProcess(runtime, child, (at) => {
    if (at) receipt.lane_finished_at = at;
    cancelIdle();
    cancelTotal();
  });
  const stop = (reason) => {
    if (terminating) return;
    stopReason = reason;
    lifecycle.stop(INTERRUPT_GRACE_MS + PROCESS_GRACE_MS);
    terminating = killProcessTree(runtime, child);
  };
  const onInterrupt = () => stop("interrupted");
  const onIdle = () => stop("idle");
  const cancelTotal = spec.timeout_sec === undefined ? () => {}
    : createDeadlineTimer(spec.timeout_sec * 1_000, () => stop("total"));
  const onActivity = () => {
    progress.events += 1;
    progress.lastEventAt = Date.now();
    cancelIdle();
    cancelIdle = createDeadlineTimer(spec.idle_timeout_sec * 1_000, onIdle);
  };
  cancelIdle = createDeadlineTimer(spec.idle_timeout_sec * 1_000, onIdle);
  const { observed, lines } = observeOutput(child, receipt, progress, onActivity, () => stop("account"));
  interrupted.signal.addEventListener("abort", onInterrupt, { once: true });
  if (interrupted.signal.aborted) onInterrupt();
  try {
    const result = await lifecycle.done;
    await terminating;
    receipt.exit_status = result.code;
    const failure = classifyResult(result, observed, stopReason, receipt.report);
    return { ...failure, started: Boolean(child.pid) };
  } finally {
    lines.close();
    cancelIdle();
    cancelTotal();
    interrupted.signal.removeEventListener("abort", onInterrupt);
  }
}

function classifyResult(result, observed, stopReason, report) {
  if (observed.blocked || observed.login) {
    const kind = observed.blocked ? "account_blocked" : "not_logged_in";
    const reason = observed.write ? `${GUIDANCE[kind][0]} ${observed.write}` : undefined;
    return { kind, reason };
  }
  if (observed.write) return { kind: "unexpected_diff", reason: observed.write };
  if (stopReason === "interrupted") return { kind: "interrupted" };
  if (stopReason) return { kind: "idle_timeout", reason: stopReason === "total" ? "agy exceeded timeout_sec." : undefined };
  if (result.spawnError) return { kind: "agy_unavailable", reason: errorMessage(result.spawnError) };
  if (observed.failedStatus !== null) {
    return { kind: "agy_failed", reason: `agy returned result status ${observed.failedStatus}.` };
  }
  if (result.code !== 0 || runtime.forcedCleanup) {
    return { kind: "agy_failed", reason: `agy exited ${result.signal ?? `with status ${result.code}`} or did not finish its output stream.` };
  }
  return report.trim() ? { kind: "complete" } : { kind: "empty_report", reason: observed.malformed ? "agy produced no report in its stream-json output." : undefined };
}

const GUIDANCE = {
  complete: ["The agy report is complete.", null],
  spec_invalid: ["The agy spec is invalid.", "Correct the spec or CLI arguments and run the corrected contract."],
  unexpected_diff: ["The read-only run detected a write.", "Run git status and git diff to inspect the workspace. Tell the user about the detected write."],
  empty_report: ["agy returned no report.", "Check that agy emits a result with a report before running again."],
  idle_timeout: ["agy exceeded idle_timeout_sec without a stream event.", "Check for a stalled agy run or adjust the relevant timeout before running again."],
  interrupted: ["The agy run was interrupted.", "Check the last report and workspace before explicitly resuming or starting a new run."],
  git_status_failed: ["The runner could not prepare the workspace or task prompt.", "Fix the reported path or file access error before running again."],
  agy_unavailable: ["The runner could not start agy.", "Install or repair the agy executable on PATH and check that it can start."],
  agy_failed: ["agy did not finish successfully.", "Check the agy exit status and local diagnostics before running again."],
  account_blocked: ["agy reported an account restriction.", "Do not retry or switch candidates. Tell the user immediately and delete the pending spec."],
  not_logged_in: ["agy requires the user to sign in.", "Do not retry. Tell the user to sign in to agy and delete the pending spec."],
  cooldown: ["The agy lane is in its failure cooldown.", "Wait for cooldown to end or explicitly pass --force or set force to true in the spec."],
};

async function finish(receipt, kind, detail, options) {
  const [reason, nextAction] = GUIDANCE[kind];
  Object.assign(receipt, { error_class: kind, reason: detail ?? reason, next_action: nextAction, finished_at: new Date().toISOString() });
  const { exitCode, written } = await emitReceiptWithStatus(runtime, receipt, receipt.agy_conversation_id);
  if (kind !== "complete") return exitCode;
  if (!written) {
    diagnostic("Retaining the pending spec because the receipt could not be written.");
    return 1;
  }
  await clearPending(options, receipt);
  return exitCode;
}

function initializeReceipt() {
  return {
    receipt_version: 1, producer: "agy", lane: "agy", cwd: process.cwd(), spec_hash: null,
    mode: null, role: null, tier: null, basis: null, model: null, model_used: null, effort: null,
    agy_conversation_id: null, resumed_from: null, allow_stale_reuse_reason: null, lane_finished_at: null,
    report: "", idle_timeout_sec: DEFAULT_IDLE_SEC, timeout_sec: null, started_at: new Date().toISOString(),
    finished_at: null, exit_status: null, error_class: null, reason: null, next_action: null,
    commands: [], unknown_tools: [], changed_files: [], verification: [],
  };
}

async function prepareSpec(options, receipt) {
  receipt.cwd = options.cwd;
  const raw = await readFile(options.specPath);
  receipt.spec_hash = hashSpec(raw);
  const spec = normalizeSpec(JSON.parse(raw.toString("utf8")));
  for (const key of ["mode", "role", "tier", "basis", "model", "effort", "idle_timeout_sec", "timeout_sec", "allow_stale_reuse_reason"]) {
    receipt[key] = spec[key] ?? null;
  }
  receipt.model_used = spec.model;
  receipt.resumed_from = spec.resume_session_id ?? null;
  await validateSpecRoute(spec, receipt.cwd);
  return spec;
}

async function runWorkspace(options, spec, receipt, progress, executable, env) {
  const directories = [];
  const makeTemporary = async (name) => {
    const directory = await mkdtemp(path.join(tmpdir(), `fable-agy-${name}-`));
    directories.push(directory);
    const canonical = await realpath(directory);
    directories[directories.length - 1] = canonical;
    return canonical;
  };
  try {
    const cwd = await realpath(receipt.cwd);
    const preamble = await readFile(PREAMBLE, "utf8");
    const prompt = renderPrompt(preamble, spec, path.basename(options.specPath, ".json"), cwd);
    const shim = WINDOWS && /\.(?:cmd|bat)$/i.test(executable);
    const args = cliArgs(spec, await promptArgument(prompt, shim, makeTemporary));
    if (interrupted.signal.aborted) return { kind: "interrupted" };
    progress.phase = "cli";
    try {
      return await executeAgy(startAgy(executable, args, cwd, env, shim), spec, receipt, progress);
    } catch (error) {
      return { kind: "agy_unavailable", reason: errorMessage(error) };
    }
  } catch (error) {
    return { kind: "git_status_failed", reason: errorMessage(error) };
  } finally {
    for (const directory of directories) {
      try {
        await rm(directory, { recursive: true, force: true, maxRetries: 3 });
      } catch (error) {
        diagnostic(`Could not remove temporary directory ${directory}: ${errorMessage(error)}`);
      }
    }
  }
}

async function clearPending(options, receipt) {
  const directory = path.join(receipt.cwd, ".fable-advisor", "pending");
  if (path.dirname(options.specPath) !== directory) return;
  try {
    if (hashSpec(await readFile(options.specPath)) === receipt.spec_hash) await unlink(options.specPath);
  } catch (error) {
    diagnostic(`Could not clear pending spec: ${errorMessage(error)}`);
  }
}

async function main() {
  const receipt = initializeReceipt();
  let options;
  let spec;
  try {
    options = parseArguments(process.argv.slice(2));
    spec = await prepareSpec(options, receipt);
  } catch (error) {
    return finish(receipt, "spec_invalid", errorMessage(error));
  }
  const progress = { phase: "preparing", events: 0, lastEventAt: null, sessionId: receipt.resumed_from };
  const markerRuntime = { ...runtime, onMarkerReady: (refresh) => { progress.refreshMarker = refresh; } };
  const release = await acquireRunningMarker(markerRuntime, { cwd: receipt.cwd, specHash: receipt.spec_hash, startedAt: receipt.started_at }, options.specPath, progress);
  if (!release) return 1;
  try {
    if (interrupted.signal.aborted) return await finish(receipt, "interrupted");
    if (!options.force && !spec.force) {
      let cooldown;
      try {
        cooldown = await readCooldown("agy");
      } catch (error) {
        return await finish(receipt, "cooldown", `Cannot read cooldown records: ${errorMessage(error)}`);
      }
      if (cooldown) {
        const until = new Date(Date.parse(cooldown.failed_at) + COOLDOWN_MS).toISOString();
        return await finish(receipt, "cooldown", `agy is in cooldown until ${until} after ${cooldown.error_class}.`);
      }
    }
    const env = childEnvironment();
    let executable;
    try {
      executable = await findAgy(env);
    } catch (error) {
      return await finish(receipt, "agy_unavailable", errorMessage(error));
    }
    const outcome = await runWorkspace(options, spec, receipt, progress, executable, env);
    const keep = ["account_blocked", "not_logged_in", "unexpected_diff"].includes(outcome.kind);
    const kind = interrupted.signal.aborted && !keep ? "interrupted" : outcome.kind;
    if (outcome.started && !["complete", "interrupted"].includes(kind)) {
      try {
        await recordCooldown("agy", kind);
      } catch (error) {
        diagnostic(`Could not record the agy failure cooldown: ${errorMessage(error)}`);
      }
    }
    return await finish(receipt, kind, kind === outcome.kind ? outcome.reason : undefined, options);
  } finally {
    await release();
  }
}

if (process.env.FABLE_LANE_ACTIVE === "1") {
  diagnostic("Refusing to start agy inside another active lane (FABLE_LANE_ACTIVE=1)");
  process.exitCode = 1;
} else {
  runtime.batchPid = takeBatchPid();
  const stop = () => interrupted.abort();
  process.on("SIGINT", stop);
  process.on("SIGTERM", stop);
  try {
    process.exitCode = await main();
  } finally {
    process.off("SIGINT", stop);
    process.off("SIGTERM", stop);
  }
}
