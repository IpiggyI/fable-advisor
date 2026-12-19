#!/usr/bin/env node

import { spawn } from "node:child_process";
import { lstat, mkdir, mkdtemp, readFile, readdir, rm, stat, writeFile } from "node:fs/promises";
import { constants, tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { parseRoutingProfile, validateRoute } from "./routing-profile.mjs";
import {
  CODEX_ROUTE_MODELS, COOLDOWN_MS, collectReviewDiff, errorMessage, hashSpec, monitorProcess, readCooldown, recordCooldown,
  validateTitle,
} from "./runner-common.mjs";

const SCRIPTS = path.dirname(fileURLToPath(import.meta.url));
const ORCHESTRATION = path.resolve(SCRIPTS, "../skills/orchestration");
const SCENES = ["plan", "check", "ui-copy", "work", "review"];
const SCENE_KEYS = new Set(["scene", "lane", "role", "mode", "default_tier", "default_dial", "max_rounds", "auto_diff", "after"]);
const OPTIONS = new Set([
  "--scene", "--cwd", "--objective", "--objective-file", "--slug", "--files", "--interfaces",
  "--constraints", "--verification", "--diff", "--resume", "--tier", "--model", "--effort",
  "--basis-kind", "--basis-ref", "--title", "--force",
]);
const REPEATABLE = new Set(["--files", "--verification"]);
const DIFF_LIMIT = 60 * 1024;
const EFFORT_SUFFIX = /-(low|medium|high|xhigh|max)$/;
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
  const role = scene.mode === "report" ? "advisor" : "worker";
  if (scene.role !== role) throw new Error(`Set role to ${role} for ${scene.mode} mode`);
  if (!/^[1-9]\d*$/.test(scene.max_rounds) || !Number.isSafeInteger(Number(scene.max_rounds))) {
    throw new Error("Set max_rounds to a positive integer");
  }
  if (!["true", "false"].includes(scene.auto_diff)) throw new Error("Set auto_diff to true or false");
  if (!scene.after) throw new Error("Set after to non-empty single-line text");
}

async function loadScene(name, tables) {
  const directory = process.env.FABLE_DISPATCH_SCENES_DIR ?? path.join(ORCHESTRATION, "scenes");
  const file = path.join(directory, `${name}.md`);
  try {
    const scene = parseScene(await readFile(file, "utf8"), name);
    const dial = /^([\w.-]+)\[(\w+)\]$/.exec(scene.default_dial);
    if (!dial) throw new Error("Set default_dial to model[effort]");
    // Validate template defaults independently of CLI overrides and their basis.
    const basis = { kind: "user-declaration", ref: file };
    const route = validateRoute(scene.role, scene.default_tier, scene.default_dial, basis, tables, scene.lane);
    if (!route.valid) throw new Error(`Fix default_tier or default_dial: ${route.message}`);
    return { ...scene, model: dial[1], effort: dial[2] };
  } catch (error) {
    throw new Error(`Fix scene file ${file}: ${errorMessage(error)}`);
  }
}

function buildSpec(scene, options, objective) {
  const spec = {
    objective, files: options["--files"] ?? [], interfaces: options["--interfaces"] ?? "",
    constraints: options["--constraints"] ?? "", role: scene.role, mode: scene.mode,
    tier: options["--tier"] ?? scene.default_tier, model: options["--model"] ?? scene.model,
    effort: options["--effort"] ?? scene.effort, verification: [],
  };
  if (scene.mode === "implement") {
    if (!options["--verification"]) throw new Error("Pass at least one --verification <command> for implement mode");
    spec.verification = options["--verification"];
  }
  if (options["--basis-kind"]) spec.basis = { kind: options["--basis-kind"], ref: options["--basis-ref"] };
  if (options["--resume"]) spec.resume_session_id = options["--resume"];
  if (scene.lane === "agy") {
    spec.lane = "agy";
    if (options["--force"]) spec.force = true;
    const suffix = EFFORT_SUFFIX.exec(spec.model)?.[1];
    if (suffix && options["--effort"] === undefined) spec.effort = suffix;
    else if (suffix && spec.effort !== suffix) throw new Error(`Pass --effort ${suffix} to match the model suffix, or omit it`);
  }
  return spec;
}

async function roundNumber(directory, id, limit) {
  let entries;
  try {
    entries = await readdir(directory, { withFileTypes: true });
  } catch (error) {
    if (error.code === "ENOENT") return 1;
    throw error;
  }
  let count = 0;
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
    // A run the lane never finished is not a round: no lane_finished_at (cooldown, spec_invalid, a failed start) or interrupted.
    if (typeof receipt?.lane_finished_at !== "string" || receipt.error_class === "interrupted") continue;
    if ([receipt.codex_session_id, receipt.agy_conversation_id, receipt.resumed_from].includes(id)) count += 1;
  }
  if (count >= limit) throw new Error(`Session ${id} has reached max_rounds (${limit}); hand the decision to the user`);
  return count + 1;
}

async function checkCooldown(lane, force) {
  if (lane !== "codex") return;
  const cooldown = await readCooldown(lane);
  if (!cooldown || force) return;
  const end = new Date(Date.parse(cooldown.failed_at) + COOLDOWN_MS).toISOString();
  throw new Error(`codex is in cooldown until ${end} after ${cooldown.error_class}. Wait until then or pass --force to proceed now.`);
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

async function summarize(result, scene, receipts, raw) {
  try {
    if (result.spawnError) throw result.spawnError;
    const receipt = JSON.parse(result.stdout);
    const session = receipt.codex_session_id ?? receipt.agy_conversation_id ?? receipt.resumed_from;
    const file = receipt.spec_hash === hashSpec(raw) ? path.join(receipts, `${receipt.spec_hash}.json`) : null;
    let written = false;
    if (file) {
      try {
        written = (await readFile(file, "utf8")) === result.stdout;
      } catch (error) {
        diagnostic(`Cannot read receipt file ${file}: ${errorMessage(error)}`);
      }
    }
    for (const [key, value] of Object.entries({
      error_class: receipt.error_class, reason: receipt.reason, next_action: receipt.next_action,
      session_id: session, receipt_path: written ? file : null,
    })) console.log(`${key}: ${value ?? "(none)"}`);
    if (scene.lane === "codex" && ["codex_failed", "idle_timeout"].includes(receipt.error_class)) {
      await recordCooldown("codex", receipt.error_class);
    }
  } catch (error) {
    diagnostic(`Cannot summarize the ${scene.lane} run: ${errorMessage(error)}`);
  }
  console.log(`[Next] ${scene.after}`);
  return result.code ?? (result.signal ? 128 + constants.signals[result.signal] : 1);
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

async function dispatch(options, scene, cwd, spec) {
  const control = path.join(cwd, ".fable-advisor");
  const receipts = path.join(control, "receipts");
  if (spec.resume_session_id) {
    const round = await roundNumber(receipts, spec.resume_session_id, Number(scene.max_rounds));
    spec.objective = `=== Round ${round} ===\n${spec.objective}`;
  }
  const slug = options["--slug"] ?? `${scene.scene}-${Date.now()}`;
  if (options["--title"] !== undefined) spec.title = validateTitle(options["--title"], slug, diagnostic);
  const pending = path.join(control, "pending", `${slug}.json`);
  await checkCooldown(scene.lane, options["--force"]);
  await requireFreePendingPath(pending);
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
    return await summarize(result, scene, receipts, raw);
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
Options: --slug <name> --title <text> --files <path> --interfaces <text> --constraints <text>
         --verification <command> --diff <base> --resume <id> --tier <tier> --model <model>
         --effort <effort> --basis-kind <kind> --basis-ref <ref> --force --help
Repeat --files and --verification for multiple entries. Implement mode requires --verification.`);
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
  const tables = parseRoutingProfile(await readFile(path.join(ORCHESTRATION, "routing-profile.md"), "utf8"));
  const scene = await loadScene(options["--scene"], tables);
  const objective = options["--objective"] ?? await readFile(options["--objective-file"], "utf8").catch((error) => {
    throw new Error(`Pass a readable file as --objective-file: ${errorMessage(error)}`);
  });
  if (!objective.trim()) throw new Error("Provide a non-empty objective");
  const spec = buildSpec(scene, options, `${objective.trimEnd()}\n\n${scene.body}`);
  // Check the dial the runner checks: an agy model without its effort suffix, an older GPT model as its profile model.
  const routeModel = scene.lane === "agy"
    ? spec.model.replace(EFFORT_SUFFIX, "")
    : CODEX_ROUTE_MODELS.get(spec.model) ?? spec.model;
  const route = validateRoute(spec.role, spec.tier, `${routeModel}[${spec.effort}]`, spec.basis, tables, scene.lane);
  if (!route.valid) throw new Error(`Fix --tier, --model, --effort or basis flags: ${route.message}`);
  return dispatch(options, scene, cwd, spec);
}

try {
  process.exitCode = await main();
} catch (error) {
  diagnostic(errorMessage(error));
  process.exitCode = 1;
}
