---
name: orchestration
description: "Roles (explorer / worker / advisor), tiers, lanes and posture for delegated work. Use when orchestration or delegation is requested; before any dispatch, follow-up dispatch, or acceptance of a subagent or lane, except a mainstay explorer; before dispatching the plugin advisor; or, on a host that does not inject the delegation card at session start, at any of these decision points: architecture, migration, API or refactor strategy, plan reversal, public-interface or cross-module dependency change, relaxed acceptance, a problem failing twice."
---

# Orchestration — roles, tiers, lanes, posture

The main agent, whatever model runs it, owns requirements, decomposition, delivery contracts, routing, and acceptance. A dispatch is a role at a tier through a lane. For each work unit the main agent judges who does it, itself or a role through a lane, by the delegation card ([delegation-card.md](delegation-card.md)); a declared posture (see "Posture") overrides that judgment where they conflict. The plugin injects the card at session start; a host that does not run that hook reads it right after loading this skill. The card is the one rule source for the delegation defaults, the `explorer` criteria and the decision-type gate list.

## Cost discipline — the prime directive

**Spend judgment where it is scarce.** Judgment is what no contract captures: decomposition, interfaces, reserved constraints, routing, acceptance. A lane debugs its own defect; the main agent supplies the reproducible failure, and a hypothesis only when the defect's owner is unknown.

**Keep volume out of the main agent's context.** Whether reading goes to an explorer follows the delegation card's `explorer` criteria; a bounded lookup in a known file the main agent reads itself. Code-block length and fitting one tool call are not dispatch criteria.

**Every correctness-critical deliverable change has a reader other than its author.** A lane's diff is read by the main agent or an advisor; a correctness-critical diff the main agent wrote itself gets Tier 3 acceptance (see "Verification"); a self-written, self-accepted correctness-critical change has left the review chain.

## Posture

Posture is the main agent's relation to deliverables, and only a declaration sets it. Two postures, differing in exactly one rule:

- **Orchestrating posture**, declared as "orchestrate throughout": deliverables change only through a worker; the main agent (the architect, in this posture) writes contracts, dispatches, accepts. Every orchestrating rule holds, the delegation boundary below included.
- **Implementing posture**, declared as "do it yourself this time": the main agent may edit deliverables directly. The declaration overrides any delegation default it conflicts with.

Every role is dispatchable in both; implementing never means "no dispatches".

**Declarations.** A posture comes only from three sources: the user in this session; the dispatcher's contract; a declaration written in a repo instruction file (AGENTS.md, CLAUDE.md or equivalent). Workflow skills (an implement, TDD or debugging skill, for example) and task artifacts declare no posture: the workflow skill decides how the work is done, the delegation card decides who does it. With no declaration, the main agent judges each work unit by the delegation card.

Posture is relative to a dispatch: a lane is implementing for its own contract and orchestrating toward any subagents it spawns. Depth is not limited.

## The delegation boundary — by artifact class

In a declared orchestrating posture, and only there, whether the architect may edit a file depends on what the file is, never on how small the change looks.

- **Deliverables**: whatever ships, is exercised by tests, or describes behaviour to users. Only through a worker, at any size; a one-line fix is no exception.
- **Coordination artifacts**: task, issue and spec files; decision records; workflow state files; release version fields. The main agent writes them directly, with or without a declared posture.

The repo's path mapping lives in its AGENTS.md or equivalent. An unclear class is a deliverable.

**Prose with no on-disk reference.** A lane starts from a blank context and reads only its contract and the disk. New rules, system and skill prompts, agent definitions, unsettled contracts and interfaces, decision records, glossaries, and user-facing behaviour descriptions with no source draft have their truth only in the main thread, so a lane writing them can only guess. Work with no independent on-disk reference (code and test assertions, a fixed interface, a saved canonical text) is therefore not delegated unless "orchestrate throughout" is declared: it is the main agent's own unit (the delegation card's default 3), and a self-written change to a key behavioural rule gets Tier 3 acceptance by a cross-vendor plugin `advisor`. Under a declared orchestrating posture, such prose that is a deliverable goes through same-model dispatch or a worker at `crux` or above, never `mainstay` (a first round at `crux` takes basis `key-difficulty`; raises follow the ladder); coordination artifacts stay with the main agent.

**Same-model dispatch** is a dial of the claude lane: the model is pinned to the session model. The repo's AGENTS.md names the artifact class it serves. Only a worker takes it; its route is tier `same-model` with basis kind `same-model`, and the ref names that artifact class. Claude Code: a `worker-*` agent with per-dispatch `model` set to the session model.

## Roles and tiers

A role is a contract shape (input, permissions, output) and names no model; a tier is a capability level, orthogonal to role.

| Role | Permissions | Returns |
|---|---|---|
| `explorer` | read-only | evidence: `file:line`, symbols, verbatim quotes |
| `worker` | writes inside the contract's Files | a diff plus verification evidence |
| `advisor` | read-only | a verdict under 300 words, in two request shapes: **decision** (before committing: decision, constraints, options) or **acceptance** (after: contract, diff, receipt → criteria met?; for a diff the main agent wrote itself, its own verification output stands in for the receipt) |

Tiers: `mainstay`, `crux`, `rescue`; any role at any tier. Tiers split by role, model and effort: a tier is a set of dials for each role, and one model can sit in different tiers at different efforts. Most work ends in `mainstay`; `rescue` is rare. A raise (ladder R2) runs under a takeover contract: contract shape, not tier. The advisor's authority comes from the code it reads, not its tier.

## Lanes

A lane answers how a vendor is reached; roles and tiers answer what is dispatched.

| Lane | Mechanism |
|---|---|
| codex lane | the GPT family through the codex runner; model and effort selectable from its whitelist |
| claude lane | Claude subagents, one agent file per (role, effort): effort comes only from that file, the per-dispatch `model` picks the fill. No external CLI. From a Claude main agent disclose: same family (no cross-vendor review), shared Anthropic quota |
| handoff lane | the user carries a spec file to a harness of their own; see [handoff-lane.md](handoff-lane.md) |

### Harness mechanics

Identify the harness by the host you run in and its tools' parameter structure, never by one tool name or a `model` parameter's presence. Read the matching file at these events:

- In Claude Code, before the first claude-lane dispatch: [lanes-claude-code.md](lanes-claude-code.md)
- Before the first runner run: [runners.md](runners.md)
- In any other host, before the first dispatch: [lanes-other-hosts.md](lanes-other-hosts.md). Another host is one that loads this skill and is not Claude Code, including one that imports Claude Code settings or plugins but runs differently.

Two executor-side contracts: [lane-preamble.md](lane-preamble.md) for a worker, [lane-preamble-report.md](lane-preamble-report.md) for an explorer or advisor. Runners prepend the one `mode` names; an other-host dispatch points at the one its role needs. Restate neither.

## Routing — two stages

**Stage 1 — (role, tier).** Role by output. Tier comes from the task's difficulty or from the ladder: new work starts in `mainstay`; an identified key difficulty or mutually constraining conditions may send a first round straight to `crux`, no usage ratio; a first-round `rescue` only by user declaration; raises follow the ladder.

Sourced prose takes its tier from how many sources it reconciles. A one-to-one sync (a single-file mirror translation, a fixed format conversion) takes the profile's usual tier. Long prose synthesised from several code files, diffs and documents, such as a version manual, goes to `crux` with basis `key-difficulty`, or through same-model dispatch, never `mainstay`; its contract requires a source anchor on every behavioural statement, and the main agent checks each statement against its anchor on return.

A declared family or model only filters candidates; it sets no tier. Take the lowest tier that meets three conditions: it is not below the tier set by difficulty or the ladder; its cell has a compatible candidate, one that fits the declaration; it is admissible, meaning the dispatch has a basis of a kind that tier accepts for the role (`mainstay` needs none). A user's model or family declaration admits `crux` as basis `user-declaration`, with the user's words as ref; it never admits `rescue`. When no tier meets all three, report the conflict to the user; never downgrade automatically.

**The route.** Every dispatch states its route: role, tier and dial, plus a basis above `mainstay`, in the route-line form below. A message to an existing session through `SendMessage` or `resume` states it too. Basis kinds by role and tier:

| Role | `crux` | `rescue` |
|---|---|---|
| worker, explorer | `key-difficulty`, `failure`, `user-declaration` | `failure`, `user-declaration` |
| advisor | `low-confidence`, `user-declaration` | `user-declaration` |

A basis carries a non-empty ref: the difficulty for `key-difficulty`; the failed dispatch's identifier (receipt hash, session id or agentId) for `failure`; the low-confidence verdict for `low-confidence`; the user's own words for `user-declaration`. A high-risk acceptance, which the routing profile's "Advisor mapping" sends to the advisor's `crux`, takes basis `user-declaration` with a ref quoting that high-risk row, because the profile records the user's declared values. Same-model dispatch has its own route (see "The delegation boundary"). The route is checked mechanically where the lanes file says. The check verifies that a basis is present and well formed, not that it is true; its truth stays the main agent's judgment.

**The route line.**

```
Route: role=<explorer|worker|advisor> tier=<mainstay|crux|rescue|same-model> dial=<model>[<effort>] basis=<kind> ref=<text to end of line>
```

- `dial` is one concrete dial in the profile's notation, such as `opus-5-5[medium]`, never a cell's list of efforts.
- At `mainstay`, omit `basis` and `ref`. Above it, `basis` is a kind the table above accepts for the role and tier, and `ref` runs to the end of the line.
- Same-model dispatch writes `role=worker tier=same-model` and `basis=same-model`, with `ref` naming the artifact class.

For example, `Route: role=explorer tier=mainstay dial=haiku-5-5[medium]`, or `Route: role=worker tier=crux dial=opus-5-5[medium] basis=key-difficulty ref=three interfaces constrain each other`.

**Stage 2 — choosing inside the cell.** The first candidate is the default, at its `*` dial absent declarations. Pick another when the task falls on a specialty the profile declares for it (price counts). Equal fits and replacements follow the profile's lane order. In any other host, [lanes-other-hosts.md](lanes-other-hosts.md) replaces this stage.

**Re-routing.** An unavailable or timed-out candidate (whole lane, single candidate, or codex runner start failure) hands its contract unchanged to another in the cell, in the profile's lane order, disclosed; not a capability failure. The codex lane down → the claude lane, stating any lost cross-vendor review. Availability is decided by dispatch, not probes. In any other host, re-routing follows [lanes-other-hosts.md](lanes-other-hosts.md).

**Escalation — the ladder.** R1: a failed acceptance gets a rework ticket, same dial, in the same session while its reuse window and rework limit hold; a contract gap gets a corrected contract on the same terms; past the window or the limit, see "Session reuse". Without a declared orchestrating posture, a local defect whose context is already in the main thread (a type error, a symbol, a line of text) may instead be repaired by the main agent as a new unit, with its judgment line; under that posture the repair goes to a worker. A defect that needs the lane's context or a wider scope still gets the rework ticket. Finishing a runner contract yourself follows the receipt gate's re-route path: delete the pending contract, tell the user, and run that contract's Verification yourself; a correctness-critical repair gets Tier 3 acceptance. R2: the rework ticket fails too, cause capability → a capability failure: raise to the next tier (`mainstay` → `crux` → `rescue` → user), fresh session, takeover contract (original contract, prior report, receipt). Pick its model by the task, not below the failed model in the profile's ranking unless no other candidate exists; the same model must raise effort; effort names never compare across models. R3: a model is raised at most once, counted by full model id. R4: a major execution problem (repeated tool failures, runaway, a reserved item touched) may skip the rework ticket, counting as a capability failure (next tier). Environment problems and contract gaps are not failures. A task started in `crux` reaches `rescue` after one failure there; a `rescue` failure goes to the user. In any other host, R2's model choice and R3's count follow [lanes-other-hosts.md](lanes-other-hosts.md).

## User routing profile

Stage 2 inputs enter only as declarations.

**Persistent judgments.** The **fill table**, (role, tier) → candidate lanes and dials, and specialty notes live in [routing-profile.md](routing-profile.md), the user's routing profile shipped with this skill. In Claude Code, read it before the first model assignment, again when it changes or slides out of context; unreadable → report the gap, assume nothing. Any other host does not read it and follows [lanes-other-hosts.md](lanes-other-hosts.md). A `dial` is written `model[a*, b, c]`: that model's efforts available in the cell, `*` the default, else the first listed; a model without an effort dimension is written bare.

**Volatile state** (quota balance, deadline pressure) is declared verbally at kickoff, holds for that session only, never written to disk.

**The handoff declaration** (per task or session) alone makes the handoff lane selectable in stage 2; the main agent may suggest it for large, fully-specified, non-urgent work; suggesting never routes.

**The low-confidence escape hatch.** Ask the user before routing, with two or more reasoned options, only when declared constraints conflict on the deciding dimension, or the task is high-risk (correctness-critical or hard to reverse) and the profile is silent; once per parallel batch at most.

## The delivery contract

Lanes share none of your context. Every dispatch carries five parts:

1. **Objective**: the outcome and its acceptance criteria, not the steps
2. **Files**: for a worker, the owned scope: concrete paths, with a directory only where the contract creates new files in it, because Files decides which contracts can run at the same time; new files inside it are allowed. For an explorer or advisor, the read scope
3. **Interfaces**: shared or external contracts the result must match; may be none
4. **Constraints**: the reserved items: what must not change, choices fixed upstream, and the operations the caller keeps in its own session; these bind the lane, its subagents, and its verification commands
5. **Verification**: for a worker, the checks scoped to *this* contract's change and its callers — at least one that fails when the Objective's named behaviour is not met, never held back, the cheapest that does (an existing test, or a grep for a textual change) before new test code; the project's type check or lint when the change can break it and it is cheap — and no batch check, even one a ticket lists; for an explorer or advisor, the expected evidence or verdict shape, possibly empty

**Siblings to change together.** Before writing a contract, take what is to change as the reference and search out its parallel siblings: other entrances, variants, platforms or ends (desktop and mobile, for example), themes (light and dark, for example), configuration and scripts, documentation and user-facing descriptions. Siblings that change with it go into the Objective's acceptance criteria and into Files; siblings left unchanged go into Constraints, each with its reason. A unit the main agent does itself gets the same search.

Everything Constraints leaves open is the lane's decision. Steps are not written by default: only when an upstream decision already fixed a sequence, or as targeted direction after a failed rework ticket.

**Contract gap versus implementation choice.** A contract gap (unclear expected behaviour, conflicting requirements, a reserved interface that would have to change, no way to tell what passes) comes back as a report and gets a corrected contract. An unspecified implementation choice (internal function boundaries, an equivalent data structure, test organisation, in-scope error handling) is the lane's, neither reported nor waited on.

**Materials on disk by path.** A contract references material already on disk (an issue, spec or task file, a design document, a baseline or failure log, a prior report, a receipt) by its path and section anchor, never restated. It inlines only the acceptance criteria, reserved constraints, and the contract's own checks, naming which sections are binding. The main agent neither restates nor re-plans.

**Rework tickets.** A new contract to the same lane, reusing its session within the reuse window and the rework limit: Objective = the defect (requirement violated, reproducible failure, expected behaviour, evidence); Files = the original scope; Verification = the smallest runnable check covering the failing cases and the fix's reach, not the whole suite. No fix inside. Grounds: `blocking` findings only (see "Verification"); never structural preference. A `suggestion` goes into the reply or the task artifact, or becomes a new unit: the main agent's own without a declared orchestrating posture, a worker's under it.

**Session reuse.** A lane session is reused only within the lane's reuse window: for a rework ticket, a corrected contract, a resumption after a clock cut, a follow-up message to a subagent, or a new ticket. The window values are in the routing profile's "Session reuse windows". The window counts from the lane's last activity, taken from a traceable time source the lanes file names; an unknown time counts as past the window. Past the window, open a fresh session at the same tier and dial; a rework ticket or corrected contract carries the defect, the original contract, the prior report and the receipt. A fresh session is not a raise, and failure counts stay unchanged. Effort never changes on reuse. Exception: to reuse a session past its window, the dispatch note names the observable state or evidence only the old session holds, lists the disk materials and logs checked, says why a handoff cannot preserve it, gives the concrete steps and cost of rebuilding it, and discloses that the cold-cache input cost is accepted; "the old session knows the code" or "a handoff is tedious" does not qualify. A new ticket reuses a session only when it is in the same area, needs the shared context, uses the same dial, and falls within the window; otherwise it opens a fresh session.

**Rework limit.** One contract gets at most three attempts in one lane session: the first dispatch and two reworks. A rework ticket or a corrected contract counts as one rework; a correction sent while the lane runs does not. When the problem remains after the second rework, the next attempt opens a fresh session, even inside the window, because more turns on that context no longer pay for themselves; the past-window exception does not lift this limit. The ladder still decides the tier: a capability failure is a raise; otherwise the fresh session stays at the same tier and dial and carries the defect, the original contract, the prior report and the receipt. The fresh session is not a raise, and failure counts stay unchanged.

## Parallelism

**Plan before the first dispatch.** When two or more contracts depend on each other or run at the same time, write the plan before the first dispatch, into the task artifact, or into the reply to the user when there is none. A single contract that neither depends on another nor runs alongside one needs no task artifact and no plan: write its pending contract (runner) or dispatch it (claude lane) directly. The plan holds:

- dependencies: which ticket needs another's result, such as an interface, or edits the same file after it;
- contracts: tickets sharing files or an area go to one worker as one contract, with a deciding check and a report line per ticket, unless that outgrows one lane's context or a ticket needs another's verified result or separate authorization; the contract is accepted once, not per ticket;
- isolation: each contract's Files. Two executors, the main agent included, may share one working directory only when all four hold: their Files do not intersect; they contend for no build lock, output directory or version-control operation; neither one's Verification commands overwrite files the other is changing; no runner in read-only report mode runs there meanwhile. Otherwise each contract runs in its own `git worktree` (see the lanes file); a separate branch in a shared directory is not isolation. While a directory is shared, the main agent does not commit, stage or switch branches in it, and acceptance reads the lane's Files directly: their path-scoped `git diff` plus the new untracked files that `git status --porcelain -- <Files>` lists, never the receipt's `changed_files` or `no_diff`, because both count every change in the working directory;
- serial order: for any two contracts that run one after the other, the reason: a shared file, a result one needs from the other, a capacity limit, or an evidenced environment limit;
- wide checks: for each, the contracts it covers, its executor and its timing (see "Run each check once").

**Source first, then the derived parts.** When a task both settles a new rule or interface and mirrors, compiles or implements from it, the main agent writes and saves the canonical source file or interface definition first. The mirror sync, the manual or the module implementation is then delegated as a sourced unit that depends on it.

**Wait only for real dependencies.** There is no global phase barrier. Independent contracts (no shared files, no ordering dependency) launch as parallel lanes in a single message; sequential chains and single-file surgery stay serial. A contract launches as soon as the contracts it needs are accepted and its deciding check is ready; it does not wait for unrelated contracts. It waits for a wide check only when the result it needs is one only that check can prove. The acceptance, rework and checks of one independent contract never hold back another's dispatch.

Commits split only at authorization or rollback boundaries, separately from acceptance. A question to the user about commit granularity offers per-contract commits.

For high-stakes work, race two fills on one contract and pick the stronger diff; two fills from families other than the main agent's buy a *third* perspective for one extra lane's cost. Two fills of one contract in one working tree overwrite each other; a race isolates each fill's working directory and execution records (see the lanes file).

## Decision-type gate

The decision types that require an advisor consult, and the value changes excluded from them, are listed in the delegation card, "Decision-type gate". The list binds any main agent, at any tier, with or without a declared posture.

A consult takes the **decision** shape: pass the decision, constraints, and options; the advisor reads the code itself. When the host provides its own `advisor` tool, the consult uses it; on a host without one, it dispatches the plugin advisor. The **acceptance** shape and any cross-vendor opinion use the plugin advisor, because it starts context-clean, reads the diff and the receipt, and can come from another vendor, while the host's tool reads the whole session and stays in one family. The acceptance shape arrives through Verification's Tier 3, never by step count. Act on the verdict or surface the disagreement; never silently ignore it. No mechanical enforcement, no per-diff review.

## Verification

Reports are claims, not evidence; the object of review is the contract, and accepting one closes that contract, not the task. Three tiers:

1. **Tier 1 — every lane by default.** Check the contract criterion by criterion against three things: the report's claim for each acceptance criterion; the lane's check evidence (command, exit code, output tail, spot-checked against the working tree); and the path-scoped `git diff <file>` of the files that carry the Objective's behaviour, found through `git diff --stat`, plus the new untracked files inside the contract's Files, which `git diff` does not show and `git status --porcelain -- <Files>` lists. Tests prove the assertions they cover, not the whole contract: a diff that implements other behaviour fails acceptance even when every check passes. When that diff is too large to read, an advisor reads it; the main agent checks that criteria, evidence and conclusions correspond one to one, and reads the hunks the advisor flags. A full unscoped `git diff` never enters the main agent's context. A lane's own review or acceptance pass is a claim; reuse its command output instead of re-running it, and spend acceptance on what the lane could not see: other contracts, environments it lacked, batch checks.
2. **Tier 2 — specific doubt.** On a specific doubt from the report, stat, or verification output, read the path-scoped `git diff <file>` of any further file it points to. When the lane authored the acceptance test, read it: it is part of the claim, not evidence.
3. **Tier 3 — correctness-critical work, including a correctness-critical diff the main agent wrote itself; same-family diffs; and the user asking for review.** The plugin advisor in its acceptance shape (context-clean, read-only, reads the diff plus the receipt, or for a self-written diff the main agent's verification output) returns a verdict plus flagged hunks; read only those. Prefer a cross-vendor fill for a same-family or self-written diff. The acceptance dial comes from the routing profile's "Advisor mapping", which raises the tier for diffs touching high-risk files; that dispatch's basis is in "The route". A verdict is still a claim; the main agent keeps final judgment.

**Finding severity.** Every acceptance finding, the advisor's and the main agent's own in Tier 1, is `blocking` or `suggestion`. A finding is `blocking` when it names a concrete trigger path (which input, which state, which steps) and its consequence is one of these: a violated acceptance criterion or reserved constraint; verification the contract requires is missing; data lost or corrupted; a wrong computed result; privilege escalation or an authentication bypass; a wrong external side effect (a message sent, data written to an external system); a crash or a failed release. Every other finding is a `suggestion`. Only `blocking` findings fail acceptance and enter a rework ticket.

**Two review rounds.** Tier 3 gives one contract, or one self-written unit, at most two advisor acceptance rounds. When the second round still has `blocking` findings, the main agent stops and gives the user the remaining `blocking` findings and the options: accept with the known problems, continue the rework, or change the plan. The rework limit counts separately.

**Run each check once.** A contract's check list has one evidence run, and the lane's file names who makes it. When the runner makes it, the lane's own runs come before it: before it exits, the lane runs each listed command it has not seen pass since its last relevant edit. After the evidence run, no one repeats the list to close. The list keeps that contract's deciding checks. A wide check is a batch check: the full suite, a render or browser check, an end-to-end suite, a full build or package, a check that shares costly setup (a service, browser, device or build) with other contracts' checks, and the main agent's own render or manual checks. Each wide check runs once, after the contracts it covers land and are accepted and every lane writing into its scope has exited. Its whole output goes to a file, and failures are read from that file, not from a truncated tail. After a rework of a failure it found, the failing test files run first; the wide check runs again once, after the batch's last rework lands. It holds back only the work that needs its result. A batch holds as many contracts as one failing run can attribute; a failure reworks the contract traced as its cause, and a failure that cannot be traced to one contract means the batch is split smaller. Record batch checks once as passed, failed or pending, with output: in the task artifact, or in the reply to the user when there is none; failed or pending, a check left unrun by an early stop included, means the task is not done unless the user waives it. The main agent may hand a batch's execution to a lane; the verdict stays its own. Evidence holds as long as the code, dependencies, inputs and environment behind it hold: a later change to any of them invalidates it, and the wide check runs again; a changed role or session is not a reason to re-run. [runners.md](runners.md), "The batch scheduler", says when a scheduler wide check counts as this batch check.

"Should work", "tests should pass", or an acceptance with no command output behind it means not done.
