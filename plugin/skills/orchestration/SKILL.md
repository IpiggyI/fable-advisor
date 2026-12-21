---
name: orchestration
description: "Roles (explorer / worker / advisor), tiers and lanes for delegated work. Use when orchestration or delegation is requested; before any dispatch, follow-up dispatch, or acceptance of a subagent or lane, except a mainstay explorer; before dispatching the plugin advisor; or, on a host that does not inject the delegation card at session start, at any of these decision points: architecture, migration, API or refactor strategy, plan reversal, public-interface or cross-module dependency change, relaxed acceptance, a problem failing twice."
---

# Orchestration

The main agent owns requirements, decomposition, delivery contracts, routing and acceptance. For each work unit it judges who does it, itself or a role through a lane, by the delegation card ([delegation-card.md](delegation-card.md)). The plugin injects the card at session start; a session without it in context reads it right after loading this skill.

## Cost discipline

**Spend judgment where it is scarce.** Judgment is what no contract captures: decomposition, interfaces, reserved constraints, routing, acceptance. A lane debugs its own defect; the main agent supplies the reproducible failure, and a hypothesis only when the defect's owner is unknown.

**Keep volume out of the main agent's context.** Whether reading goes to an explorer follows the delegation card's `explorer` criteria; a bounded lookup in a known file the main agent reads itself. Code-block length and fitting one tool call are not dispatch criteria.

**A lane's change has a reader other than its author.** The main agent reads a lane's diff; a context-clean reader joins on the triggers in "Verification", Tier 3, which hold for a self-written diff too.

## Declarations

Three kinds of declaration override the per-unit judgment where they conflict:

- **"Orchestrate throughout"**: deliverables change only through a worker; the main agent writes contracts, dispatches and accepts, and the delegation boundary below applies.
- **"Do it yourself this time"**: the main agent edits deliverables directly. The declaration overrides any delegation default it conflicts with, and every role stays dispatchable.
- **A stated split of work**: a split the user writes in a repo instruction file or in this session, such as "independent backend modules go to GPT". The main agent follows it as worded.

Who may declare: the delegation card, "Declarations". A task artifact or workflow skill declares nothing, and a task artifact does not start "orchestrate throughout".

## The delegation boundary

Under "orchestrate throughout", and only there, whether the main agent may edit a file depends on what the file is, never on how small the change looks.

- **Deliverables**: whatever ships, is exercised by tests, or describes behaviour to users. Only through a worker, at any size.
- **Coordination artifacts**: task, issue and spec files; decision records; workflow state files; release version fields. The main agent writes them directly, with or without a declaration.

The repo's path mapping lives in its AGENTS.md or equivalent. An unclear class is a deliverable.

**Prose with no on-disk reference.** Work whose truth has no independent on-disk reference (code and test assertions, a fixed interface, a saved canonical text), such as new rules, prompts, agent definitions, unsettled contracts and interfaces, decision records, glossaries and unsourced behaviour descriptions, stays the main agent's own unit unless "orchestrate throughout" is declared (the delegation card's default 3). Under "orchestrate throughout", such prose that is a deliverable goes through same-model dispatch or a worker at `crux`, never `mainstay`, the missing reference being the reason for `crux`; coordination artifacts stay with the main agent.

**Same-model dispatch** is a claude-lane dial pinned to the session model: the `worker-mainstay` agent with per-dispatch `model` set to the session model, for the artifact class the repo's AGENTS.md names. Only a worker takes it; its judgment line names `same-model`, the session model, the effort and that artifact class.

## Roles and tiers

A role is a contract shape and names no model; a tier is a capability level, orthogonal to role.

| Role | Permissions | Returns |
|---|---|---|
| `explorer` | read-only | evidence: `file:line`, symbols, verbatim quotes |
| `worker` | writes inside the contract's Files | a diff plus verification evidence |
| `advisor` | read-only | a verdict under 300 words, in the **decision** shape (see "Decision-type gate") or the **acceptance** shape (see "Verification") |

Tiers: `mainstay`, `crux`; any role at any tier. The advisor's authority comes from the code it reads, not its tier.

## Lanes

| Lane | Mechanism |
|---|---|
| codex lane | the GPT family through the codex runner |
| claude lane | this plugin's Claude subagents. From a Claude main agent disclose: same family (no cross-vendor review), shared Anthropic quota |
| agy lane | Gemini through the agy runner, read-only, for blind dual-track plans and other read-only contracts: [agy-lane.md](agy-lane.md) |

### Harness mechanics

Read the matching file at these events:

- In Claude Code, before the first claude-lane dispatch: [lanes-claude-code.md](lanes-claude-code.md)
- Before the first runner run: [runners.md](runners.md)
- Before a plan under the card's plan approval, or a `dispatch.mjs` run: [plan-gate.md](plan-gate.md)

Two executor-side contracts: [lane-preamble.md](lane-preamble.md) for a worker, [lane-preamble-report.md](lane-preamble-report.md) for an explorer or advisor. The runner prepends the one its `mode` names, and the plugin's `SubagentStart` hook injects the one a role-pool subagent needs. Restate neither.

**Runner specs.** `role`, `tier` and `basis` are labels the receipt records, never checked: an omitted `role` follows the mode (`worker` or `advisor`), an omitted `tier` is `mainstay`. An implement-mode spec may carry no verification; the summary then says the runner did not verify the change. Only three things are refused: a start inside a lane (`dispatch.mjs`, the agy runner), a dispatch during cooldown without `--force`, and input a runner cannot read or that leaves nothing to do; the message names the cause and the fix. Anything else runs as meant, and stderr names each adjustment.

**Reminders.** Two plugin hooks remind once and refuse nothing: after a deliverable edit under a `who=self` or missing judgment line, and at stop for a pending spec without a complete receipt. The delegation card says how to read them; the next step stays the main agent's judgment.

## Routing

**Stage 1 — (role, tier).** Role by output. Tier comes from the task's difficulty or from the ladder: new work starts in `mainstay`; an identified key difficulty or mutually constraining conditions may send a first round straight to `crux`, no usage ratio; raises follow the ladder.

Sourced prose takes its tier from how many sources it reconciles. A one-to-one sync (a single-file mirror translation, a fixed format conversion) takes the profile's usual tier. Long prose synthesised from several code files, diffs and documents, such as a version manual, goes to `crux`, the number of sources being its reason, or through same-model dispatch, never `mainstay`; its contract requires a source anchor on every behavioural statement, and the main agent checks each statement against its anchor on return.

A declared family or model only filters candidates; it sets no tier. Take the lowest tier that is not below the tier set by difficulty or the ladder and whose cell has a compatible candidate, one that fits the declaration; a user's declaration that only `crux` fits is itself the reason for `crux`. When no tier meets both, report the conflict to the user; never downgrade automatically.

**The dispatch line.** A dispatch's judgment line names role, tier, model and effort for the user; at `crux` it adds a one-sentence reason, such as the key difficulty, the failed dispatch's identifier (receipt hash, session id or agentId), the low-confidence verdict, or the user's words. A high-risk acceptance that the routing profile's "Advisor mapping" sends to the advisor's `crux` quotes that row. Dispatch prompts and follow-up messages through `SendMessage` or `resume` carry no route.

**Stage 2 — choosing inside the cell.** The first candidate is the default, at its `*` effort (else the first listed) absent declarations. The claude lane's `<role>-<tier>` agent file and the runner's scene file carry it, so a default dispatch names only role and tier. Pick another when the task falls on a specialty the profile declares for it, and pass its model and effort per dispatch. Equal fits and replacements follow the profile's lane order.

**Re-routing.** An unavailable candidate (whole lane, single candidate, or a codex runner failure before a session exists) hands its contract unchanged to another in the cell, in the profile's lane order, disclosed with any lost cross-vendor review; not a capability failure. A lane or vendor the user named is never swapped: stop and tell the user. A codex lane that a clock cut after its session started resumes within the reuse window instead, as its receipt's `next_action` says. Availability is decided by dispatch, not probes.

**Escalation — the ladder.** R1: a failed acceptance gets a rework ticket, same dial, in the same session while its reuse window and rework limit hold (past either, see "Session reuse"); a contract gap gets a corrected contract on the same terms. Unless "orchestrate throughout" is declared, a local defect whose context is already in the main thread (a type error, a symbol, a line of text) may instead be the main agent's own repair unit, with its judgment line; a defect that needs the lane's context or a wider scope still gets the rework ticket. Finishing a runner contract yourself: delete the pending contract, tell the user, and run that contract's Verification yourself; the repair gets a context-clean reader on Tier 3's triggers. R2: the rework ticket fails too, cause capability → a capability failure: raise to the next tier (`mainstay` → `crux` → user), fresh session, takeover contract (original contract, prior report, receipt). Pick its model in the `crux` cell by the task; effort names never compare across models. R3: a major execution problem (repeated tool failures, runaway, a reserved item touched) may skip the rework ticket, counting as a capability failure (next tier). Environment problems and contract gaps are not failures.

## User routing profile

Stage 2 inputs enter only as declarations.

**Persistent judgments.** The **fill table**, (role, tier) → candidate lanes and dials, and specialty notes live in [routing-profile.md](routing-profile.md), the user's routing profile. In Claude Code, read it before choosing a dial other than a default, again when it changes or slides out of context; unreadable → report the gap, assume nothing.

**Volatile state** (quota balance, deadline pressure) is declared verbally at kickoff, holds for that session only, never written to disk.

**The low-confidence escape hatch.** Ask the user before routing, with two or more reasoned options, only when declared constraints conflict on the deciding dimension, or the task is high-risk (correctness-critical or hard to reverse) and the profile is silent; once per parallel batch at most.

## The delivery contract

Lanes share none of your context. Every dispatch carries five parts:

1. **Objective**: the outcome and its acceptance criteria, not the steps
2. **Files**: for a worker, the owned scope: concrete paths, with a directory only where the contract creates new files in it; new files inside it are allowed. For an explorer or advisor, the read scope
3. **Interfaces**: shared or external contracts the result must match; may be none
4. **Constraints**: the reserved items: what must not change, choices fixed upstream, and the operations the caller keeps in its own session; these bind the lane, its subagents, and its verification commands
5. **Verification**: for a worker, the checks scoped to *this* contract's change and its callers — at least one that fails when the Objective's named behaviour is not met, never held back, the cheapest that does (an existing test, or a grep for a textual change) before new test code; the project's type check or lint when the change can break it and it is cheap — and no batch check, even one a ticket lists; for an explorer or advisor, the expected evidence or verdict shape, possibly empty

**Siblings to change together.** Before writing a contract, search out the parallel siblings of what changes: other entrances, variants, platforms or ends, themes, configuration and scripts, documentation and user-facing descriptions. Siblings that change go into the acceptance criteria and Files; siblings left unchanged go into Constraints, each with its reason. A unit the main agent does itself gets the same search.

Everything Constraints leaves open is the lane's decision. Steps are not written by default: only when an upstream decision already fixed a sequence, or as targeted direction after a failed rework ticket.

**Contract gap versus implementation choice.** A contract gap (unclear expected behaviour, conflicting requirements, a reserved interface that would have to change, no way to tell what passes) comes back as a report and gets a corrected contract. An unspecified implementation choice (internal function boundaries, an equivalent data structure, test organisation, in-scope error handling) is the lane's, neither reported nor waited on.

**Materials on disk by path.** A contract references material already on disk (an issue, spec or task file, a design document, a baseline or failure log, a prior report, a receipt) by its path and section anchor, never restated. It inlines only the acceptance criteria, reserved constraints, and the contract's own checks, naming which sections are binding.

**Rework tickets.** A new contract to the same lane, reusing its session within the reuse window and the rework limit: Objective = the defect (requirement violated, reproducible failure, expected behaviour, evidence); Files = the original scope; Verification = the smallest runnable check covering the failing cases and the fix's reach, not the whole suite. No fix inside. Grounds: `blocking` findings only (see "Finding severity"); never structural preference.

**Session reuse.** A lane session is reused only within the lane's reuse window: for a rework ticket, a corrected contract, a resumption after a clock cut, a follow-up message to a subagent, or a new ticket. The window values are in the routing profile's "Session reuse windows". The window counts from the lane's last activity, taken from a traceable time source the lanes file names; an unknown time counts as past the window. Past the window, open a fresh session at the same tier and dial; a rework ticket or corrected contract carries the defect, the original contract, the prior report and the receipt. A fresh session is not a raise, and failure counts stay unchanged. Effort never changes on reuse. The runner does not check the window; keeping to it is the main agent's call. A new ticket reuses a session only when it is in the same area, needs the shared context, uses the same dial, and falls within the window; otherwise it opens a fresh session.

**Rework limit.** One contract gets at most three attempts in one lane session: the first dispatch and two reworks. A rework ticket or a corrected contract counts as one rework; a correction sent while the lane runs does not. When the problem remains after the second rework, the next attempt opens a fresh session, even inside the window. The ladder still decides the tier: a capability failure is a raise; otherwise the fresh session opens as one past the window does (see "Session reuse").

## Parallelism

**Plan before the first dispatch.** When two or more contracts depend on each other or run at the same time, write the plan before the first dispatch, into the task artifact, or into the reply to the user when there is none. A single contract that neither depends on another nor runs alongside one needs no task artifact and no such plan; plan approval still follows the delegation card. The plan holds:

- dependencies: which ticket needs another's result, such as an interface, or edits the same file after it;
- contracts: tickets sharing files or an area go to one worker as one contract, with a deciding check and a report line per ticket, unless that outgrows one lane's context or a ticket needs another's verified result or separate authorization; the contract is accepted once, not per ticket;
- isolation: each contract's Files. Two executors, the main agent included, may share one working directory only when all four hold: their Files do not intersect; they contend for no build lock, output directory or version-control operation; neither one's Verification commands overwrite files the other is changing; no runner in read-only report mode runs there meanwhile. Otherwise each contract runs in its own `git worktree` (see the lanes file); a separate branch in a shared directory is not isolation. A single writer needs none, even in a dirty directory, unless its Files hold uncommitted changes (a rework ticket's own excepted); nor does a review after its writers exit, run where they wrote, or a batch check, run in the main directory. While a directory is shared, the main agent does not commit, stage or switch branches in it; there and in one dirty at the start, acceptance reads the lane's Files (Tier 1), never the receipt's `changed_files` or `no_diff`. A wide check meant to cover a worktree contract's changes runs after its diff is merged back;
- serial order: for any two contracts that run one after the other, the reason: a shared file, a result one needs from the other, a capacity limit, or an evidenced environment limit;
- wide checks: for each, the contracts it covers, its executor and its timing (see "Run each check once").

**Source first, then the derived parts.** When a task both settles a new rule or interface and mirrors, compiles or implements from it, the main agent writes and saves the canonical source first; the mirror sync, manual or module implementation is then delegated as a sourced unit that depends on it.

**Wait only for real dependencies.** There is no global phase barrier. Independent contracts (no shared files, no ordering dependency) launch as parallel lanes in a single message; sequential chains and single-file surgery stay serial. A contract launches once the contracts it needs are accepted and its deciding check is ready, and waits for a wide check only when it needs a result only that check can prove. One contract's acceptance, rework and checks never hold back an independent contract's dispatch.

Commits split only at authorization or rollback boundaries, separately from acceptance. A question to the user about commit granularity offers per-contract commits.

## Decision-type gate

The decision types, and the value changes excluded from them, are listed in the delegation card, "Decision-type gate". The list binds any main agent at any tier.

Where each item goes: the first three to a plan the user approves ([plan-gate.md](plan-gate.md)), with the blind dual track when the main agent judges it worthwhile or the user names it; relaxed acceptance to the user, who approved the criteria; the same problem failing twice to a context-clean plugin `advisor` that reviews the diagnosis under a read-only contract carrying the evidence of both failures. That consult takes the **decision** shape: pass the decision, constraints, and options; the advisor reads the code itself. Act on the verdict or surface the disagreement; never silently ignore it.

## Verification

Reports are claims, not evidence; the object of review is the contract, and accepting one closes that contract, not the task. Three tiers:

1. **Tier 1 — every lane by default.** Check the contract criterion by criterion against three things: the report's claim for each acceptance criterion; the lane's check evidence (command, exit code, output tail, spot-checked against the working tree); and the path-scoped `git diff <file>` of the files that carry the Objective's behaviour, plus the new untracked files inside the contract's Files that `git status --porcelain -- <Files>` lists; outside Git, the Files themselves. Tests prove the assertions they cover, not the whole contract: a diff that implements other behaviour fails acceptance even when every check passes. When that diff is too large to read, an advisor reads it; the main agent checks that criteria, evidence and conclusions correspond one to one, and reads the hunks the advisor flags. A full unscoped `git diff` never enters the main agent's context. A lane's own review or acceptance pass is a claim; reuse its command output instead of re-running it, and spend acceptance on what the lane could not see: other contracts, environments it lacked, batch checks.
2. **Tier 2 — specific doubt.** On a specific doubt from the report, stat, or verification output, read the path-scoped `git diff <file>` of any further file it points to. When the lane authored the acceptance test, read it: it is part of the claim, not evidence.
3. **Tier 3 — a context-clean reader.** Add one when the user asks for independent review, or when the checks cannot rule out a specific, costly error, such as deleting the wrong data, touching accounts or an irreversible external write; tell the reader which real operation could hurt whom. This holds for a lane's diff and a self-written one alike; a GPT `worker`'s everyday change gets Tiers 1 and 2 from the main agent. The reader is the plugin advisor in its acceptance shape (context-clean, read-only, reads the diff plus the receipt, or for a self-written diff the main agent's verification output) and returns a verdict plus flagged hunks; read only those. Context-clean and cross-vendor are separate conditions: cross-vendor is required only when the user names it, and when that lane is unavailable the main agent stops and tells the user. The acceptance dial comes from the routing profile's "Advisor mapping". A GPT review goes through `dispatch.mjs --scene review` ([plan-gate.md](plan-gate.md)). A claude-lane advisor sent through `Agent` replies with the verdict and no receipt file, and runs no commands: pass it the path-scoped diff as a file. A verdict is still a claim; the main agent keeps final judgment.

**Hand-back.** Reporting a lane's result to the user, state three things separately: whether the run completed, whether verification passed, and the review verdict. `dispatch.mjs` prints the first two as its `run:` and `verification:` lines, and for `plan` and `review` the verdict as `verdict:`.

**Finding severity.** The main agent grades every acceptance finding, the advisor's and its own in Tier 1, as `blocking`, `suggestion` or `rare` by the rules in [lane-preamble-report.md](lane-preamble-report.md), "Answer"; a reviewer's label and verdict are claims. Before fixing a finding or writing a rework ticket, write one sentence: what a real user meets, and how often. A finding the main agent decides must be fixed is `blocking`. A `suggestion` goes into the reply or task artifact, or becomes a new unit; a `rare` finding is listed, never fixed.

**Review rounds.** Only `blocking` findings enter a rework ticket, start another round and count toward the same spot; a round with no unfixed `blocking` finding passes and ends review, and a finding graded earlier keeps its grade. Tier 3 gives one contract, or one self-written unit, at most two advisor acceptance rounds; when the second round still has `blocking` findings, the main agent stops and gives the user them and the options: accept with the known problems, continue the rework, or change the plan. When one code spot or mechanism has `blocking` findings in two consecutive rounds, R1 rework included, stop patching: delete or revert it, simplify it once without new special cases, or ask the user, always when approved behaviour would change. The rework limit counts separately.

**Run each check once.** A contract's check list has one evidence run, made by whoever the lane's file names; after it, no one repeats the list to close. A wide check is a batch check: the full suite, a render or browser check, an end-to-end suite, a full build or package, a check sharing costly setup (a service, browser, device or build) with other contracts' checks, and the main agent's own render or manual checks. It runs once, after the contracts it covers are accepted and every lane writing into its scope has exited, with its whole output in a file that failures are read from, not a truncated tail. After a rework of a failure it found, the failing test files run first, and the wide check runs again once after the batch's last rework lands. It holds back only the work that needs its result. A batch holds as many contracts as one failing run can attribute; a failure reworks the contract traced as its cause, and an untraceable failure means the batch is split smaller. Record batch checks once as passed, failed or pending, with output, in the task artifact or, without one, the reply; failed or pending, a check left unrun by an early stop included, means not done unless the user waives it. The main agent may hand a batch's execution to a lane; the verdict stays its own. Evidence holds while the code, dependencies, inputs and environment behind it hold; a change to any of them means the wide check runs again, a changed role or session does not.

"Should work", "tests should pass", or an acceptance with no command output behind it means not done.
