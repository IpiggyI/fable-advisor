#!/usr/bin/env node

import { spawn } from "node:child_process";
import { readFile, unlink } from "node:fs/promises";
import { performance } from "node:perf_hooks";
import path from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";
import { defaultEffort, isSeries, resolveSeries } from "./codex-models.mjs";
import {
  acquireRunningMarker, captureProcess, checkLaneValue, collectChangedFiles, createDeadlineTimer, emitReceipt,
  compareFileDigests, COOLDOWN_MS, digestFiles, errorMessage, hashSpec, INTERRUPT_GRACE_MS, killProcessTree, monitorProcess, normalizeContract,
  PROCESS_GRACE_MS, requirePositiveNumber, requireString, runVerification, validateTitle,
} from "./runner-common.mjs";

const DEFAULT_MODEL = "astra";
const DEFAULT_IDLE_TIMEOUT_SEC = 600;
const interruption = new AbortController();
const SESSION_TIMEOUT_MS = 30_000;
const CATALOG_TIMEOUT_MS = 30_000;
const HEARTBEAT_MS = 60_000;
const runtime = {
  runner: "codex", diagnostic, heartbeatMs: HEARTBEAT_MS, forcedCleanup: false,
};
const progress = { phase: "preparing", events: 0, lastEventAt: null, sessionId: null };
let releaseRunningMarker = async () => {};
const IS_WINDOWS = process.platform === "win32";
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
  "title",
]);

function diagnostic(message) {
  process.stderr.write(`[run-codex] ${message}\n`);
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
  normalizeContract(value, mode, diagnostic);
  checkLaneValue("model", value.model, { has: (model) => defaultEffort(model) !== null }, diagnostic);
  checkLaneValue("effort", value.effort, VALID_EFFORTS, diagnostic);
  checkLaneValue("service_tier", value.service_tier, VALID_SERVICE_TIERS, diagnostic);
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

  const model = value.model ?? DEFAULT_MODEL;
  if (value.resume_session_id !== undefined && isSeries(model)) {
    throw new Error("Set model to the full model id the session ran with; a series name or a missing model cannot continue a session");
  }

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
    effort: value.effort ?? defaultEffort(model),
    service_tier: value.service_tier ?? null,
    profile: value.profile ?? null,
    timeout_sec: value.timeout_sec ?? null,
    idle_timeout_sec: value.idle_timeout_sec ?? DEFAULT_IDLE_TIMEOUT_SEC,
    resume_session_id: value.resume_session_id ?? null,
    title: value.title,
  };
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
      "The runner reruns these commands after you exit; that run is the receipt's evidence, and a non-zero exit is your failure.",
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

// shell:true on Windows concatenates args without escaping, so quoting is manual.
function quoteForShell(argument) {
  return /[\s"^&|<>()%!]/u.test(argument) ? `"${argument.replace(/"/gu, '""')}"` : argument;
}

async function codexIsAvailable() {
  const result = await captureProcess(runtime, "codex", ["--version"], { shell: IS_WINDOWS });
  // Through the Windows shell a missing codex shows only as a non-zero exit.
  return result.error === null && result.code === 0;
}

async function resolveModel(spec, cwd) {
  if (spec.profile !== null) {
    throw new Error(`Codex cannot list the models of a profile, so the ${spec.model} series cannot be resolved with profile ${spec.profile}.`);
  }
  const result = await captureProcess(runtime, "codex", ["debug", "models"], {
    cwd, shell: IS_WINDOWS, signal: interruption.signal,
  }, CATALOG_TIMEOUT_MS);
  const unread = "Cannot read the Codex model catalog, so the available models are unknown";
  if (result.error || result.code !== 0) {
    const detail = result.error ? errorMessage(result.error) : `exit code ${result.code}: ${result.stderr.trim().slice(-300)}`;
    throw new Error(`${unread}: \`codex debug models\` did not succeed within ${CATALOG_TIMEOUT_MS / 1_000} seconds (${detail}).`);
  }
  let catalog;
  try {
    catalog = JSON.parse(result.stdout);
  } catch (error) {
    throw new Error(`${unread}: \`codex debug models\` did not print JSON (${errorMessage(error)}).`);
  }
  return resolveSeries(catalog, spec.model, spec.effort);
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
    progress.lastEventAt = observedAt;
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
      state.terminalEventAt = performance.now();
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
      "--skip-git-repo-check",
    ];
  if (spec.effort !== null) args.push("--effort", spec.effort);
  if (spec.service_tier !== null) {
    args.push("-c", `service_tier=${spec.service_tier}`);
  }
  // The contract alone governs the lane, so the Codex Advisor plugin is off for this run.
  args.push("-c", "plugins.codex-advisor@codex-advisor.enabled=false");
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
  const lifecycle = monitorProcess(runtime, child, (exitedAt = null) => {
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
    termination = killProcessTree(runtime, child);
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
    : Math.round(result.closedAt - state.terminalEventAt);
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

function initialState(startedAt) {
  return {
    specHash: null,
    mode: "implement",
    role: null,
    tier: null,
    basis: null,
    laneFinishedAt: null,
    cwd: process.cwd(),
    model: null,
    modelRequested: DEFAULT_MODEL,
    modelUsed: null,
    fallbackReason: null,
    effort: defaultEffort(DEFAULT_MODEL),
    service_tier: null,
    profile: null,
    codexSessionId: null,
    resumedFrom: null,
    endToCloseMs: null,
    maxIdleMs: null,
    idleTimeoutSec: null,
    timeoutSec: null,
    childExitCode: null,
    startedAt,
    errorClass: null,
    reason: null,
    dirtyBaseline: null,
    changedFiles: [],
    verification: [],
    codexFinalMessage: null,
  };
}

function receiptGuidance(state) {
  const report = state.mode === "report";
  const resume = state.codexSessionId
    ? ` with \`--resume ${state.codexSessionId}\` if that session has been idle for under an hour, or in a fresh session without it`
    : "";
  const giveUser = "give the user the problem";
  const otherReader = `follow the replacement line that dispatch.mjs prints; if there is none, ${giveUser}`;
  const named = "if the user named this lane or model, stop and ask instead";
  const reroute = `Delete the pending spec, tell the user, and ${report ? otherReader : "dispatch the same contract to `fable-advisor:worker`"}; ${named}.`;
  // dispatch.mjs records the cooldown for codex_failed and idle_timeout.
  const cooldown = ` This failure started a ${COOLDOWN_MS / 1_000}-second cooldown: wait until it ends, or add \`--force\`.`;
  const clock = !resume
    ? `A clock cut the lane before it reported a session id, so it cannot resume. ${report ? `Delete the pending spec and ${giveUser}; ${named}.` : reroute}`
    : report
      ? `A clock cut the read-only lane before it answered. Delete the pending spec, then dispatch the same question again${resume}.`
      : `A clock cut the lane and verification did not run. Delete the pending spec, then dispatch the same contract again${resume}, so that the lane finishes its own verification; do not hand-verify the working tree.`;
  switch (state.errorClass) {
    case "complete":
      return [null, null];
    case "spec_invalid":
      return [state.reason, "Correct the dispatch option that the reason names, delete the pending spec, then dispatch again."];
    case "codex_unavailable":
      return ["The Codex CLI is unavailable on PATH.", reroute];
    case "model_unresolved":
      return [
        state.reason,
        `Delete the pending spec, tell the user, and dispatch the same contract again with a full model id in \`--model\` and effort ${state.effort} in \`--effort\`, or with an effort the model supports; ${named}.`,
      ];
    case "preparation_stalled":
      return [`The Codex CLI emitted no event before it exited or reached the ${SESSION_TIMEOUT_MS / 1_000}-second preparation cap.`, reroute];
    case "codex_failed":
      return [
        state.reason ?? "The Codex CLI ended without an exit code.",
        resume
          ? `${report ? "Follow the replacement line that dispatch.mjs prints. If there is none, read" : "Read"} the CLI failure in the runner's stderr. For an environment cause, fix it, delete the pending spec, then dispatch the same contract again${resume}. For any other cause, delete the pending spec${report ? "" : ", tell the user,"} and ${report ? giveUser : `dispatch the same contract in a fresh session with \`--tier crux\`, or ${giveUser} when this run was already crux`}.${cooldown}`
          : reroute,
      ];
    case "idle_timeout": {
      const measured = state.maxIdleMs === null ? "" : ` Measured max_idle_ms: ${state.maxIdleMs}.`;
      return [`The Codex CLI emitted no events for ${state.idleTimeoutSec} seconds.${measured}`, resume ? clock + cooldown : clock];
    }
    case "timeout":
      return [`The Codex CLI reached the ${state.timeoutSec}-second time cap.`, clock];
    case "interrupted":
      return [
        "The runner received an interrupt.",
        `To correct the contract, delete the pending spec, then dispatch the corrected one${resume}; to abandon it, delete the pending spec and tell the user.`,
      ];
    case "verification_failed": {
      const failures = state.verification.flatMap(({ exit_code }, index) =>
        exit_code === 0 ? [] : [`command ${index + 1} exited with code ${exit_code}`]);
      return [
        `Verification failed: ${failures.join("; ")}.`,
        `Read the failing command's output_log, a path under \`--cwd\` that verification in the receipt gives. Then delete the pending spec and dispatch a rework contract whose objective is the defect${resume && `,${resume}`}. For a contract gap, dispatch a corrected contract instead.`,
      ];
    }
    case "no_diff":
      return [
        "No file listed in the spec changed.",
        "Read GAPS in the report first. If the run stopped on a wrong fact, delete the pending spec and dispatch a corrected contract. If the defect did not reproduce, delete the pending spec and tell the user. Otherwise check that `--files` names the right files, delete the pending spec, then dispatch again.",
      ];
    case "unexpected_diff":
      return [
        `The read-only lane left changes in: ${state.changedFiles.join(", ")}.`,
        `A read-only lane changed the working tree, which is a failure: inspect and revert its changes and delete the pending spec. Then dispatch the same contract again, or ${giveUser}.`,
      ];
    case "empty_report":
      return ["The Codex CLI returned an empty report.", `The read-only lane returned no answer: delete the pending spec, then dispatch the same contract again, or ${giveUser}.`];
    case "git_status_failed":
      return [state.reason, "Check that every `--files` path stays inside `--cwd` and is readable, delete the pending spec, then dispatch again."];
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

function emitCodexReceipt(state) {
  return emitReceipt(runtime, buildReceipt(state));
}

async function loadSpec(specPath, state) {
  let raw;
  try {
    raw = await readFile(specPath);
  } catch (error) {
    throw new Error(`Make the spec readable at ${specPath} or pass --spec with a readable file path (${errorMessage(error)})`);
  }
  state.specHash = hashSpec(raw);
  let value;
  try {
    value = JSON.parse(raw.toString("utf8"));
  } catch (error) {
    throw new Error(`Correct the JSON syntax in ${specPath} (${errorMessage(error)})`);
  }
  state.role = value?.role ?? null;
  state.tier = value?.tier ?? null;
  state.basis = value?.basis ?? null;
  if (value?.mode === "implement" || value?.mode === "report") state.mode = value.mode;
  return normalizeSpec(value);
}

async function rejectSpec(state, reason) {
  state.errorClass = "spec_invalid";
  state.reason = reason;
  diagnostic(`invalid spec: ${reason}`);
  return emitCodexReceipt(state);
}

function digestFailure(state, error) {
  state.errorClass = "git_status_failed";
  state.reason = errorMessage(error);
  return emitCodexReceipt(state);
}

async function main() {
  if (process.argv[2] === "--help") {
    console.log("Usage: node run-codex.mjs --spec <file> [--cwd <directory>]\n       node run-codex.mjs --help");
    return 0;
  }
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
    state.modelRequested = spec.model;
    if (!isSeries(spec.model)) state.model = state.modelUsed = spec.model;
    state.effort = spec.effort;
    state.service_tier = spec.service_tier;
    state.profile = spec.profile;
    state.codexSessionId = spec.resume_session_id;
    state.resumedFrom = spec.resume_session_id;
    state.idleTimeoutSec = spec.idle_timeout_sec;
    state.timeoutSec = spec.timeout_sec;
  } catch (error) {
    return rejectSpec(state, errorMessage(error));
  }

  progress.sessionId = spec.resume_session_id;
  const release = await acquireRunningMarker(runtime, state, parsedArguments.specPath, progress);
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
    return emitCodexReceipt(state);
  }

  if (isSeries(spec.model)) {
    try {
      spec.model = await resolveModel(spec, state.cwd);
      state.model = state.modelUsed = spec.model;
    } catch (error) {
      state.errorClass = "model_unresolved";
      state.reason = errorMessage(error);
    }
    if (interruption.signal.aborted) state.errorClass = "interrupted";
    if (state.errorClass !== null) {
      if (state.reason) diagnostic(state.reason);
      return emitCodexReceipt(state);
    }
  }

  let before;
  if (spec.mode === "report") {
    const baseline = await collectChangedFiles(runtime, state.cwd);
    state.dirtyBaseline = baseline.failed ? null : baseline.files.length > 0;
  } else {
    // shortcut: compare only Files to support non-Git workspaces; ceiling: a lane write outside Files is invisible to the receipt; replace when: an acceptance finds a Files-external write the receipt missed.
    try {
      before = await digestFiles(state.cwd, spec.files);
    } catch (error) {
      return digestFailure(state, error);
    }
  }

  try {
    const slug = path.basename(parsedArguments.specPath, ".json");
    const prompt = `[车道] ${validateTitle(spec.title, slug, diagnostic)}\n\n${preamble}\n\n${renderPrompt(spec)}`;
    const promptContents = Buffer.from(prompt, "utf8");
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
  }

  if (spec.mode === "report") state.changedFiles = (await collectChangedFiles(runtime, state.cwd)).files;
  if (interruption.signal.aborted) state.errorClass = "interrupted";
  const shouldVerify = !["preparation_stalled", "timeout", "idle_timeout", "interrupted"].includes(state.errorClass);
  if (shouldVerify) {
    progress.phase = "verifying";
    state.verification = await runVerification(runtime, spec.verification, state.cwd, state.specHash);
    if (spec.mode === "report" && spec.verification.length > 0) {
      state.changedFiles = (await collectChangedFiles(runtime, state.cwd)).files;
    }
  }
  if (spec.mode === "implement") {
    try {
      state.changedFiles = compareFileDigests(before, await digestFiles(state.cwd, spec.files));
    } catch (error) {
      return digestFailure(state, error);
    }
  }
  if (shouldVerify) {
    // shortcut: report mode skips unexpected_diff when the tree was dirty at start, and never raises git_status_failed; ceiling: a lane write on an already-dirty or non-git tree goes undetected (the read-only sandbox is the only guard); replace when: a report-mode lane writes under dirty_baseline true or when git is unavailable.
    if (spec.mode === "report" && state.changedFiles.length > 0 && state.dirtyBaseline !== true) {
      state.errorClass = "unexpected_diff";
    }
    if (state.errorClass === null) {
      if (!state.verification.every((result) => result.exit_code === 0)) {
        state.errorClass = "verification_failed";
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

  const exitCode = await emitCodexReceipt(state);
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

if (process.platform === "win32" && runtime.forcedCleanup) {
  // Windows can retain a pending stdin shutdown after its pipe is destroyed.
  // Flush the receipt and diagnostics after main finishes all file cleanup.
  await Promise.all([process.stdout, process.stderr].map((stream) => new Promise(
    (resolve, reject) => stream.write("", (error) => error ? reject(error) : resolve()),
  )));
  process.exit(process.exitCode);
}
