# Fable Advisor

**A role pool with per-unit delegation judgment. Any model can run the main agent.**

Claude Code lets the session and its subagents run on different models. This plugin is a **role pool**: three roles (`explorer` / `worker` / `advisor`) at two tiers (`mainstay` / `crux`), reached through three lanes named by mechanism. The main agent — whichever model is running the session — owns requirements, decomposition, delivery contracts, routing, and acceptance.

For each work unit (a ticket, a change within one module, a wide read, a repair after a lane hands back) the main agent judges who does it: itself, or a role through a lane. Units may mix in one session. The **delegation card** is the one rule source; the plugin injects it at session start through a SessionStart hook, which skips sessions whose `CLAUDE_CODE_ENTRYPOINT` starts with `sdk-`. It sets three delegation defaults:

- A self-contained module with a fixed interface, unrelated to UI (backend, algorithms, data, performance): a `worker` on the `codex` lane, with the main agent setting interface and acceptance. Work that spans backend and UI is split by layer.
- Reading that is wide, can run independently in parallel, or whose conclusion alone belongs in the main thread: an `explorer`.
- Two or more independent parallelizable parts: delegate. Work with no on-disk reference (new rules, prompts, unsettled contracts) stays with the main agent, which saves it before delegating the code and tests derived from it.

Few-dozen-line edits to existing logic, review fixes and page-coupled UI stay with the main agent. At the start of each unit it writes a **judgment line** for the user, `Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`; a dispatch's line also names tier, model and effort, with a reason at `crux`. The line is no precondition for any action: after a deliverable edit under a `who=self` or missing line, a plugin hook reminds the main agent once, and the main agent re-routes, handles the unit, or says why in one sentence and goes on.

New features, changes across two or more modules and work that dispatches the GPT lane also pass **plan approval**: the main agent presents a plan with a `Unit:` assignment table, asks for approval as a multiple-choice question, and edits deliverables only after the user approves it (see "Plan approval" below).

Three kinds of **declaration** override that judgment where they conflict, and only three sources make one: the user in this session, the dispatcher's contract, or a repo instruction file. "Orchestrate throughout" means deliverables change only through a worker; "do it yourself this time" lets the main agent edit deliverables directly; a stated split of work, such as "independent backend modules go to GPT", is followed as worded. Workflow skills and task artifacts are not declarations.

| Role | Permissions | Returns |
|---|---|---|
| `explorer` | read-only | evidence (`file:line`, symbols, verbatim quotes) |
| `worker` | writes inside the contract's Files | a diff plus verification evidence, as a `WORKER REPORT` |
| `advisor` | read-only | a verdict under 300 words, in two request shapes: **decision** (before committing) or **acceptance** (after: contract, diff, receipt → criteria met?) |

Tiers `mainstay` / `crux` are orthogonal to role: any role at any tier. Tiers split by role, model and effort: a tier is a set of dials for each role, and one model can sit in different tiers at different efforts. New work starts in `mainstay`, and may start in `crux` when a key difficulty or mutually constraining conditions are identified, with no usage ratio; when `crux` fails, the task goes to the user. Inside a cell the first candidate is the default, a candidate is picked when the task falls on its declared specialty, and the profile's lane order settles ties and replacements. A raise runs under a takeover contract (a contract shape, not a tier). The advisor's authority comes from the code it reads, not its tier.

A **lane** answers how a vendor is reached; roles and tiers answer what is dispatched. Which (role, tier) maps to which lane and dial is a **fill table** in the routing profile that ships with the skill, [`routing-profile.md`](plugin/skills/orchestration/routing-profile.md); it holds this fork's own choices, and changing a cell means editing that file and releasing the plugin.

| Lane | Mechanism | Invocation |
|---|---|---|
| codex lane | GPT family, via the codex runner (`gpt-6.3-astra`, default with omitted effort `medium`; older `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6-astra`, `gpt-6.1-sol`, `gpt-6.1-terra` also known; a model off the list passes to the CLI as written) | `scripts/run-codex.mjs` |
| claude lane | Claude subagents: one agent file per (role, tier) — `explorer-mainstay`, `explorer-crux`, `worker-mainstay`, `worker-crux`, `advisor-mainstay`, `advisor-crux`; no external CLI | the file carries the cell's first Claude dial; per-dispatch `model` and `effort` pick another dial in the cell |
| agy lane | Gemini family, via the agy runner (`gemini-4-neon`), in read-only `advisor` report mode only: acceptance and decision reviews, the Gemini side of a blind dual-track plan, and other read-only contracts, such as a UI copy and interaction review; no `worker` runs on it | `scripts/run-agy.mjs` |

**Spend judgment where it is scarce. Keep volume out of the main agent's context. A lane's change has a reader other than its author.**

The plugin ships the **orchestration skill** — the delegation card and its three kinds of declaration, the role × tier × lane pool, two-stage routing (pick (role, tier), then choose inside that cell of the fill table), the five-part delivery contract, **plan approval**, the **decision-type gate**, the escalation ladder (next tier on a capability failure), and the verification rules that keep lanes honest. The single-command entry `scripts/dispatch.mjs` dispatches one of three scenes to the codex or agy lane — see "Scene dispatch" below.

## Install

```
claude plugin marketplace add IpiggyI/fable-advisor
claude plugin install fable-advisor@fable-advisor
```

This is a fork of [`DannyMac180/fable-advisor`](https://github.com/DannyMac180/fable-advisor).

Updating an existing installation to the latest release:

```
claude plugin marketplace update fable-advisor
claude plugin update fable-advisor@fable-advisor
```

**Lite mode — one file, 30 seconds.** Don't want the full pattern? Copy [`plugin/agents/advisor-mainstay.md`](plugin/agents/advisor-mainstay.md) into `~/.claude/agents/`. You get a read-only advisor as a second reader before committing to a decision or for acceptance review after it, without the orchestration layer, the delegation card or its hooks.

## Requirements

- **Claude Code ≥ 2.1.170.** Before v2.1.251, an exported `CLAUDE_CODE_SUBAGENT_MODEL` overrides the per-dispatch `model` — leave it unset on those versions (see the resolution order below).
- **Fable dials:** the two advisor files carry `model: opus`; a `fable` dial from the advisor cell passes `model: fable` per dispatch and needs Fable access (usage credits). When session and advisor share a model, the advisor's value is **context isolation** — it reads the code from scratch, without the session's accumulated assumptions — not a stronger-model second opinion.
- **Codex lane (optional):** `scripts/run-codex.mjs` (Node ≥ 18) needs the [OpenAI Codex CLI](https://github.com/openai/codex) installed and authenticated (`npm i -g @openai/codex`, then `codex login`) and invokes the GPT family (models in the lane table above), with `model_reasoning_effort` `low | medium | high | xhigh | max` (defaults: `gpt-6.3-astra` → `medium`, `gpt-6.2-sol` → `high`) and optional `service_tier=fast` (~1.5× faster at ~2.5× ChatGPT credit consumption, no intelligence loss) and optional `profile` (passed as `codex exec --profile <name>`, only when the user asks for one); its spec's `role`, `tier` and `basis` are labels the receipt records, never checked against the routing profile. A failure before a session exists (`codex_unavailable`, `preparation_stalled`, or `codex_failed` with no session id yet) is reported without a retry on another model, and the main agent re-routes the contract as the receipt's `next_action` says; a receipt that is not `complete` carries `reason` (the cause) and `next_action` (the handling for its error class). Every run writes a structured receipt (`.fable-advisor/receipts/<spec_hash>.json`); in Claude Code a plugin Stop hook reminds the main agent once about each queued spec that has no complete receipt, and without CLI/model access the runner reports `codex_unavailable` — see [runners.md](plugin/skills/orchestration/runners.md). Run the runner in the foreground, or alone as a background call; never in a `sleep`, `while`, `until` or `pgrep` loop. A spec `title` may hold digits, brackets and other punctuation; the runner merges line breaks into one space, cuts a title longer than 80 characters to its first 79 plus `…`, uses the slug for a blank title, and writes one stderr line when it does any of these. It rejects no title.
- **Implement mode:** the runner takes a SHA-256 digest of each path in the spec's `files` before the lane runs and after verification. `changed_files` lists only the Files whose content changed, a non-empty `files` with no change is `no_diff`, and a path it cannot read is `git_status_failed`. It runs no `git status` in this mode, so it works outside Git, and `dirty_baseline` is `null`. A lane write outside `files` does not reach the receipt; acceptance reads the Files' diff.
- **Report mode:** the read-only advisor role reaches the GPT family through spec key `mode: "report"`, with `role` defaulting to `advisor`, and is briefed by `lane-preamble-report.md`; an unchanged tree is the normal outcome, not `no_diff`, a tree the lane dirtied is `unexpected_diff`, and a tree that was already dirty at start (`dirty_baseline: true`) disables that check; precedence is `unexpected_diff`, then `verification_failed`, then `empty_report`, then `complete`. A failed `git status` is not `git_status_failed` in this mode — `empty_report` and `complete` are decided as usual, so a tree with no git repo can still finish. Remaining details: [runners.md](plugin/skills/orchestration/runners.md).
- **Agy lane (optional):** `scripts/run-agy.mjs` needs the `agy` command line (Antigravity) on `PATH` and signed in. It runs the Gemini family in read-only `advisor` report mode only: the spec carries `mode: "report"`, `role` defaults to `advisor`, and the routing profile's advisor cell gives the dial (`gemini-4-neon[high]` at `mainstay`, `gemini-4-neon[xhigh]` at `crux`). Verification commands in its spec are not run, and stderr says so. The runner reads `agy`'s stream-json tool events: a `write_file` or `edit_file` call ends the run as `unexpected_diff`, a `run_command` line goes into the receipt's `commands`, and any other non-read tool goes into `unknown_tools`. It takes no workspace snapshot, so a write that emits no event goes undetected; check `git status` and `git diff` when `commands` is not empty. `account_blocked` and `not_logged_in` are hard stops: no retry, no other candidate, and the user is told at once. A started run that ends in any class other than `complete` or `interrupted` opens a 300-second cooldown for the lane under `~/.fable-advisor/cooldown/`, which `--force` overrides. The child process gets the parent environment without variables whose names start with `CLAUDE`, `CODEX_` or `ANTIGRAVITY_`, plus `FABLE_LANE_ACTIVE=1`; other variables, secrets included, stay visible to commands `agy` runs. The agy session reuse window is 1 hour. See [agy-lane.md](plugin/skills/orchestration/agy-lane.md).
- **Claude lane (no CLI required):** a `worker-mainstay` or `worker-crux` agent runs the work on Claude (the file's `model` and `effort` are the cell's first Claude dial; per-dispatch `model` and `effort` pick another), so the plugin stays self-contained when the codex CLI is not installed; from a Claude main agent the standing disclosures are same family (no cross-vendor review) and shared Anthropic quota. Same-model dispatch pins this lane to the session model instead of the alias the fill table names (`worker-mainstay` with per-dispatch `model` set to the session model) — see [lanes-claude-code.md](plugin/skills/orchestration/lanes-claude-code.md). The plugin's `SubagentStart` hook injects the executor-side preamble into every role-pool subagent — `lane-preamble.md` for `worker-*`, `lane-preamble-report.md` for `explorer-*` and `advisor-*` — so a claude-lane dispatch prompt does not point at it; without Python the hook fails open.
- If a pinned Claude model isn't available on your account, the dispatch can fail (for example, Fable without usage credits enabled) or run on another model; `message.model` in the subagent transcript shows what ran.

Model resolution order in Claude Code (v2.1.251+): per-invocation `model` parameter → agent frontmatter `model` → `CLAUDE_CODE_SUBAGENT_MODEL` → session model. When `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is truthy, the host removes the per-invocation `model`, and the subagent runs `CLAUDE_CODE_SUBAGENT_MODEL`, or the session model when that variable is unset or `inherit`. An alias of the session model's family runs the session model; otherwise the alias resolves through its `ANTHROPIC_DEFAULT_*_MODEL` override variable when that is set.

## Use it

Ask for work. The main agent judges each unit by the delegation card, then routes what it delegates:

```
Add rate limiting to our public API. Design it, delegate the
implementation, and verify the evidence before you call it done.
```

For a delegated unit the main agent writes the spec, picks a fill from the fill table, and applies tiered acceptance when the `WORKER REPORT` comes back: it checks each criterion against the report's claim, the lane's check evidence, and the path-scoped `git diff <file>` of the files that carry the Objective's behaviour, because tests prove only the assertions they cover; an advisor reads a diff too large to read. A context-clean reader, the plugin advisor's acceptance review, joins when the user asks for independent review or the checks cannot rule out a specific, costly error such as deleting the wrong data, touching accounts or an irreversible external write, for a self-written diff too; cross-vendor review is required only when the user names it (see "Verification" in [`SKILL.md`](plugin/skills/orchestration/SKILL.md)). The main agent reports the run, the checks and the verdict separately, and only then reports done.

**Review severity.** Every acceptance finding is graded by what a real user meets and how often: `blocking` (a concrete trigger path under common use, with a consequence such as a violated criterion, lost data, a value the code computes wrong, or a crash), `suggestion` (common, but outside that list, structure and quality notes included) or `rare` (it needs a rare configuration, extreme timing, a broken environment or an unsupported platform; listed, never fixed). A concrete use case the contract names explicitly counts as common use; a special input derived from a broad promise is graded by whether real users can reach it. Five consequences are `blocking` however rare: privilege escalation or an authentication bypass, a leaked credential or another user's data, unrecoverable loss or corruption of user data, a billing error, and an unapproved irreversible external write. A reviewer's label is a claim; the main agent grades every finding. Only `blocking` findings enter a rework ticket, start another round and count toward the same spot; a round with no unfixed `blocking` finding ends review. Tier 3 gives one contract, or one self-written unit, at most two advisor acceptance rounds; when the second round still has `blocking` findings, the main agent stops and gives the user the remaining `blocking` findings and the options: accept with the known problems, continue the rework, or change the plan. When one spot has `blocking` findings in two consecutive rounds, patching stops: delete or revert it, simplify it once, or ask the user.

**Escalation.** R1: a failed acceptance gets a rework ticket (same session within the lane's reuse window, same dial) or a corrected contract; a local defect whose context is already in the main thread may instead be repaired by the main agent as a new unit, with its judgment line, unless "orchestrate throughout" is declared (the exact rule is R1 in [`SKILL.md`](plugin/skills/orchestration/SKILL.md), "Escalation"). R2: the rework ticket fails too and the cause is capability — a capability failure moves to the next tier (`mainstay` → `crux` → user) in a fresh session under a takeover contract, choosing the model in the `crux` cell by the task; effort names never compare across models. R3: a major execution problem (repeated tool failures, runaway, a reserved item touched) may skip the rework ticket, counting as a capability failure. Environment problems and contract gaps are not failures.

To make the doctrine always-on, add to your project's `CLAUDE.md`:

```
Spend judgment where it is scarce; keep volume out of this context.
Judge each work unit by the delegation card; for a unit you delegate, dispatch
explorer / worker / advisor at a tier from the fill table.
Present a plan for approval where plan-gate.md requires one, and route
each decision-type gate item as plan-gate.md says.
```

## Plan approval

[`plan-gate.md`](plugin/skills/orchestration/plan-gate.md) sorts work into three classes:

- **Small change:** a local edit of a few dozen lines to existing logic in one module, with one clear outcome and no decision-type gate item. The main agent writes the `Unit:` line and does it; no plan.
- **Plan:** a new feature, a change across two or more modules, or work that dispatches the GPT lane. The main agent presents the plan with its assignment table and waits for the user's approval before it changes deliverables.
- **Decision plan:** one of the first three decision-type gate items (architecture, data migration, API shape or refactor strategy; overturning an established plan; changing a public interface or a cross-module dependency). The main agent presents the plan and waits, running the **blind dual track** first when it judges that worthwhile or the user names it.

Approval comes through the host's multiple-choice question tool; the option the user picks is the decision. When the user types a reply instead, the main agent reads it: a revocation stops the affected work first, and a negation, a condition or an unclear reading gets a restatement and a wait for confirmation. No plugin check parses the reply, stores approval or checks a plan's format.

The assignment table has one line per unit in the judgment-line form, `Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`, plus the tier and `dial=<model>[<effort>]` when `who` is not `self`, with a reason at `crux`. When scope grows during execution so that the assignment changes, the main agent re-judges and presents the change for approval again.

In the blind dual track the main agent first starts a Gemini plan in the background (`dispatch.mjs --scene plan`), whose contract carries only the user's words, the requirement, the hard constraints and the code read scope, never the main agent's draft or leaning. It drafts its own plan while that runs, checks each Gemini item marked `[inferred]` and each key claim against the code and environment, and merges both, saying what both agree on, what it took from Gemini and why, what the code or environment refuted, and the open choices for the user. A UI copy and interaction review has no scene of its own; the main agent asks for it in a read-only contract.

In Claude Code two hooks remind and refuse nothing:

- **Judgment reminder** ([`judgment-reminder.py`](plugin/hooks/judgment-reminder.py)), after `Edit`, `Write`, `MultiEdit` and `NotebookEdit`: when the main agent has written to a deliverable and the session's latest judgment line says `who=self`, or the session has none, it adds one reminder to the context, once per judgment line, or once per session while there is none. It judges a path from the session's launch directory, the first `cwd` in the transcript: a target under the launch directory is judged from there, a target outside it but under the current working directory from that directory, and any other path is skipped. It also skips subagent writes, sessions whose `CLAUDE_CODE_ENTRYPOINT` starts with `sdk-`, the `.scratch/`, `.memory/`, `.fable-advisor/`, `.trellis/`, `.agent-discuss/`, `docs/adr/` and `docs/agents/` directories, `CONTEXT.md`, `AGENTS.md` and `CLAUDE.md` at the root (not in subdirectories), Claude Code plan and memory files, and temporary and scratchpad directories.
- **Receipt reminder** ([`receipt-reminder.py`](plugin/hooks/receipt-reminder.py)), at `Stop`: it names each pending spec that lacks a `complete` receipt and has no runner in flight, in the launch directory and in each runner call's directory recorded in the transcript, with the command to run it. It reminds once per spec and state in a session; a listed spec the session did not queue stays as it is.

Both record a marker under `~/.fable-advisor/reminded/` before reminding, which the SessionStart hook deletes after 30 days. Both fail open when Python is missing or the hook input cannot be evaluated; what to do next stays the main agent's call.

## Decision-type gate

The decision types, and the value changes excluded from them, are listed in the delegation card ([`delegation-card.md`](plugin/skills/orchestration/delegation-card.md), "Decision-type gate"). The list binds any main agent at any tier, with or without a declaration. [`plan-gate.md`](plugin/skills/orchestration/plan-gate.md) routes each item:

- Committing to an architecture, data migration, API shape or refactor strategy; overturning an established plan; changing a public interface or a cross-module dependency: a decision plan the user approves, with the blind dual track when the main agent judges it worthwhile or the user names it.
- Relaxing acceptance criteria: the user decides, because the user approved them.
- The same problem failing twice: a context-clean plugin `advisor` reviews the diagnosis under a read-only contract that carries the evidence of both failures.

A context-clean acceptance reader is the plugin `advisor`, usually through `--scene review`, at the dial the routing profile's "Advisor mapping" names. A claude-lane `advisor` sent through `Agent` replies with the verdict and runs no commands, so the main agent passes it the path-scoped diff as a file.

A consult takes the **decision** shape: pass the decision, the constraints, and the options considered; the advisor reads the code itself. The advisor's **acceptance** shape is reached through the orchestration skill's **Tier 3**. Both use the plugin `advisor`. Every plugin `advisor-*` agent is a read-only skeptic: it reads your actual code and returns a verdict in under 300 words. `advisor-mainstay` carries `opus[high]` and `advisor-crux` carries `opus[xhigh]`; which advisor answers is the routing profile's decision, and its first candidate is Gemini: Claude and GPT write and orchestrate, so a third vendor reviews. When the agy lane is unavailable, a self-written or Claude change goes to GPT and a GPT change to `opus`. It never implements. Act on the verdict or surface the disagreement; never silently ignore it. Running it from any session still pays: it sees the code fresh, without your conversation's accumulated assumptions.

## Scene dispatch

`scripts/dispatch.mjs` is the single-command entry to the codex and agy runners. `--scene` picks one of three templates under [`scenes/`](plugin/skills/orchestration/scenes), and the scene sets the lane, role, mode and a default dial per tier:

| Scene | Lane | Role, mode | `mainstay` dial | `crux` dial | Use |
|---|---|---|---|---|---|
| `plan` | agy | `advisor`, report | `gemini-4-neon[high]` | `gemini-4-neon[xhigh]` | the Gemini side of a blind dual-track plan |
| `review` | agy | `advisor`, report | `gemini-4-neon[high]` | `gemini-4-neon[xhigh]` | an acceptance review, with the diff attached |
| `work` | codex | `worker`, implement | `gpt-6.3-astra[medium]` | `gpt-6.3-astra[high]` | a `worker` unit from an approved assignment table |

```
node "<plugin root>/scripts/dispatch.mjs" --scene review --cwd <repo> --objective-file <path>
```

Run it alone in a background Bash call; the full option list is in [`plan-gate.md`](plugin/skills/orchestration/plan-gate.md), "Dispatch command". `--tier crux` takes the scene's `crux` dial; `--effort` replaces the dial's effort and `--model` its model: a `gpt-` or `gemini-` model runs on its own family's lane (`work` accepts no Gemini model), and without `--effort` it gets the runner's default effort; `--basis-kind` and `--basis-ref` are optional labels at any tier. It appends the scene's prompt to the objective, writes `.fable-advisor/pending/<slug>.json` and runs `run-agy.mjs` or `run-codex.mjs`. It then prints three lines, `run:` (the receipt's class, with the reason on failure), `verification:` (passed and failed counts, or a note that none ran) and, for `plan` and `review`, `verdict:` (the report's first line), followed by `next_action`, session id and receipt path, and ends with a `[Next]` line that tells the main agent what to do with the result.

- `work` runs the unit's `--verification` commands and records the result in the receipt, and acceptance reads the receipt and the path-scoped diff without rerunning passing checks. Without `--verification` it still runs, and the summary says the runner did not verify the change.
- `plan` and `review` run no verification commands; any passed with `--verification` are named as not run, at the start and in the summary. To show the reader existing results, pass the receipt or output file paths with `--files`, or write them into the objective.
- `review` attaches the diff against `HEAD`, or against `--diff <base>`, inline up to 60 KiB, otherwise in a temporary file. With `--files` the diff is taken per file: a file tracked at the base gets its diff, and an untracked file or one outside Git gets its full text. Without `--files` it is the whole tree's diff with untracked files included, and outside Git the objective says to pass `--files`.
- `--help` prints the arguments and the scene list and exits 0 without writing a pending spec; so does `run-codex.mjs --help`, with its own arguments.
- `--resume <id>` continues a lane session and prefixes the objective with `=== Round N ===`. Neither the reuse window nor the round count is checked by code; the skill's "Session reuse" and "Review rounds" rules govern both.
- A codex run through `dispatch.mjs` that ends in `codex_failed` or `idle_timeout` opens a 300-second codex cooldown, which blocks the next codex dispatch through `dispatch.mjs` unless `--force` is passed. A direct `run-codex.mjs` run neither checks nor records it.
- `dispatch.mjs` refuses to run inside a lane (`FABLE_LANE_ACTIVE=1`). Besides that and the cooldown, it and the runners refuse only input they cannot read or that leaves nothing to do; a string where an array belongs, a model off the known list and similar slips run as meant, with a stderr note.

Writing the pending JSON by hand and running `run-codex.mjs` or `run-agy.mjs` works the same way.

## When the main agent does the work itself

With no declaration, the main agent edits what the delegation card leaves with it, and still dispatches explorer, worker, or advisor where a default applies, and still follows plan approval and the decision-type gate. A self-written change gets a context-clean plugin `advisor` on the same triggers as a lane's change.

```
Migrate our checkout sessions from Postgres to Redis — plan it,
wait for my approval, then implement.
```

A data migration is a decision-type gate item, so this is a decision plan: the main agent presents the plan with its assignment table, running the blind dual track first when it judges that worthwhile or the user names it. After the user approves it, a self-contained backend module under the fixed interface is a `worker` on the `codex` lane by default. Declare "orchestrate throughout" to send every deliverable change through a worker, "do it yourself this time" to override the delegation defaults, or a split of work for the main agent to follow as worded.

**Prose with no on-disk reference.** A lane reads only its contract and the disk. Work whose truth lives only in the main thread (new rules, prompts, agent definitions, unsettled contracts and interfaces, decision records) stays with the main agent, even when it comes in one batch with code that is delegated; under a declared "orchestrate throughout" it goes through same-model dispatch or a worker at `crux`, never `mainstay`. When a task both settles a rule or interface and derives from it (a mirror, a manual, a module), the main agent saves the source first and then delegates the derived part. Long prose synthesised from many sources, such as a version manual, goes to `crux` or same-model dispatch, with a source anchor on every behavioural statement. The rules are default 3 of the delegation card and, in [`SKILL.md`](plugin/skills/orchestration/SKILL.md), "The delegation boundary", "Routing" and "Parallelism".

## FAQ

**Is this Anthropic's "advisor tool"?** No — that's a server-side API feature. These are plain Claude Code subagents plus a skill: readable, editable, no beta flags.

**Does this work on claude.ai?** No — claude.ai has no subagent model routing. Claude Code (CLI, desktop, VS Code, web) is the host the plugin is built for.

**Why not just run everything on one model?** You can. Volume is still most of a session's tokens, and lanes keep that volume out of the main agent's context. Spend judgment where it is scarce — on contracts, routing, and acceptance — and let workers type.

**Upgrading from an earlier version?** **v7.4.1**: the routing profile names Claude models by alias (`haiku`, `sonnet`, `opus`, `fable`), so an entry follows the alias to a new Claude generation without an edit; GPT and Gemini models keep full ids. Reviews go to Gemini first: `--scene review` runs `gemini-4-neon` on the agy lane, `--model gpt-6.3-astra` sends the same review to GPT (with `--tier crux`, add `--effort high`), and a machine without `agy` needs that option. The explorer dials are `haiku[high*, xhigh]` and `sonnet[high*, xhigh]`, the `mainstay` worker's Claude dial is `sonnet[high*, xhigh]`, and the `mainstay` advisor's is `opus[high]`; the matching agent files carry the new efforts, so restart sessions after updating. **v7.4.0**: the plugin refuses no tool call and blocks no stop. The route gate and the plan gate are gone; the edit gate became the judgment reminder after a deliverable write, and the receipt gate became the receipt reminder at stop. Each reminds once, records a marker under `~/.fable-advisor/reminded/` (deleted after 30 days), and leaves the next step to the main agent. Dispatch prompts and `SendMessage` messages carry no `Route:` line. The claude lane has six agent files named `<role>-<tier>` (`explorer-mainstay`, `explorer-crux`, `worker-mainstay`, `worker-crux`, `advisor-mainstay`, `advisor-crux`), each carrying the cell's first Claude dial; the ten files named by effort are gone, so restart sessions after updating. In runner specs, `role`, `tier` and `basis` are labels: an omitted `role` or `tier` is filled in, `basis` is optional at any tier, and nothing is checked against the routing profile. `allow_stale_reuse_reason` is an unknown key, and no runner refuses a resume past the reuse window. A string where an array belongs, an array where a string belongs, a model or effort off the known list, and an implement run without verification run as meant, with a stderr note. `dispatch.mjs` keeps the `plan`, `review` and `work` scenes, each with a default dial per tier that `--tier crux` selects; it sets no round cap, runs no verification commands for report scenes and says so, and prints `run:`, `verification:` and `verdict:` lines in place of `error_class` and `reason`. The batch scheduler (`scripts/run-batch.mjs`), the `check` and `ui-copy` scenes, the handoff lane and the race and other-host documents are gone. Plan approval is asked as a multiple-choice question, and the blind dual track is optional. A context-clean review joins when the user asks or the checks cannot rule out a specific, costly error; cross-vendor review is required only when the user names it. Every version from 5.2.0 on has a manual in [`docs/manuals/`](docs/manuals).

**Why a GPT-family lane in a Claude plugin?** Vendor diversity. Models from one family share blind spots; an independent implementation from a different lineage catches what same-family review misses. The main agent can be any model — the lanes are producers, reached by mechanism, not a ranking of who should run the session.

## Go deeper

I write [**Attention Heads**](https://attentionheads.substack.com/?utm_source=github&utm_medium=readme&utm_campaign=fable-advisor) — deep, evidence-backed writing on AI, cognition, and agentic engineering. The **Agentic Engineering Field Notes** series is where I publish practical advice on the craft of using AI. [Subscribe](https://attentionheads.substack.com/subscribe?utm_source=github&utm_medium=readme&utm_campaign=fable-advisor) to get new posts to your inbox.

## License

MIT
