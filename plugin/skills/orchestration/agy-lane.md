# agy lane

The agy lane runs Gemini through `agy`, the Antigravity command line, in read-only `advisor` report mode. It serves the Gemini side of a blind dual-track plan ([plan-gate.md](plan-gate.md)) and other read-only contracts, such as a UI copy and interaction review. Code acceptance and cross-vendor deliverable review never use the agy lane, and no `worker` runs on the agy lane.

## Spec

`.fable-advisor/pending/<slug>.json`, one JSON object:

```json
{
  "title": "…", "objective": "…", "files": ["…"], "interfaces": "…", "constraints": "…",
  "role": "advisor", "mode": "report", "tier": "mainstay", "lane": "agy",
  "model": "gemini-4-neon", "effort": "high"
}
```

- `mode` must be `report`; `lane`, when written, must be `agy`. `role` defaults to `advisor` and `tier` to `mainstay`; both are labels the receipt records.
- The routing profile's `advisor` cell gives the dial: `gemini-4-neon[high]` at `mainstay`, `gemini-4-neon[xhigh]` at `crux` for extremely complex architecture. A model id may carry the effort as a suffix (`-high`); `effort` then matches it or is omitted. A model off the runner's known list passes to `agy` as written, with no effort unless `effort` is given.
- `basis` is optional at any tier: a `kind` and a `ref` string, recorded as written.
- Optional: `title` (same rule as the codex runner), `idle_timeout_sec` (default 600), `timeout_sec`, `resume_session_id`, `force`. Commands in `verification` are not run, and stderr says so. Type adjustments follow [runners.md](runners.md) section 1. Any other key is `spec_invalid`.

Run it alone in a background Bash call:

```
node "<plugin root>/scripts/run-agy.mjs" --spec .fable-advisor/pending/<slug>.json --cwd <repo> [--force]
```

`dispatch.mjs --scene plan` writes the spec and runs this command for you; any other agy request is a spec you write yourself.

## Read-only run and write detection

The runner starts `agy` in the `--cwd` workspace with the report preamble and a read-only instruction. It reads the stream-json events and classifies each tool call once:

- `write_file`, `edit_file`: the run ends as `unexpected_diff`, whatever the target path. Tell the user, then inspect the workspace with `git status` and `git diff` before relying on it.
- `run_command`: the command line goes into the receipt's `commands`; the run is not failed for it. When `commands` is not empty, check `git status` and `git diff` before trusting the workspace, because a command can write files.
- Any other tool outside the read tools: its name goes into `unknown_tools`.

The runner takes no workspace snapshot. A write that emits no event, or lands outside the workspace, is not detected, and an overwritten uncommitted file cannot be restored by the runner. The receipt's `changed_files` is always empty.

## Environment

The child process gets the parent environment without variables whose names start with `CLAUDE`, `CODEX_` or `ANTIGRAVITY_` (any case), plus `FABLE_LANE_ACTIVE=1`; on Windows it also gets `PYTHONUTF8=1` and `PYTHONIOENCODING=utf-8` unless they are set. `run-agy.mjs` and `dispatch.mjs` refuse to start when `FABLE_LANE_ACTIVE=1`. Other variables, secrets included, stay visible to commands `agy` runs, as on the codex lane: never ask Gemini to read or print environment variables.

A prompt over 100,000 bytes (20,000 on Windows, or one with shell metacharacters through a `.cmd` shim) goes through a temporary UTF-8 file that the runner removes afterwards.

## Receipt

The runner prints the receipt and writes it to `.fable-advisor/receipts/<spec_hash>.json`. Beyond the common keys (`error_class`, `reason`, `next_action`, `report`, `model`, `effort`, timestamps) it carries `producer` and `lane` (`agy`), `agy_conversation_id`, `resumed_from`, `commands` and `unknown_tools`. A complete run removes its pending spec.

| `error_class` | Action |
|---|---|
| `complete` | Read `report`. |
| `unexpected_diff` | As above: tell the user and inspect the workspace. |
| `account_blocked` | Stop. Do not retry or switch candidates; tell the user at once and delete the pending spec. |
| `not_logged_in` | Do not retry; tell the user to sign in to `agy` and delete the pending spec. |
| `cooldown` | Wait for the cooldown to end, or rerun with `--force` or `"force": true`. |
| `spec_invalid` | Fix the spec as `reason` says. |
| `empty_report`, `idle_timeout`, `agy_failed`, `agy_unavailable`, `git_status_failed`, `interrupted` | Follow `next_action`. |

A run that started and ended in any class other than `complete` or `interrupted` opens a 300-second cooldown for the lane, recorded under `~/.fable-advisor/cooldown/`.

## Resuming

Set `resume_session_id` to the receipt's `agy_conversation_id` and run in the same `--cwd`. The routing profile's agy reuse window (1 hour) counts from the last receipt for that conversation; the runner does not check it, and SKILL.md "Session reuse" leaves it to the main agent. Through `dispatch.mjs`, pass `--resume <id>`.

## Request templates

- **Blind dual-track plan:** the user's words verbatim, the requirement, the hard constraints, and the files or directories to read. Nothing from your own draft. The `plan` scene asks for conclusions, recommendations marked `[checked]` or `[inferred]`, risks, decisions for the user, and what was not found.
- **UI copy and interaction** (no scene of its own): who the page serves; the task it helps them finish; the current copy and interaction flow, verbatim; what to judge. Check every suggestion against the real behaviour before adopting it.
