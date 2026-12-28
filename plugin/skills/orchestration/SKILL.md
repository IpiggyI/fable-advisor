---
name: orchestration
description: "Rules for delegated work beyond one plain dispatch. Use when two or more writers run in parallel, when a worker's result needs rework, or when a dispatch or runner failed or looks stuck."
---

# Orchestration

The delegation card covers a plain dispatch. Models and efforts are in [routing-profile.md](routing-profile.md); `node "<plugin root>/scripts/dispatch.mjs" --help` lists every option.

## The contract

A lane sees only its contract and the disk.

1. **Objective**: the outcome and its acceptance criteria, not the steps. Mark a guess "to verify": the worker may disprove it and carry on. It takes every other fact and decision as settled, and stops if the work requires overturning one.
2. **Files**: the paths a worker may change, or none; for a reader, the read scope.
3. **Interfaces**: what the result must match; may be none.
4. **Constraints**: what must not change, and the operations you keep for yourself.
5. **Verification**: the cheapest check that fails when the Objective is not met. Full suites and full builds stay with you.

Point to material on disk by path instead of restating it. Search first for siblings that change together (other entrances, platforms, themes, documentation) and put each one in Files or, with a reason, in Constraints. What Constraints leaves open is the worker's choice.

## Declarations

- **"Orchestrate throughout"**: whatever ships, is tested or describes behaviour to users changes only through a worker, at any size. You still write task files, decision records and version fields.
- **"Do it yourself this time"**: you edit directly; readers and reviewers stay available.

## Parallel writers

Independent parts start together in one message; a part starts once the result it needs is accepted. Settle and save a shared interface or rule before sending out what derives from it.

Two writers, you included, never share files. They may share one working directory only when all of these hold:

- no build lock, output directory or version-control operation is shared;
- neither one's checks overwrite files the other is changing;
- no read-only runner runs there meanwhile.

Otherwise give each writer a worktree: `git worktree add` a directory named `wt-1`, `wt-2` and so on, and point Files, checks and `--cwd` into it. Reuse it within the task: save its receipts, delete leftover pending specs, then `git reset --hard <base>` and `git clean -fd`, once nothing in it is left to merge. Remove it at the end. A single writer or a review needs no worktree.

While a directory is shared, do not commit, stage or switch branches in it, and accept from the diff of the contract's Files, not from the receipt's `changed_files`. Run a full suite or build once, after every writer has exited and its change is merged.

## Accepting a result

A report is a claim. Check each acceptance criterion against the check output and `git diff <file>` of the files that carry the behaviour; passing checks prove only what they assert. Without command output, it is not done. Tell the user separately whether the run completed, whether the checks passed and what the review said.

## Rework

- Only findings you grade `blocking`, by "Findings" in [scenes/review.md](scenes/review.md), go back. Write each as the violated requirement, how to reproduce it and the expected behaviour, not as a fix. A small defect whose context you already hold, fix yourself.
- Continue the same session while its last activity is under one hour old: `SendMessage` to a subagent's `agentId`, or `--resume <session id>`. After that, start a fresh session with the contract, the last report and the defect. Keep the model and effort when you continue.
- Two rounds of rework at most, and two rounds of review. Then, if the cause is capability, start a fresh session at `crux`; if `crux` fails, or approved behaviour would have to change, give the user the problem and the options.
- When one spot has `blocking` findings in two rounds running, stop patching: revert it, simplify it once, or ask the user.
- When the same problem fails twice, have a context-clean reader check the diagnosis before a third try: `fable-advisor:advisor`, or `--scene review` with both failures in the objective.
- A worker that stopped because a stated fact or decision was wrong is not done, whatever its checks say: check its evidence, decide that point, then send a new contract to a fresh session.
- An environment problem or a gap in the contract is no failure of the worker: fix it and send the contract again.

## Failed or stuck dispatch

- Follow the receipt's `next_action`. Do not swap a model or vendor the user named; stop and say so.
- Run a runner as its own background Bash call, then end the turn or do other work; the harness wakes you when it exits. Do not poll with `sleep`, `while`, `until` or `pgrep`. A subagent runs it in the foreground instead, because ending its turn returns its report.
- Never SIGKILL a runner, and do not use `TaskStop` on it: its CLI keeps editing with no receipt. To stop or correct one, `kill <pid>` with the pid in `.fable-advisor/running/<spec_hash>.json`, wait for its receipt, then queue the corrected contract with `--resume`.
- A quiet stretch is not a stuck run: the runner cuts 600 seconds of silence itself. Stop it earlier only when its output repeats without progress.
- Delete the pending spec of work you drop or send elsewhere, and tell the user.
- A running subagent takes a correction through `SendMessage` at its next tool call.
- Receipts hold command output, so keep `.fable-advisor/` in the target repo's `.gitignore`.
