#!/usr/bin/env node

import { spawn } from "node:child_process";
import { lstat, mkdir, mkdtemp, readFile, readdir, rm, stat, writeFile } from "node:fs/promises";
import { constants, tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { isSeries, parseModel } from "./codex-models.mjs";
import {
  COOLDOWN_MS, collectReviewDiff, errorMessage, hashSpec, monitorProcess, readCooldown, recordCooldown,
  validateTitle,
} from "./runner-common.mjs";

const SCRIPTS = path.dirname(fileURLToPath(import.meta.url));
const PLUGIN_ROOT = path.resolve(SCRIPTS, "..");
const ORCHESTRATION = path.join(PLUGIN_ROOT, "skills/orchestration");
const SCENES = ["plan", "review", "work"];
const SCENE_KEYS = new Set(["scene", "lane", "role", "mode", "mainstay_dial", "crux_dial", "auto_diff", "after"]);
const OPTIONS = new Set([
  "--scene", "--cwd", "--objective", "--objective-file", "--slug", "--files", "--interfaces",
  "--constraints", "--verification", "--diff", "--resume", "--tier", "--model", "--effort",
  "--basis-kind", "--basis-ref", "--title", "--force",
]);
const REPEATABLE = new Set(["--files", "--verification"]);
const RESULTS_ADVICE = "To show the reader existing check results, pass the receipt or output file paths with --files, or write them into the objective.";
const DIFF_LIMIT = 60 * 1024;
const LAST_ROUND = 3;
const REPORT_LIMIT = 4_000;
const UNAVAILABLE = {
  agy: new Set(["agy_unavailable", "agy_failed", "cooldown", "idle_timeout"]),
  codex: new Set(["codex_unavailable", "preparation_stalled", "codex_failed"]),
};
// The other vendor's advisor dials in routing-profile.md, for a plan without Gemini and a review without GPT.
const FALLBACK_DIALS = {
  plan: ["--model", "astra", "--effort", "high"],
  review: ["--model", "gemini-4-neon", "--effort", "xhigh"],
};
const runtime = { diagnostic, forcedCleanup: false };

function diagnostic(message) {
  process.stderr.write(`[dispatch] ${message}\n`);
}

function parseArguments(argv) {
  const options = {};
  for (let i = 0; i < argv.length; i += 1) {
    const key = argv[i];
    if (!OPTIONS.has(key)) throw new Error(`Remove unknown argument ${key}`);
    if (Object.hasOwn(options, key) && !REPEATABLE.has(key)) throw new Error(`Keep only one ${key} argument`);
    if (key === "--force") {
      options[key] = true;
      continue;
    }
    const value = argv[++i];
    const allowEmpty = key === "--interfaces" || key === "--constraints";
    if (value === undefined || value.startsWith("--") || (key !== "--title" && !allowEmpty && !value.trim())) {
      throw new Error(`Pass a value after ${key}`);
    }
    if (REPEATABLE.has(key)) (options[key] ??= []).push(value);
    else options[key] = value;
  }
  validateArguments(options);
  return options;
}

function validateArguments(options) {
  if (!SCENES.includes(options["--scene"])) throw new Error(`Pass --scene followed by ${SCENES.join(", ")}`);
  if (options["--tier"] !== undefined && !["mainstay", "crux"].includes(options["--tier"])) {
    throw new Error("Set --tier to mainstay or crux");
  }
  if (!options["--cwd"]) throw new Error("Pass --cwd <repo> with the working directory");
  if (Boolean(options["--objective"]) === Boolean(options["--objective-file"])) {
    throw new Error("Pass exactly one of --objective <text> or --objective-file <path>");
  }
  if (Boolean(options["--basis-kind"]) !== Boolean(options["--basis-ref"])) {
    throw new Error("Pass --basis-kind and --basis-ref together");
  }
  const slug = options["--slug"];
  if (slug && (!/^[\p{L}\p{N}_-][\p{L}\p{N}_.-]*$/u.test(slug)
      || /^(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)/i.test(slug))) {
    throw new Error("Use --slug with a portable file name using letters, numbers, periods, underscores or hyphens");
  }
}

function parseScene(raw, name) {
  const lines = raw.replace(/^\uFEFF/, "").split(/\r?\n/);
  const end = lines.indexOf("---", 1);
  if (lines[0] !== "---" || end === -1) throw new Error("Wrap the scene metadata in --- lines");
  const scene = {};
  for (const line of lines.slice(1, end)) {
    const match = /^([a-z_]+):[ \t]*(.+)$/.exec(line);
    if (!match) throw new Error(`Use one key: value per line (received ${JSON.stringify(line)})`);
    const [, key, value] = match;
    if (!SCENE_KEYS.has(key)) throw new Error(`Remove unknown scene key ${key}`);
    if (Object.hasOwn(scene, key)) throw new Error(`Keep one ${key} entry`);
    scene[key] = value.trim();
  }
  const missing = [...SCENE_KEYS].filter((key) => !Object.hasOwn(scene, key));
  if (missing.length) throw new Error(`Add missing scene keys: ${missing.join(", ")}`);
  validateScene(scene, name);
  return { ...scene, body: lines.slice(end + 1).join("\n").trim() };
}

function validateScene(scene, name) {
  if (scene.scene !== name) throw new Error(`Set scene to ${name} to match the file name`);
  if (!["agy", "codex"].includes(scene.lane)) throw new Error("Set lane to agy or codex");
  if (!["report", "implement"].includes(scene.mode)) throw new Error("Set mode to report or implement");
  if (scene.lane === "agy" && scene.mode !== "report") throw new Error("Set mode to report for agy");
  for (const key of ["mainstay_dial", "crux_dial"]) {
    const dial = /^([\w.-]+)\[(\w+)\]$/.exec(scene[key]);
    if (!dial) throw new Error(`Set ${key} to model[effort]`);
    scene[key] = { model: dial[1], effort: dial[2] };
  }
  if (!["true", "false"].includes(scene.auto_diff)) throw new Error("Set auto_diff to true or false");
  if (!scene.after) throw new Error("Set after to non-empty single-line text");
}

function modelLane(model = "") {
  if (model.startsWith("gpt-") || isSeries(model)) return "codex";
  return model.startsWith("gemini-") ? "agy" : null;
}

// The lane follows the model's family, so a scene also reaches the other vendor's candidate in its cell.
function selectLane(scene, lane) {
  if (lane === "agy" && scene.mode !== "report") throw new Error(`Pass a GPT model: --scene ${scene.scene} cannot run on the read-only agy lane`);
  return { ...scene, lane };
}

async function loadScene(name) {
  const directory = process.env.FABLE_DISPATCH_SCENES_DIR ?? path.join(ORCHESTRATION, "scenes");
  const file = path.join(directory, `${name}.md`);
  try {
    return parseScene(await readFile(file, "utf8"), name);
  } catch (error) {
    throw new Error(`Fix scene file ${file}: ${errorMessage(error)}`);
  }
}

function buildSpec(scene, options, choice, objective) {
  const tier = options["--tier"] ?? "mainstay";
  const dial = scene[`${tier}_dial`];
  const model = choice.model ?? dial.model;
  const sameDial = [model, parseModel(model)?.series].includes(dial.model);
  const spec = {
    objective, files: options["--files"] ?? [], interfaces: options["--interfaces"] ?? "",
    constraints: options["--constraints"] ?? "", role: scene.role, mode: scene.mode,
    tier, model, effort: choice.effort ?? (sameDial ? dial.effort : undefined),
    verification: scene.mode === "implement" ? options["--verification"] ?? [] : [],
  };
  if (options["--basis-kind"]) spec.basis = { kind: options["--basis-kind"], ref: options["--basis-ref"] };
  if (options["--resume"]) spec.resume_session_id = options["--resume"];
  if (scene.lane === "agy") {
    spec.lane = "agy";
    if (options["--force"]) spec.force = true;
  }
  return spec;
}

async function sessionReceipts(directory, id) {
  let entries;
  try {
    entries = await readdir(directory, { withFileTypes: true });
  } catch (error) {
    if (error.code === "ENOENT") return [];
    throw error;
  }
  const receipts = [];
  for (const entry of entries) {
    if (!entry.isFile() || !entry.name.endsWith(".json")) continue;
    const file = path.join(directory, entry.name);
    const raw = await readFile(file, "utf8");
    let receipt;
    try {
      receipt = JSON.parse(raw);
    } catch (error) {
      // Another runner may still be writing its receipt.
      diagnostic(`Skipping unreadable receipt JSON ${file}: ${errorMessage(error)}`);
      continue;
    }
    if ([receipt?.codex_session_id, receipt?.agy_conversation_id, receipt?.resumed_from].includes(id)) receipts.push(receipt);
  }
  return receipts;
}

// Runs whose lane gave an answer. A failed run is not a round: nobody has reviewed or finished the change yet.
const ANSWERED = new Set(["complete", "verification_failed", "no_diff"]);

function roundNumber(receipts) {
  return 1 + receipts.filter((receipt) => ANSWERED.has(receipt.error_class)).length;
}

// A continued session keeps the lane, full model id and effort of its latest receipt unless the options change them.
function continueSession(scene, options, receipts) {
  const id = options["--resume"];
  const model = options["--model"];
  const effort = options["--effort"];
  const finished = (receipt) => Date.parse(receipt.finished_at) || 0;
  const [last] = receipts.filter((receipt) => typeof receipt.model === "string" && receipt.model)
    .sort((left, right) => finished(right) - finished(left));
  if (!last) {
    if (model && !isSeries(model) && effort) return { lane: modelLane(model) ?? scene.lane, model, effort };
    throw new Error(`No receipt under --cwd names the model of session ${id}. Pass --model with its full model id and --effort, or drop --resume to start a fresh session.`);
  }
  const lane = last.producer;
  if (!["agy", "codex"].includes(lane) || (modelLane(model) ?? lane) !== lane || (lane === "agy" && scene.mode !== "report")) {
    throw new Error(`Session ${id} belongs to the ${lane} lane and cannot continue ${model ? `with --model ${model}` : `in --scene ${scene.scene}`}. Drop --resume to start a fresh session.`);
  }
  const suffix = /-(?:low|medium|high|xhigh|max)$/;
  if (!model && effort && lane === "agy") return { lane, model: last.model.replace(suffix, ""), effort };
  if (!model || model === parseModel(last.model)?.series) return { lane, model: last.model, effort: effort ?? last.effort };
  if (isSeries(model)) {
    throw new Error(`Session ${id} ran ${last.model}. To continue it on another series, pass --model with a full model id; or drop --resume to start a fresh session.`);
  }
  // A Gemini id that ends in an effort sets its own.
  return { lane, model, effort: effort ?? (lane === "agy" && suffix.test(model) ? undefined : last.effort) };
}

async function checkCooldown(scene, options) {
  if (scene.lane !== "codex") return;
  const cooldown = await readCooldown("codex");
  if (!cooldown || options["--force"]) return;
  const end = new Date(Date.parse(cooldown.failed_at) + COOLDOWN_MS).toISOString();
  throw new Error(`codex is in cooldown until ${end} after ${cooldown.error_class}. Wait until then or pass --force to proceed now.${
    scene.scene === "review" ? ` If the user named this model, stop and tell the user. Otherwise, to review with Gemini instead, run: ${replacementCommand(options)}` : ""}`);
}

function inlineDiff(diff) {
  const fence = "`".repeat(Math.max(3, ...[...diff.matchAll(/`+/g)].map(([run]) => run.length + 1)));
  return `Review diff:\n\n${fence}diff\n${diff}${diff.endsWith("\n") ? "" : "\n"}${fence}`;
}

async function runLane(lane, pending, cwd, force) {
  const args = [path.join(SCRIPTS, `run-${lane}.mjs`), "--spec", pending, "--cwd", cwd];
  if (lane === "agy" && force) args.push("--force");
  const child = spawn(process.execPath, args, { cwd, stdio: ["ignore", "pipe", "inherit"] });
  const { done } = monitorProcess(runtime, child);
  const forward = (signal) => child.kill(signal);
  for (const signal of ["SIGINT", "SIGTERM"]) process.on(signal, forward);
  try {
    let stdout = "";
    child.stdout.setEncoding("utf8");
    child.stdout.on("data", (chunk) => { stdout += chunk; });
    return { ...await done, stdout };
  } finally {
    for (const signal of ["SIGINT", "SIGTERM"]) process.off(signal, forward);
  }
}

// Returns the lines of the GAPS section and the others. The section ends only at a heading written like its own,
// so an unusual layout puts too much under GAPS instead of losing a gap.
function splitGaps(text) {
  const heading = /^(?:WORKER REPORT\W+)?([\s>#*_`\d.)|-]*)(GAPS|OBJECTIVE|CHANGES|VERIFIED)(?=[\s*_`]*(?:$|[:：(（–—|]|-\s|none\b)|[*_`])/i;
  const gaps = [];
  const rest = [];
  let open = null;
  for (const line of text.split(/\r?\n/)) {
    const [, prefix, label] = heading.exec(line) ?? [];
    if (label) {
      const style = `${prefix.replace(/\d+/g, "1")}${label === label.toUpperCase()}`;
      if (label.toUpperCase() === "GAPS") open ??= style;
      else if (open === style) open = null;
    }
    (open === null ? rest : gaps).push(line);
  }
  return { gaps: gaps.join("\n").trim(), rest: rest.join("\n").trim() };
}

function reportBlock(message) {
  const text = (typeof message === "string" ? message : "").trim();
  if (!text) return "report: missing. The run returned no report, so whether it has gaps is unknown.";
  const { gaps, rest } = splitGaps(text);
  const unknown = gaps ? "" : " It has no GAPS section, so whether it has gaps is unknown.";
  const whole = `report:${unknown}\n${text}`;
  const size = [...text].length;
  if ([...whole].length <= REPORT_LIMIT) return whole;
  const header = `report: cut from ${size} characters${gaps ? ", GAPS first" : ""}; the full text is codex_final_message in the receipt.${unknown}\n`;
  // GAPS is printed whole, even past the limit; only the rest is cut.
  const start = gaps && `${gaps}\n\n`;
  const mark = "\n[cut]";
  const left = REPORT_LIMIT - [...header, ...start].length;
  if (left <= mark.length) return header + gaps;
  const points = [...rest];
  return header + start + (points.length <= left ? rest : points.slice(0, left - mark.length).join("") + mark);
}

function verificationSummary(results, mode, count) {
  if (results.length) {
    const passed = results.filter((item) => item.exit_code === 0).length;
    return `${passed} passed, ${results.length - passed} failed`;
  }
  if (mode === "report") {
    return count
      ? `not run; report scenes do not run verification commands, so the ${count} command(s) passed with --verification were not run. ${RESULTS_ADVICE}`
      : "none; report scenes do not run verification commands";
  }
  return count
    ? `not run; the run ended before its ${count} verification command(s)`
    : "none; this change was not verified by the runner";
}

function answerLine(answer, saved) {
  if (!answer) return "report: empty; the run returned no answer.";
  return saved
    ? "report: the full answer is in the `report` field of the receipt."
    : `report: the receipt was not saved, so the full answer follows.\n${answer}`;
}

function printOutcome(receipt, { scene, mode }, commandCount, saved) {
  const status = receipt.error_class;
  console.log(status === "complete" ? "run: complete" : `run: ${status}: ${receipt.reason}`);
  console.log(`verification: ${verificationSummary(receipt.verification, mode, commandCount)}`);
  if (mode === "report") {
    const answer = receipt.report?.trim();
    if (scene === "review") console.log(`verdict: ${answer?.split(/[\r\n]/, 1)[0].trim() || "(empty report)"}`);
    console.log(answerLine(answer, saved));
  }
  if (scene === "work") console.log(reportBlock(receipt.codex_final_message));
}

function replacementCommand(options) {
  // The failed run's slug still names its pending spec, and its session belongs to the failed lane.
  const dropped = new Set(["--slug", "--resume", "--model", "--effort", "--force"]);
  const args = Object.entries(options).filter(([key]) => !dropped.has(key))
    .flatMap(([key, value]) => [value].flat().flatMap((item) => [key, item]));
  return ["node", fileURLToPath(import.meta.url), ...args, ...FALLBACK_DIALS[options["--scene"]]]
    .map((arg) => /^[\w./:=-]+$/.test(arg) ? arg : `'${arg.replaceAll("'", "'\\''")}'`).join(" ");
}

function replacementLines(scene, options, pending, errorClass) {
  if (scene.scene === "work" || !UNAVAILABLE[scene.lane].has(errorClass)) return null;
  const start = `replacement: If the user named this model, stop and tell the user. Otherwise delete ${pending}, tell the user, and`;
  if (scene.scene === "review" && scene.lane === "agy") {
    return [`${start} dispatch \`fable-advisor:advisor\`; pass it the contract, the diff and the check output, or their paths.`];
  }
  if ((scene.scene === "review") === (scene.lane === "codex")) {
    return [`${start} run the replacement_command.`, `replacement_command: ${replacementCommand(options)}`];
  }
  return null;
}

function completeGuidance(scene, round, session) {
  const after = scene.after.replaceAll("{plugin_root}", () => PLUGIN_ROOT.split(path.sep).join("/"));
  if (scene.scene !== "review") return after;
  if (round >= LAST_ROUND) {
    return `${after} This was review round ${round}: start no further round. If a blocking problem is still open, stop and give the user the open problems and the options: accept them, change the plan, or start a fresh worker session at \`crux\`.`;
  }
  if (!session) return after;
  return `${after} This was review round ${round} of this session; a change gets three at most, earlier sessions included. For another review round, once blocking findings are fixed, add \`--resume ${session}\` and state in the objective what changed and which findings were left, with the reasons; start a fresh session when this one has been idle for over an hour.`;
}

async function receiptSaved(file, stdout) {
  try {
    return (await readFile(file, "utf8")) === stdout;
  } catch (error) {
    diagnostic(`Cannot read receipt file ${file}: ${errorMessage(error)}`);
    return false;
  }
}

async function summarize(result, scene, receipts, raw, { commandCount, round, options, pending }) {
  const exitCode = result.code ?? (result.signal ? 128 + constants.signals[result.signal] : 1);
  let receipt;
  try {
    if (result.spawnError) throw result.spawnError;
    receipt = JSON.parse(result.stdout);
    if (typeof receipt?.error_class !== "string") throw new Error("the runner printed no receipt");
  } catch (error) {
    diagnostic(`Cannot read the result of the ${scene.lane} run: ${errorMessage(error)}`);
    console.log(`pending_spec: ${pending}`);
    console.log("[Next] The result of this run cannot be read, so what it did is unknown. Read the runner's stderr and the pending spec, and check the working tree for changes. Then fix the cause, delete the pending spec and dispatch again, or give the user the problem.");
    return exitCode;
  }
  const complete = receipt.error_class === "complete";
  const session = receipt.codex_session_id ?? receipt.agy_conversation_id ?? receipt.resumed_from;
  const file = receipt.spec_hash === hashSpec(raw) ? path.join(receipts, `${receipt.spec_hash}.json`) : null;
  const saved = file !== null && await receiptSaved(file, result.stdout);
  printOutcome(receipt, scene, commandCount, saved);
  console.log(`session_id: ${session ?? "(none)"}`);
  console.log(`receipt_path: ${saved ? file : "(none)"}`);
  let next;
  if (complete) {
    next = completeGuidance(scene, round, session);
  } else {
    console.log(`pending_spec: ${pending}`);
    const replacement = replacementLines(scene, options, pending, receipt.error_class);
    for (const line of replacement ?? [`next_action: ${receipt.next_action}`]) console.log(line);
    next = `The run did not complete. Follow the ${replacement ? "replacement" : "next_action"} line above.`;
  }
  if (scene.lane === "codex" && ["codex_failed", "idle_timeout"].includes(receipt.error_class)) {
    try {
      await recordCooldown("codex", receipt.error_class);
    } catch (error) {
      diagnostic(`Cannot record the codex cooldown: ${errorMessage(error)}`);
    }
  }
  console.log(`[Next] ${next}`);
  return exitCode;
}

function pendingCollision(pending) {
  return new Error(`Pending spec ${pending} already exists. Choose a different --slug.`);
}

async function requireFreePendingPath(pending) {
  try {
    await lstat(pending);
  } catch (error) {
    if (error.code === "ENOENT") return;
    throw error;
  }
  throw pendingCollision(pending);
}

function receiptDirectory(cwd) {
  return path.join(cwd, ".fable-advisor", "receipts");
}

// Receipts hold command output, so they stay out of the repository's status and of a review's untracked files.
async function ignoreControlDirectory(control) {
  const file = path.join(control, ".gitignore");
  try {
    await mkdir(control, { recursive: true });
    await writeFile(file, "*\n", { flag: "wx" });
  } catch (error) {
    if (error.code === "EEXIST") return;
    diagnostic(`Cannot write ${file}: ${errorMessage(error)}. If the repository does not ignore .fable-advisor/, a review without --files attaches its receipts.`);
  }
}

async function dispatch(options, scene, cwd, spec, history) {
  const commandCount = options["--verification"]?.length ?? 0;
  if (scene.mode === "report" && commandCount) {
    diagnostic(`Report scenes do not run verification commands; the ${commandCount} command(s) passed with --verification will not run. ${RESULTS_ADVICE}`);
  }
  const control = path.join(cwd, ".fable-advisor");
  const receipts = receiptDirectory(cwd);
  let round = 1;
  if (spec.resume_session_id) {
    round = roundNumber(history);
    spec.objective = `=== Round ${round} ===\n${spec.objective}`;
  }
  const slug = options["--slug"] ?? `${scene.scene}-${Date.now()}`;
  if (options["--title"] !== undefined) spec.title = validateTitle(options["--title"], slug, diagnostic);
  const pending = path.join(control, "pending", `${slug}.json`);
  await checkCooldown(scene, options);
  await requireFreePendingPath(pending);
  await ignoreControlDirectory(control);
  let scratch;
  try {
    if (scene.auto_diff === "true" || options["--diff"]) {
      const diff = await collectReviewDiff(runtime, cwd, options["--diff"], spec.files);
      if (diff === null) spec.objective += "\n\nNo review diff was collected because the working directory is outside a Git working tree. Pass --files to attach full file text.";
      else if (diff && Buffer.byteLength(diff) <= DIFF_LIMIT) spec.objective += `\n\n${inlineDiff(diff)}`;
      else if (diff) {
        scratch = await mkdtemp(path.resolve(tmpdir(), "fable-dispatch-"));
        const file = path.join(scratch, "review.diff");
        await writeFile(file, diff, { mode: 0o600 });
        spec.objective += `\n\nRead the review diff at ${JSON.stringify(file)}.`;
      } else {
        const note = `The review diff against ${options["--diff"] ?? "HEAD"} is empty.`;
        diagnostic(`${note} If the change is already committed, pass --diff <base> with the commit before it.`);
        spec.objective += `\n\n${note}`;
      }
    }
    const raw = `${JSON.stringify(spec, null, 2)}\n`;
    await mkdir(path.dirname(pending), { recursive: true });
    try {
      await writeFile(pending, raw, { flag: "wx", mode: 0o600 });
    } catch (error) {
      if (error.code === "EEXIST") throw pendingCollision(pending);
      throw error;
    }
    const result = await runLane(scene.lane, pending, cwd, options["--force"]);
    return await summarize(result, scene, receipts, raw, { commandCount, round, options, pending });
  } finally {
    if (scratch) {
      try {
        await rm(scratch, { recursive: true, force: true });
      } catch (error) {
        diagnostic(`Cannot remove temporary diff directory ${scratch}: ${errorMessage(error)}`);
      }
    }
  }
}

async function main() {
  if (process.argv[2] === "--help") {
    console.log(`Usage: node dispatch.mjs --scene <scene> --cwd <directory> (--objective <text> | --objective-file <path>)
Scenes: ${SCENES.join(", ")}
  plan    an independent plan by Gemini, read-only
  review  a review by GPT, read-only, with the diff attached; with --model gemini-4-neon, by Gemini
  work    an implementation by a GPT worker
Options:
  --files <path>            work: the files it may change; plan: the files to read. For a review it limits the
                            attached diff to these files; without it, the whole working tree's diff is attached.
                            Repeatable.
  --diff <base>             diff against this revision instead of HEAD
  --verification <command>  work only: a check the runner runs after the worker and records. Repeatable.
  --interfaces <text>       contracts the result must match
  --constraints <text>      what must not change
  --title <text>            the session name the user sees
  --resume <id>             continue the session of an earlier run, on the lane, model and effort of its latest
                            receipt; --effort or a full id in --model changes them
  --tier <mainstay|crux>    crux gives work a stronger dial; plan and review use one dial at both tiers
  --model <model>           another model. luna, sol or astra takes the newest model Codex lists in that GPT series;
                            a full id runs as given. A GPT or Gemini model runs on its own lane.
  --effort <effort>         another reasoning effort
  --slug <name>             the pending spec's file name
  --basis-kind <kind> --basis-ref <ref>  labels recorded in the receipt
  --force                   run during a cooldown
  --help`);
    return 0;
  }
  if (process.env.FABLE_LANE_ACTIVE === "1") {
    throw new Error("Dispatch cannot run inside an active lane (FABLE_LANE_ACTIVE=1). Run it from the parent session.");
  }
  const options = parseArguments(process.argv.slice(2));
  const cwd = path.resolve(options["--cwd"]);
  if (!(await stat(cwd).catch((error) => {
    throw new Error(`Pass an accessible directory as --cwd: ${errorMessage(error)}`);
  })).isDirectory()) throw new Error("Pass a directory as --cwd");
  const loaded = await loadScene(options["--scene"]);
  let history = [];
  let choice = { lane: modelLane(options["--model"]) ?? loaded.lane, model: options["--model"], effort: options["--effort"] };
  if (options["--resume"]) {
    history = await sessionReceipts(receiptDirectory(cwd), options["--resume"]);
    choice = continueSession(loaded, options, history);
  }
  const scene = selectLane(loaded, choice.lane);
  const objective = options["--objective"] ?? await readFile(options["--objective-file"], "utf8").catch((error) => {
    throw new Error(`Pass a readable file as --objective-file: ${errorMessage(error)}`);
  });
  if (!objective.trim()) throw new Error("Provide a non-empty objective");
  const spec = buildSpec(scene, options, choice, `${objective.trimEnd()}\n\n${scene.body}`);
  return dispatch(options, scene, cwd, spec, history);
}

try {
  process.exitCode = await main();
} catch (error) {
  diagnostic(errorMessage(error));
  process.exitCode = 1;
}
