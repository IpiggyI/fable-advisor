# agy lane

The agy lane runs Gemini through `agy`, the Antigravity command line, in read-only `advisor` report mode. It serves acceptance and decision reviews, the Gemini side of a blind dual-track plan ([plan-gate.md](plan-gate.md)) and other read-only contracts, such as a UI copy and interaction review. No `worker` runs on it.

## Spec

`.fable-advisor/pending/<slug>.json`, one JSON object:

```json
{
  "title": "…", "objective": "…", "files": ["…"], "interfaces": "…", "constraints": "…",
  "role": "advisor", "mode": "report", "tier": "mainstay", "lane": "agy",
  "model": "gemini-4-neon", "effort": "high"
}
```

- `mode` must be `report`; `lane`, when written, must be `agy`. `role`, `tier`, `basis` and type adjustments follow [runners.md](runners.md) section 1.
- The routing profile's "Advisor mapping" gives the dial. A model id may carry the effort as a suffix (`-high`); `effort` then matches it or is omitted. A model off the runner's known list passes to `agy` as written, with no effort unless `effort` is given.
- Optional: `title` (same rule as the codex runner), `idle_timeout_sec` (default 600), `timeout_sec`, `resume_session_id`, `force`. Commands in `verification` are not run, and stderr says so. Any other key is `spec_invalid`.

Run it alone in a background Bash call:

```
node "<plugin root>/scripts/run-agy.mjs" --spec .fable-advisor/pending/<slug>.json --cwd <repo> [--force]
```

`dispatch.mjs` with `--scene plan` or `--scene review` writes the spec and runs this command for you; any other agy request is a spec you write yourself.

## Read-only run and write detection

The runner starts `agy` in the `--cwd` workspace with the report preamble and a read-only instruction. It reads the stream-json events and classifies each tool call once:

- `write_file`, `edit_file`: the run ends as `unexpected_diff`, whatever the target path. Tell the user, then inspect the workspace with `git status` and `git diff` before relying on it.
- `run_command`: the command line goes into the receipt's `commands`; the run is not failed for it. When `commands` is not empty, check `git status` and `git diff` before trusting the workspace, because a command can write files.
- Any other tool outside the read tools: its name goes into `unknown_tools`.

The runner takes no workspace snapshot. A write that emits no event, or lands outside the workspace, is not detected, and an overwritten uncommitted file cannot be restored by the runner. The receipt's `changed_files` is always empty.

## Environment

The child process gets the parent environment without variables whose names start with `CLAUDE`, `CODEX_` or `ANTIGRAVITY_`. Other variables, secrets included, stay visible to commands `agy` runs: never ask Gemini to read or print environment variables. `run-agy.mjs` and `dispatch.mjs` refuse to start inside a lane (`FABLE_LANE_ACTIVE=1`).

## Receipt

The runner prints the receipt and writes it to `.fable-advisor/receipts/<spec_hash>.json`. Beyond the common keys (`error_class`, `reason`, `next_action`, `report`, `model`, `effort`, timestamps) it carries `producer` and `lane` (`agy`), `agy_conversation_id`, `resumed_from`, `commands` and `unknown_tools`. A complete run removes its pending spec.

Act on `next_action`; when the lane is unavailable for a review, the routing profile's "Advisor mapping" names the next reader. `account_blocked` and `not_logged_in` are hard stops: no retry and no other candidate; tell the user at once and delete the pending spec.

A run that started and ended in any class other than `complete` or `interrupted` opens a 300-second cooldown for the lane, recorded under `~/.fable-advisor/cooldown/`.

## Resuming

Set `resume_session_id` to the receipt's `agy_conversation_id` and run in the same `--cwd`. The reuse window counts from the last receipt for that conversation. Through `dispatch.mjs`, pass `--resume <id>`.

## UI copy and interaction review

It has no scene of its own. The spec states who the page serves; the task it helps them finish; the current copy and interaction flow, verbatim; what to judge. Check every suggestion against the real behaviour before adopting it.
