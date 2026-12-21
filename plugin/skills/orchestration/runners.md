# The codex runner

Read this before the first runner run. The main agent drives the codex CLI through a deterministic runner, which needs the codex CLI and Node. The runner serves the worker role by default and the advisor role in report mode (see "Report mode").

## 0. The preamble

The runner prepends the preamble its `mode` names (`lane-preamble.md` for implement, `lane-preamble-report.md` for report) to the lane prompt, ahead of the five parts; a missing preamble makes it exit non-zero before spawning anything.

## 1. Write the spec

In implement mode, the runner detects the lane's changes from a SHA-256 digest of each path in `files`, taken before the lane runs and after verification; a directory is expanded, skipping `.git` and `.fable-advisor`, and a missing file counts as deleted. `changed_files` lists the paths whose digest changed, relative to `--cwd` with forward slashes; a non-empty `files` with no change is `no_diff`; a path outside `--cwd` or a read failure is `git_status_failed`, with the cause in `reason`. Implement mode runs no `git status`, so it works outside Git and records `dirty_baseline` as `null`. A lane write outside `files` never reaches the receipt, so acceptance runs `git diff` and `git status --porcelain` on the contract's Files, or reads the Files outside Git (SKILL.md Tier 1). If the new contract's Files hold uncommitted changes, commit them or use a slot; a rework ticket's own changes are excepted. A working directory shared under SKILL.md "Parallelism" need not be clean either.

Write the five-part spec as JSON to `.fable-advisor/pending/<slug>.json` in the target repo:

```json
{
  "objective": "…", "files": ["…"], "interfaces": "…", "constraints": "…",
  "verification": ["…shell command…"],
  "role": "worker", "tier": "crux", "basis": {"kind": "difficulty", "ref": "…"},
  "model": "gpt-6.3-astra", "effort": "high", "service_tier": "fast", "idle_timeout_sec": 600
}
```

`objective`, `files`, `interfaces` and `constraints` are required. `role`, `tier` and `basis` are labels the receipt records as written, never checked against the routing profile: an omitted `role` is `worker` in implement mode and `advisor` in report mode, an omitted `tier` is `mainstay`, and `basis` is optional at any tier, a `kind` and a `ref` string with no fixed list of kinds. `verification` may be omitted or empty in either mode; an implement run without it records no verification, and `dispatch.mjs` says the change was not verified by the runner.

Three refusals remain. `dispatch.mjs` refuses a dispatch from inside an active lane (`FABLE_LANE_ACTIVE`) and, after a codex failure it recorded, a codex dispatch during the cooldown unless `--force` is passed. The runner refuses input it cannot read or that leaves nothing to do, such as an unknown key, a value of the wrong type, a missing objective or an unreadable spec: such a spec is `spec_invalid` before the CLI starts, and `reason` states the fix. Anything else runs as meant, with one stderr line per adjustment:

- `files` or `verification` written as one string becomes a one-item array; `interfaces` or `constraints` written as an array of strings is joined with newlines. Numbers, objects and empty items are still `spec_invalid`.
- A `model`, `effort` or `service_tier` off the runner's known list passes to the CLI as written. A model off the list with no `effort` gets none, so the CLI uses its own default; the CLI's refusal of a value lands in the receipt as a lane failure.

- `model` — `gpt-6.3-astra` (default); the known list also holds the older `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6-astra`, `gpt-6.1-sol` and `gpt-6.1-terra`.
- `effort` — `model_reasoning_effort`. When omitted, the runner submits its default for a known model (`medium` for `gpt-6.3-astra`, `gpt-6.2-astra` and `gpt-6-astra`, `high` for the others); which dial a task gets is the fill table's call.
- `title` — optional; the session name the CLI's session list shows after the runner's `[车道] ` marker, the slug (the spec file's basename) when omitted. Digits, brackets and other punctuation and symbols are allowed. The runner merges line breaks and the whitespace around them into one space, cuts a title longer than 80 characters (Unicode code points) to its first 79 plus `…`, uses the slug for a blank title, and writes one stderr line when it does any of these; it rejects no title. The user is its reader. Write a title on every dispatch: in the user's language, 6 to 14 characters in Chinese, naming the object and the action in either order, with no file paths and no English boilerplate such as "Independently review"; examples: 「说明书事实与结构复核」「页面补丁移植与适配」「排查侧边栏吸顶失效」. Every other detail goes in the five parts. The runner does not check this advice.
- `service_tier` — omit for Codex's own default; `"fast"` is Codex's speed mode: about 1.5× faster at about 2.5× the ChatGPT credit consumption, with no loss of intelligence. It does not apply on API-key billing.
- `profile` — set only when the user explicitly asks for a Codex profile; the runner passes `--profile <name>` on fresh and resumed runs alike.
- `idle_timeout_sec` — the silence deadline (default 600 s) after the last event. Only silence is cut, and that path skips verification, so a lane cut here has no verification evidence.
- `timeout_sec` — an optional absolute cap on the CLI run, with no default; it does not cover the verification commands. Set it only when the current request sets a time limit; a value from a project memory or note does not count.
- `resume_session_id` — see "Rework tickets".
- `mode` — `implement` (default) or `report`; see "Report mode".

## 2. Run the runner

This skill's base directory is `<plugin-root>/skills/orchestration`, so the runner lives two levels up:

```bash
node "<plugin-root>/scripts/run-codex.mjs" --spec .fable-advisor/pending/<slug>.json --cwd "$(pwd)"
```

`run-codex.mjs --help` prints the arguments and exits 0 without running a spec.

## 3. Wait for the runner

The lane is done when the **runner process exits**, not when the event stream shows an `end` event or a sleep runs out. The evidence is the pending file disappearing or the receipt appearing under `.fable-advisor/receipts/`.

While it works, the runner keeps a running marker at `.fable-advisor/running/<spec_hash>.json`, holding its `pid` and the CLI's `session_id`, and refreshes it every 60 seconds, writing a progress line to stderr each time; a marker not refreshed for 180 seconds belongs to a dead runner. One spec has at most one runner at a time.

Never SIGKILL the runner: the CLI child runs detached and would keep editing the repo, with no receipt. A CLI lane takes no message while it runs. To correct one, stop its runner with `kill <pid>` (the marker's pid). While the CLI runs, the runner stops it and writes an `interrupted` receipt within seven seconds; once the CLI has exited, the runner first finishes the verification commands and writes the receipt their result gives. `TaskStop` on its background task force-kills shortly after and can cut off the receipt. Then delete the old pending spec, if it is still there, and queue the corrected contract with `resume_session_id` set to that receipt's session id.

The idle deadline cuts only silence, and without `timeout_sec` nothing else caps the run. While a long lane runs in the background, check it between other work by its latest progress line and the working tree's changes; a stretch with no file change is not by itself a runaway. Before stopping a lane as a runaway, read its latest output in the CLI's session record for the marker's `session_id`: `$CODEX_HOME/sessions/<YYYY>/<MM>/<DD>/rollout-<timestamp>-<session id>.jsonl` (`$CODEX_HOME` defaults to `~/.codex`). While `session_id` is `null`, do not stop the lane on a guessed record. Stop it only when that output shows it repeating itself without progress.

### Waiting through Bash

Two ways to wait, no third:

- Run the runner in the foreground and let Bash return on exit, for a ticket expected to finish well inside the Bash `timeout`.
- Run the runner itself as a background Bash call (`run_in_background: true`), then end the turn or go on with independent work; the harness wakes the session when it exits. The receipt reminder stays silent while the runner is in flight.

Only the main session waits by ending its turn. A subagent's stop returns its report, so a subagent runs the runner in the foreground.

Write no wait loop of your own (`sleep`, `while`, `until` or `pgrep`). Re-reading the output file is not a wait, and neither is `TaskOutput`.

For parallel lanes, start each runner as its own background call in one message, or run them in the foreground in one message.

The Bash `timeout` (default 10 minutes, at most 60) kills a foreground call and leaves no receipt and a stale pending spec: raise it for a long foreground ticket, and run a ticket that may outlast 60 minutes in the background, which has no deadline of its own.

## 4. Judge the receipt

The runner prints the receipt to stdout and writes it to `.fable-advisor/receipts/<spec_hash>.json`. Act on its `next_action`; `reason` gives the cause in one sentence, and both are null on `complete`. Besides `error_class` it records `codex_session_id`, the `role`, `tier` and `basis` labels, `model_used` and `effort` (values the runner submitted, not observed: cite them so), `dirty_baseline` (report mode only; `null` in implement mode), `lane_finished_at` (the reuse window's time source), `changed_files`, and for each verification command its `exit_code`, `output_tail` and `output_log` (a file with the complete output). On `complete` the runner deletes the pending spec; on any other class it stays.

The runner runs the contract's `verification` list itself after the CLI exits; that output is the contract's evidence. A `complete` receipt is evidence for its own contract, never acceptance of it or of the task.

CLI-lane acceptance = `error_class: complete`, a non-null session id, verification output you can spot-check against the working tree, **and** the diff passing the tiered acceptance in [SKILL.md](SKILL.md). A missing or non-complete receipt is not done.

The SessionStart hook deletes receipts, logs and markers under `.fable-advisor/` older than 30 days, except the receipt and verification logs of a spec still pending; copy a receipt elsewhere to keep it longer. Add `.fable-advisor/` to the target repo's `.gitignore`: receipts embed command output. Distinct pending file names are not isolation (SKILL.md "Parallelism"). An isolated contract runs with `--cwd` in a slot: a `git worktree add` directory named `wt-1`, `wt-2` …, one per concurrent writer, never named after a ticket or date. Within a task, reuse a slot with nothing left to merge: save its receipts and logs, delete leftover pending specs, then `git reset --hard <base>` and `git clean -fd` (no `-x`: ignored build caches stay); never re-create it. At the task's end, save them and remove the slot. Every isolation worktree takes a slot name, the main agent's trial merge included.

### The receipt reminder

At stop, a plugin hook (the **receipt reminder**) names each spec under `.fable-advisor/pending/` that lacks a `complete` receipt and has no fresh running marker, with the command to run it. It reminds once per spec and state in a session and never blocks. If you abandon or re-route a pending task, delete its pending file and tell the user; a listed spec this session did not queue stays as it is, and you tell the user. You still judge a receipt's content.

## Rework tickets

A rework ticket is a new five-part pending spec whose `resume_session_id` is the reworked run's `codex_session_id`; delete the reworked run's pending spec when you queue it. The runner resumes that session, so the lane keeps its context, and the receipt records `resumed_from`. Its shape and attribution follow SKILL.md "Rework tickets" and "Escalation"; a raise opens a fresh session, so its takeover spec omits `resume_session_id`. Rework continues in its original worktree, or, if that is gone and no other writer runs, as a short repair in the main directory.

The runner does not check the reuse window (the routing profile's "Session reuse windows"); SKILL.md "Session reuse" leaves that to the main agent, counting from the latest `lane_finished_at` among the session's receipts.

## Report mode

`mode: "report"` dispatches the advisor role to the GPT family without expecting a diff; `role` defaults to `advisor`, and another role is recorded as written. The CLI runs with a read-only tool set and the report preamble; `files` is the read scope and `verification` may be empty. The receipt adds `mode` and `report`, the lane's answer. A report-mode run is never `complete` when it dirtied a clean tree (`unexpected_diff`) or returned an empty answer (`empty_report`). The pending spec, receipt reminder, waiting and `resume_session_id` work as in implement mode.

## The agy runner

`run-agy.mjs` runs Gemini through `agy` in read-only `advisor` report mode in the `--cwd` workspace and detects writes from its tool events. It shares spec checks, the running marker and the failure cooldown with this runner through `runner-common.mjs`. Read [agy-lane.md](agy-lane.md) before its first run.

## Availability checks

Never pre-probe a CLI's auth state: a CLI may refresh its login only during a real run, and a user-side provider config can bypass auth. The most a pre-flight may check is installation (`which codex`); the receipt decides availability, and `codex_unavailable` triggers SKILL.md "Re-routing".
