#!/usr/bin/env node

import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";

const ROLES = ["explorer", "worker", "advisor"];
const TIERS = ["mainstay", "crux", "rescue"];
const HEADER = "| Role | `mainstay` | `crux` | `rescue` |";

function parseCell(cell) {
  const dials = new Set();
  for (const candidate of cell.split(" › ")) {
    const match = /^([\w.-]+)(?:\[([\w*, ]+)\])?$/.exec(candidate.trim());
    if (!match) throw new Error(`invalid candidate: ${candidate}; use a model id or model[effort, effort]`);
    if (match[2] === undefined) {
      dials.add(match[1]);
      continue;
    }
    for (const effort of match[2].split(",")) {
      if (!/^\w+\*?$/.test(effort.trim())) {
        throw new Error(`invalid effort ${JSON.stringify(effort)} in ${candidate}; use non-empty effort names, with * on the default`);
      }
      dials.add(`${match[1]}[${effort.trim().replace("*", "")}]`);
    }
  }
  return [...dials].sort();
}

function parseTable(lines, start) {
  if (!/^\|\s*:?-+:?\s*\|\s*:?-+:?\s*\|\s*:?-+:?\s*\|\s*:?-+:?\s*\|$/.test(lines[start + 1] ?? "")) {
    throw new Error("Add the role table separator |---|---|---|---| after the header");
  }
  const table = {};
  for (let index = start + 2; lines[index]?.startsWith("|"); index += 1) {
    const cells = lines[index].split("|").slice(1, -1).map((cell) => cell.trim());
    const role = cells[0];
    if (cells.length !== 4 || !ROLES.includes(role) || table[role]) {
      throw new Error(`invalid or duplicate role row: ${lines[index]}; use one row per role (explorer, worker, advisor) with three tier cells`);
    }
    table[role] = Object.fromEntries(TIERS.map((tier, i) => [tier, parseCell(cells[i + 1])]));
  }
  const missing = ROLES.filter((role) => !table[role]);
  if (missing.length) throw new Error(`Add role rows with three tier cells for: ${missing.join(", ")}`);
  return table;
}

export function parseRoutingProfile(markdown) {
  const lines = markdown.split(/\r?\n/).map((line) => line.trim());
  const heading = "## Claude Code candidates";
  const start = lines.indexOf(heading);
  if (start === -1) throw new Error(`Add the heading "${heading}" above the Claude Code role table`);
  let table;
  for (let index = start + 1; index < lines.length && !lines[index].startsWith("## "); index += 1) {
    if (lines[index] !== HEADER) continue;
    if (table) throw new Error(`Keep only one role table under "${heading}"`);
    table = parseTable(lines, index);
  }
  if (!table) throw new Error(`Add the role table under "${heading}" with header ${HEADER}`);
  return { claude_code: table };
}

export function parseCodexReuseWindow(markdown) {
  return parseReuseWindow(markdown, "codex");
}

export function parseAgyReuseWindow(markdown) {
  return parseReuseWindow(markdown, "agy");
}

function parseReuseWindow(markdown, lane) {
  const lines = markdown.split(/\r?\n/).map((line) => line.trim());
  const heading = "## Session reuse windows";
  const entry = new RegExp(`^- ${lane} lane: ([1-9]\\d*) (hours?|minutes?)$`);
  const start = lines.indexOf(heading);
  if (start !== -1) {
    for (let index = start + 1; index < lines.length && !lines[index].startsWith("## "); index += 1) {
      const match = entry.exec(lines[index]);
      if (!match) continue;
      const milliseconds = Number(match[1]) * (match[2].startsWith("hour") ? 3_600_000 : 60_000);
      if (Number.isSafeInteger(milliseconds)) return milliseconds;
    }
  }
  throw new Error(`Under "${heading}", add a ${lane} lane entry with a positive integer in hours or minutes, for example "- ${lane} lane: 1 hour"`);
}

export function validateRoute(role, tier, dial, basis, tables, lane = "codex") {
  const invalid = (message, claudeLane = false) => ({ valid: false, message, claudeLane });
  if (!ROLES.includes(role)) return invalid(`Set role to one of: ${ROLES.join(", ")}`);
  if (!TIERS.includes(tier)) return invalid(`Set tier to one of: ${TIERS.join(", ")}`);
  if (lane !== "codex" && lane !== "agy") return invalid("Set lane to codex or agy");
  if (lane === "agy" && role !== "advisor") return invalid("Set role to advisor for the agy lane");
  const allowed = tier === "mainstay"
    ? ["key-difficulty", "failure", "user-declaration", "low-confidence"]
    : role === "advisor"
      ? (tier === "crux" ? ["low-confidence", "user-declaration"] : ["user-declaration"])
      : (tier === "crux" ? ["key-difficulty", "failure", "user-declaration"] : ["failure", "user-declaration"]);
  const basisFix = `Set basis to an object with a non-empty string ref and kind set to one of: ${allowed.join(", ")}`;
  if (basis !== undefined) {
    if (basis === null || typeof basis !== "object" || Array.isArray(basis)
        || typeof basis.kind !== "string" || typeof basis.ref !== "string" || !basis.ref.trim()) {
      return invalid(basisFix);
    }
  } else if (tier !== "mainstay") {
    return invalid(basisFix);
  }
  if (basis !== undefined && !allowed.includes(basis.kind)) {
    return invalid(`Set basis.kind to one of: ${allowed.join(", ")}`);
  }
  const legal = tables.claude_code[role][tier];
  const family = lane === "agy" ? "gemini-" : "gpt-";
  const candidates = legal.filter((candidate) => candidate.startsWith(family));
  if (!candidates.includes(dial)) {
    if (lane === "agy") {
      const fix = candidates.length
        ? `set model and effort to a Gemini dial: ${candidates.join(", ")}`
        : "choose an advisor tier with a Gemini dial";
      return invalid(`dial ${dial} is outside the agy candidates for ${role}/${tier}; ${fix}`);
    }
    const gpt = candidates;
    const fix = gpt.length > 0
      ? `set model and effort to a GPT dial: ${gpt.join(", ")}`
      : "dispatch a Claude candidate on the claude lane";
    return invalid(`dial ${dial} is outside ${role}/${tier}; ${fix}; legal dials: ${legal.join(", ")}`, gpt.length === 0);
  }
  return { valid: true, message: null, claudeLane: false };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const profilePath = process.argv[3];
  try {
    if (process.argv[2] !== "--dump" || !profilePath || process.argv.length !== 4) {
      throw new Error("usage: routing-profile.mjs --dump <profile-path>");
    }
    process.stdout.write(`${JSON.stringify(parseRoutingProfile(await readFile(profilePath, "utf8")))}\n`);
  } catch (error) {
    process.stderr.write(`routing profile ${profilePath ?? ""}: ${error.message}\n`);
    process.exitCode = 1;
  }
}
