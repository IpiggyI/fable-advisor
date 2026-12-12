# Fable Advisor

**A role pool with per-unit delegation judgment. Any model can run the main agent.**

Claude Code lets the session and its subagents run on different models. This plugin is a **role pool**: three roles (`explorer` / `worker` / `advisor`) at two tiers (`mainstay` / `crux`), reached through four lanes named by mechanism. The main agent — whichever model is running the session — owns requirements, decomposition, delivery contracts, routing, and acceptance.

For each work unit (a ticket, a change within one module, a wide read, a repair after a lane hands back) the main agent judges who does it: itself, or a role through a lane. Units may mix in one session. The **delegation card** is the one rule source; the plugin injects it at session start through a SessionStart hook, which skips sessions whose `CLAUDE_CODE_ENTRYPOINT` starts with `sdk-`. It sets three delegation defaults:

- A self-contained module with a fixed interface, unrelated to UI (backend, algorithms, data, performance): a `worker` on the `codex` lane, with the main agent setting interface and acceptance. Work that spans backend and UI is split by layer.
- Reading that is wide, can run independently in parallel, or whose conclusion alone belongs in the main thread: an `explorer`.
- Two or more independent parallelizable parts: delegate. Work with no on-disk reference (new rules, prompts, unsettled contracts) stays with the main agent, which saves it before delegating the code and tests derived from it.

Few-dozen-line edits to existing logic, review fixes and page-coupled UI stay with the main agent. At the start of each unit it writes a **judgment line** in its reply, `Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`, and re-judges when a new unit or ticket starts, scope reaches another module or repo, a plan or interview is settled, plan mode ends, a wide read is about to start, or a lane hands back.

New features, changes across two or more modules and work that dispatches the GPT lane also pass **plan approval**: the main agent presents a plan with a `Unit:` assignment table and edits deliverables only after the user approves it (see "Plan approval" below).

Two **declarations** override that judgment where they conflict, and only three sources make one: the user in this session, the dispatcher's contract, or a repo instruction file. "Orchestrate throughout" means deliverables change only through a worker; "do it yourself this time" lets the main agent edit deliverables directly. Workflow skills and task artifacts are not declarations.

| Role | Permissions | Returns |
|---|---|---|
| `explorer` | read-only | evidence (`file:line`, symbols, verbatim quotes) |
| `worker` | writes inside the contract's Files | a diff plus verification evidence, as a `WORKER REPORT` |
| `advisor` | read-only | a verdict under 300 words, in two request shapes: **decision** (before committing) or **acceptance** (after: contract, diff, receipt → criteria met?) |

Tiers `mainstay` / `crux` are orthogonal to role: any role at any tier. Tiers split by role, model and effort: a tier is a set of dials for each role, and one model can sit in different tiers at different efforts. New work starts in `mainstay`, and may start in `crux` when a key difficulty or mutually constraining conditions are identified, with no usage ratio; when `crux` fails, the task goes to the user. Inside a cell the first candidate is the default, a candidate is picked when the task falls on its declared specialty, and the profile's lane order settles ties and replacements. A raise runs under a takeover contract (a contract shape, not a tier). The advisor's authority comes from the code it reads, not its tier.

A **lane** answers how a vendor is reached; roles and tiers answer what is dispatched. Which (role, tier) maps to which lane and dial is a **fill table** in the routing profile that ships with the skill, [`routing-profile.md`](plugin/skills/orchestration/routing-profile.md); it holds this fork's own choices, and changing a cell means editing that file and releasing the plugin.

| Lane | Mechanism | Invocation |
|---|---|---|
| codex lane | GPT family, via the codex runner (`gpt-6.3-astra`, default with omitted effort `medium`; older `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6-astra`, `gpt-6.1-sol`, `gpt-6.1-terra` also accepted and routed as `gpt-6.3-astra`) | `scripts/run-codex.mjs` |
| claude lane | Claude subagents: one agent file per (role, effort) — `explorer-md`, `explorer-h`, `explorer-xh`, `worker-md`, `worker-h`, `worker-xh`, `advisor-l`, `advisor-md`, `advisor-h`, `advisor-xh`; no external CLI | the file fixes the effort, the per-dispatch `model` picks the fill |
| agy lane | Gemini family, via the agy runner (`gemini-4-neon`), in read-only `advisor` report mode only: the Gemini side of a blind dual-track plan and UI copy and interaction review; code acceptance and cross-vendor deliverable review stay on the codex lane, and no `worker` runs on the agy lane | `scripts/run-agy.mjs` |
| handoff lane | Any harness you pick | `.fable-advisor/handoff/<slug>.md`, run by hand — never routed here unless you declare it |

**Spend judgment where it is scarce. Keep volume out of the main agent's context. Every correctness-critical deliverable change has a reader other than its author.** For high-stakes work, race two fills on the same spec and pick the stronger diff.

The plugin ships the **orchestration skill** — the delegation card and its two declarations, the role × tier × lane pool, two-stage routing (pick (role, tier), then choose inside that cell of the fill table), the five-part delivery contract, **plan approval**, the **decision-type gate**, the escalation ladder (next tier on a capability failure), and the verification rules that keep lanes honest. The batch scheduler `scripts/run-batch.mjs` runs several pending contracts in dependency order and wakes the main session once — see [batch-scheduler.md](plugin/skills/orchestration/batch-scheduler.md). The single-command entry `scripts/dispatch.mjs` dispatches one of five scenes to the codex or agy lane — see "Scene dispatch" below.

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

**Lite mode — one file, 30 seconds.** Don't want the full pattern? Copy [`plugin/agents/advisor-h.md`](plugin/agents/advisor-h.md) into `~/.claude/agents/`. You get a read-only advisor as a second reader before committing to a decision or for acceptance review after it, without the orchestration layer, the delegation card or its hooks.

## Requirements

- **Claude Code ≥ 2.1.170.** Before v2.1.251, an exported `CLAUDE_CODE_SUBAGENT_MODEL` overrides the per-dispatch `model` — leave it unset on those versions (see the resolution order below).
- **No Fable access** (e.g. API-key billing)? Change `model: fable` → `model: opus` in the advisor files if you want the claude-lane advisor to resolve — there are four of them (`advisor-l`, `advisor-md`, `advisor-h`, `advisor-xh`), so edit whichever dials you actually dispatch, or all four to be safe. Session and advisor may then share a model; the advisor's remaining value is **context isolation** — it reads the code from scratch, without the session's accumulated assumptions — not a stronger-model second opinion.
- **Codex lane (optional):** `scripts/run-codex.mjs` (Node ≥ 18) needs the [OpenAI Codex CLI](https://github.com/openai/codex) installed and authenticated (`npm i -g @openai/codex`, then `codex login`) and invokes the GPT family with `gpt-6.3-astra` (default; older `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6-astra`, `gpt-6.1-sol`, `gpt-6.1-terra` also accepted), with `model_reasoning_effort` `low | medium | high | xhigh | max` (defaults: `gpt-6.3-astra` → `medium`, `gpt-6.2-sol` → `high`) and optional `service_tier=fast` (~1.5× faster at ~2.5× ChatGPT credit consumption, no intelligence loss) and optional `profile` (passed as `codex exec --profile <name>`, only when the user asks for one); its spec requires `role` and `tier`, plus `basis` above `mainstay`. A failure before a session exists (`codex_unavailable`, `preparation_stalled`, or `codex_failed` with no session id yet) is reported without a retry on another model, and the main agent re-routes the contract as the receipt's `next_action` says; a receipt that is not `complete` carries `reason` (the cause) and `next_action` (the handling for its error class). Every run writes a structured receipt (`.fable-advisor/receipts/<spec_hash>.json`); in Claude Code a plugin Stop hook blocks claiming completion while a queued spec has no complete receipt, and without CLI/model access the runner reports `codex_unavailable` — see [runners.md](plugin/skills/orchestration/runners.md). In Claude Code the plugin's route gate, a `PreToolUse` hook, also denies a Bash command that runs `run-codex.mjs`, `run-agy.mjs`, `dispatch.mjs` or `run-batch.mjs` together with `sleep`, `while`, `until` or `pgrep` polling: run the runner in the foreground, or alone as a background call. The runner rejects a spec `title` with digits, punctuation or symbols, a line break, more than 12 non-whitespace characters when it contains CJK text, or more than 6 words otherwise.
- **Report mode:** the read-only advisor role reaches the GPT family through spec key `mode: "report"`, with `role` set to `advisor` (the routing profile's explorer row has no GPT candidate), and is briefed by `lane-preamble-report.md`; an unchanged tree is the normal outcome, not `no_diff`, a tree the lane dirtied is `unexpected_diff`, and a tree that was already dirty at start (`dirty_baseline: true`) disables that check; precedence is `unexpected_diff`, then `verification_failed`, then `empty_report`, then `complete`. A failed `git status` is not `git_status_failed` in this mode — `empty_report` and `complete` are decided as usual, so a tree with no git repo can still finish. Remaining details: [runners.md](plugin/skills/orchestration/runners.md).
- **Agy lane (optional):** `scripts/run-agy.mjs` needs the `agy` command line (Antigravity) on `PATH` and signed in. It runs the Gemini family in read-only `advisor` report mode only: the spec carries `role: "advisor"`, `mode: "report"` and `lane: "agy"`, and its dial sits in the routing profile's advisor cell (`gemini-4-neon[high]` at `mainstay`, `gemini-4-neon[xhigh]` at `crux`). The runner reads `agy`'s stream-json tool events: a `write_file` or `edit_file` call ends the run as `unexpected_diff`, a `run_command` line goes into the receipt's `commands`, and any other non-read tool goes into `unknown_tools`. It takes no workspace snapshot, so a write that emits no event goes undetected; check `git status` and `git diff` when `commands` is not empty. `account_blocked` and `not_logged_in` are hard stops: no retry, no other candidate, and the user is told at once. A started run that ends in any class other than `complete` or `interrupted` opens a 300-second cooldown for the lane under `~/.fable-advisor/cooldown/`, which `--force` overrides. The child process gets the parent environment without variables whose names start with `CLAUDE`, `CODEX_` or `ANTIGRAVITY_`, plus `FABLE_LANE_ACTIVE=1`; other variables, secrets included, stay visible to commands `agy` runs. The agy session reuse window is 1 hour. See [agy-lane.md](plugin/skills/orchestration/agy-lane.md).
- **Claude lane (no CLI required):** a `worker-*` agent runs the work on Claude (the file's `effort:` is the dial; a per-dispatch `model` picks the fill, since `worker-*` and `explorer-*` pin no model), so the plugin stays self-contained when the codex CLI is not installed; from a Claude main agent the standing disclosures are same family (no cross-vendor review) and shared Anthropic quota. Same-model dispatch pins this lane to the session model instead of the alias the fill table names (a `worker-*` agent with per-dispatch `model` set to the session model) — see [lanes-claude-code.md](plugin/skills/orchestration/lanes-claude-code.md). The plugin's `SubagentStart` hook injects the executor-side preamble into every role-pool subagent — `lane-preamble.md` for `worker-*`, `lane-preamble-report.md` for `explorer-*` and `advisor-*` — so a claude-lane dispatch prompt does not point at it; without Python the hook fails open.
- If a pinned Claude model isn't available on your account, the dispatch can fail (for example, Fable without usage credits enabled) or run on another model; `message.model` in the subagent transcript shows what ran.

Model resolution order in Claude Code (v2.1.251+): per-invocation `model` parameter → agent frontmatter `model` → `CLAUDE_CODE_SUBAGENT_MODEL` → session model. When `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is truthy, the host removes the per-invocation `model`, and the subagent runs `CLAUDE_CODE_SUBAGENT_MODEL`, or the session model when that variable is unset or `inherit`. An alias of the session model's family runs the session model; otherwise the alias resolves through its `ANTHROPIC_DEFAULT_*_MODEL` override variable when that is set. The route gate ([`route-gate.py`](plugin/hooks/route-gate.py)) derives each role-pool dispatch's dial this way and names the derived dial in its deny reason.

## Use it

Ask for work. The main agent judges each unit by the delegation card, then routes what it delegates:

```
Add rate limiting to our public API. Design it, delegate the
implementation, and verify the evidence before you call it done.
```

For a delegated unit the main agent writes the spec, picks a fill from the fill table (rate limiting touches concurrency — a good case for racing two fills and picking the stronger diff), and applies tiered acceptance when the `WORKER REPORT` comes back: it checks each criterion against the report's claim, the lane's check evidence, and the path-scoped `git diff <file>` of the files that carry the Objective's behaviour, because tests prove only the assertions they cover; an advisor reads a diff too large to read. Correctness-critical work (a correctness-critical diff the main agent wrote itself included), same-family diffs and a user request for review get Tier 3: the plugin advisor's acceptance review (see "Verification" in [`SKILL.md`](plugin/skills/orchestration/SKILL.md)). Only then does it report done.

**Review severity.** Every acceptance finding is graded by what a real user meets and how often: `blocking` (a concrete trigger path under common use, with a consequence such as a violated criterion, lost data, a value the code computes wrong, or a crash), `suggestion` (common, but outside that list, structure and quality notes included) or `rare` (it needs a rare configuration, extreme timing, a broken environment or an unsupported platform; listed, never fixed). Five consequences are `blocking` however rare: privilege escalation or an authentication bypass, a leaked credential or another user's data, unrecoverable loss or corruption of user data, a billing error, and an unapproved irreversible external write. A reviewer's label is a claim; the main agent grades every finding. Only `blocking` findings enter a rework ticket, start another round and count toward the same spot; a round with no unfixed `blocking` finding ends review. Tier 3 gives one contract, or one self-written unit, at most two advisor acceptance rounds; when the second round still has `blocking` findings, the main agent stops and gives the user the remaining `blocking` findings and the options: accept with the known problems, continue the rework, or change the plan. When one spot has `blocking` findings in two consecutive rounds, patching stops: delete or revert it, simplify it once, or ask the user.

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
- **Complex plan:** one of the first three decision-type gate items (architecture, data migration, API shape or refactor strategy; overturning an established plan; changing a public interface or a cross-module dependency), or a user request for a Gemini plan. The main agent runs the **blind dual track**, then presents the merged plan and waits.

The assignment table has one line per unit in the judgment-line form, `Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`, plus `dial=<model>[<effort>]` when `who` is not `self`; a unit that skips a delegation default says why in `basis`. When scope grows during execution so that the assignment changes, the main agent re-judges and presents the change for approval again.

In the blind dual track the main agent first starts a Gemini plan in the background (`dispatch.mjs --scene plan`), whose contract carries only the user's words, the requirement, the hard constraints and the code read scope, never the main agent's draft or leaning. It drafts its own plan while that runs, checks each Gemini item marked `[inferred]` and each key claim against the code and environment, and merges both under four headings: `## 一致` (both agree), `## 采纳` (taken from Gemini, with the reason), `## 排除` (refuted by code or environment, with the evidence) and `## 分歧` (open choices for the user).

UI copy and interaction review runs only for a new page, a change to a core interaction flow, or paragraph-length empty-state, guidance or error copy; trivial status words and pure styling skip it unless the user asks. The main agent writes the first draft, dispatches `--scene ui-copy` with who the page serves, the task it helps them finish and the current copy and flow, and checks each suggestion against the real behaviour before adopting it.

In Claude Code two `PreToolUse` hooks check this mechanically:

- **Plan gate** ([`plan-gate.py`](plugin/hooks/plan-gate.py)), at `ExitPlanMode`: it denies a plan with no `Unit:` assignment line, or with an agent line that lacks `dial=`. A plan with a line `Plan: complex` also needs the four headings above and a line `Gemini: <spec_hash>` naming a receipt under `.fable-advisor/receipts/` with `error_class: complete` from the agy lane. A plan approved in conversation, outside host plan mode, gets no mechanical check.
- **Edit gate** ([`edit-gate.py`](plugin/hooks/edit-gate.py)), at `Edit`, `Write`, `MultiEdit` and `NotebookEdit`: it denies a main-agent write to a deliverable when the scope since the latest user message holds neither an approved plan-mode plan nor a `Unit:` judgment line whose basis is not read-only work (such as investigation, diagnosis or clarification); after an `AskUserQuestion` answer or a plan-mode result that is not an approval, only a newer judgment line counts. The deny reason names the fix. It denies at most once per user message, and later writes in that message pass. It cannot see a judgment line in the same message as the write, so that write is denied once and the retry passes. It skips subagent writes, sessions whose `CLAUDE_CODE_ENTRYPOINT` starts with `sdk-`, paths outside the working directory, the `.scratch/`, `.memory/`, `.fable-advisor/` and `.trellis/` directories, Claude Code plan and memory files, and temporary and scratchpad directories.

Both hooks fail open when Python is missing or the hook input cannot be evaluated. They check the plan format and the presence of a judgment line; whether the work needed a plan stays the main agent's call.

## Decision-type gate

The decision types, and the value changes excluded from them, are listed in the delegation card ([`delegation-card.md`](plugin/skills/orchestration/delegation-card.md), "Decision-type gate"). The list binds any main agent at any tier, with or without a declaration. [`plan-gate.md`](plugin/skills/orchestration/plan-gate.md) routes each item:

- Committing to an architecture, data migration, API shape or refactor strategy; overturning an established plan; changing a public interface or a cross-module dependency: a complex plan, that is, the blind dual track and the user's approval.
- Relaxing acceptance criteria: the user decides, because the user approved them.
- The same problem failing twice: the plugin `advisor` through `dispatch.mjs --scene check`, which starts context-clean.

Tier 3 acceptance is the plugin `advisor`'s receipt, usually through `--scene review`.

A consult takes the **decision** shape: pass the decision, the constraints, and the options considered; the advisor reads the code itself. The advisor's **acceptance** shape is reached through the orchestration skill's **Tier 3**. Both use the plugin `advisor`. Every plugin `advisor-*` agent is a read-only skeptic: it reads your actual code and returns a verdict in under 300 words. The four `advisor-*` files carry one effort each (`low`, `medium`, `high`, `xhigh`); which advisor dial answers is the routing profile's decision. It never implements. Act on the verdict or surface the disagreement; never silently ignore it. Running it from any session still pays: it sees the code fresh, without your conversation's accumulated assumptions.

## Scene dispatch

`scripts/dispatch.mjs` is the single-command entry to the codex and agy runners. `--scene` picks one of five templates under [`scenes/`](plugin/skills/orchestration/scenes), and the scene sets the lane, role, mode and default dial:

| Scene | Lane | Role, mode | Default dial | Use |
|---|---|---|---|---|
| `plan` | agy | `advisor`, report | `gemini-4-neon[high]` | the Gemini side of a blind dual-track plan |
| `ui-copy` | agy | `advisor`, report | `gemini-4-neon[high]` | UI copy and interaction review |
| `check` | codex | `advisor`, report | `gpt-6.3-astra[medium]` | a context-clean check of a plan or diagnosis; the consult after the same problem fails twice |
| `review` | codex | `advisor`, report | `gpt-6.3-astra[medium]` | Tier 3 acceptance review, with the diff attached |
| `work` | codex | `worker`, implement | `gpt-6.3-astra[medium]` | a `worker` unit from an approved assignment table |

```
node "<plugin root>/scripts/dispatch.mjs" --scene review --cwd <repo> --objective-file <path>
```

Run it alone in a background Bash call; the full option list is in [`plan-gate.md`](plugin/skills/orchestration/plan-gate.md), "Dispatch command". It checks the dial, including any `--tier`, `--model` or `--effort` override, against the routing profile's cell (above `mainstay`, pass `--basis-kind` and `--basis-ref`), appends the scene's prompt to the objective, writes `.fable-advisor/pending/<slug>.json` and runs `run-agy.mjs` or `run-codex.mjs`. It then prints the receipt's `error_class`, `reason`, `next_action`, session id and receipt path, and ends with a `[Next]` line that tells the main agent what to do with the result.

- `work` requires at least one `--verification` command; the runner runs it and records the result in the receipt, and acceptance reads the receipt and the path-scoped diff without rerunning passing checks.
- `review` attaches the diff against `HEAD`, or against `--diff <base>`, with untracked files included: inline up to 60 KiB, otherwise in a temporary file.
- `--resume <id>` continues a lane session inside its reuse window and prefixes the objective with `=== Round N ===`; once the session reaches the scene's `max_rounds` (2, or 3 for `work`), the dispatch refuses and the user decides.
- A codex run through `dispatch.mjs` that ends in `codex_failed` or `idle_timeout` opens a 300-second codex cooldown, which blocks the next codex dispatch through `dispatch.mjs` unless `--force` is passed. A direct `run-codex.mjs` run neither checks nor records it.
- `dispatch.mjs` refuses to run inside a lane (`FABLE_LANE_ACTIVE=1`).

Writing the pending JSON by hand and running `run-codex.mjs`, `run-agy.mjs` or `run-batch.mjs` works the same way.

## When the main agent does the work itself

With no declaration, the main agent edits what the delegation card leaves with it, and still dispatches explorer, worker, or advisor where a default applies, and still follows plan approval and the decision-type gate. A correctness-critical self-written change gets Tier 3 acceptance by a context-clean plugin `advisor`.

```
Migrate our checkout sessions from Postgres to Redis — plan it,
wait for my approval, then implement.
```

A data migration is a decision-type gate item, so this is a complex plan: the main agent runs the blind dual track and presents the merged plan with its assignment table. After the user approves it, a self-contained backend module under the fixed interface is a `worker` on the `codex` lane by default. Declare "orchestrate throughout" to send every deliverable change through a worker, or "do it yourself this time" to override the delegation defaults.

**Prose with no on-disk reference.** A lane reads only its contract and the disk. Work whose truth lives only in the main thread (new rules, prompts, agent definitions, unsettled contracts and interfaces, decision records) stays with the main agent, even when it comes in one batch with code that is delegated; under a declared "orchestrate throughout" it goes through same-model dispatch or a worker at `crux`, never `mainstay`. When a task both settles a rule or interface and derives from it (a mirror, a manual, a module), the main agent saves the source first and then delegates the derived part. Long prose synthesised from many sources, such as a version manual, goes to `crux` or same-model dispatch, with a source anchor on every behavioural statement. The rules are default 3 of the delegation card and, in [`SKILL.md`](plugin/skills/orchestration/SKILL.md), "The delegation boundary", "Routing" and "Parallelism".

## Telemetry and flags

The SessionStart hook, the route gate, the receipt gate, the edit gate, the codex and agy runners and the batch scheduler append one JSON line per event to `~/.fable-advisor/telemetry.jsonl`, in the home directory of the side they run on: the delegation card's injection result at session start, route gate and receipt gate decisions, edit gate denials and the write that follows a denial when it still lacks a judgment or the denial was a false positive, and a summary of every runner and batch receipt. A runner or batch record carries `main_session_id`, the `CLAUDE_CODE_SESSION_ID` of the Claude Code session whose Bash call started it (`null` when the variable is absent), so the summary survives after a project deletes its `.fable-advisor/receipts/`. A telemetry error never changes a hook's decision, output or exit code, or a runner's or the scheduler's receipt; it writes at most one line to stderr.

To flag something that went wrong, on the spot, run the flag script with Claude Code's `!` prefix so it picks up the session id (on Windows, `py` instead of `python3`):

```
! python3 <plugin-root>/scripts/flag.py the advisor's suggestion turned out to be a real bug
```

`<plugin-root>` is the installed plugin's directory, such as `~/.claude/plugins/cache/fable-advisor/fable-advisor/<version>`. The script appends the note to `~/.fable-advisor/flags.jsonl` with the session id, the working directory and the session's latest runner spec hash. Run from a separate terminal, it records the session id as `null`.

The audit script in this repository reads both sides' telemetry, flags and Claude Code transcripts, and reports the review conditions of [ADR 0038](docs/adr/0038-per-unit-delegation-judgment.md) and [ADR 0039](docs/adr/0039-review-severity-and-mechanical-checks.md) by the rules in [ADR 0041](docs/adr/0041-telemetry-and-audit.md):

```
python3 scripts/audit-telemetry.py --home ~ --home /mnt/c/Users/<you> --since 2026-12-07 --plan .claude-b=Pro --redact
```

`--home` repeats, one per side. `--plan` maps a config directory name (the basename of `CLAUDE_CONFIG_DIR`, `default` when it is unset) to a plan; sessions without a mapping are reported unlabelled. The script warns when a config directory's `cleanupPeriodDays` is shorter than the window `--since` covers, because transcripts older than that are deleted.

**Privacy.** The telemetry and flag files hold working directories and changed file paths, so they stay in each home directory and never enter a repository. Audit output written into a repository uses `--redact`, which replaces every path with a stable alias. Redaction covers paths only: user prompts, flag notes and judgment lines print verbatim, so read the output before committing it.

## FAQ

**Is this Anthropic's "advisor tool"?** No — that's a server-side API feature. These are plain Claude Code subagents plus a skill: readable, editable, no beta flags.

**Does this work on claude.ai?** No — claude.ai has no subagent model routing. Claude Code (CLI, desktop, VS Code, web) is the primary host. Another host that loads the skill reads [lanes-other-hosts.md](plugin/skills/orchestration/lanes-other-hosts.md), not the routing profile's fill table: it dispatches only through its own entrances, uses no runner, receipt gate or model pin from another host, sets the tier by the entrance's effort, and states the route as unchecked text.

**Why not just run everything on one model?** You can. Volume is still most of a session's tokens, and lanes keep that volume out of the main agent's context. Spend judgment where it is scarce — on contracts, routing, and acceptance — and let workers type.

**Upgrading from an earlier version?** **v7.2.0**: there are two tiers, `mainstay` and `crux`. A route line with `tier=rescue` is denied by the route gate, and a runner spec with `tier: "rescue"` is `spec_invalid`. The ladder raises once: `mainstay` → `crux` → user. The routing profile no longer declares price, speed, segments or assumptions. Review findings are graded `blocking`, `suggestion` or `rare`; a reviewer's label is a claim, and the main agent grades each finding. A single-writer runner no longer needs a clean working tree; acceptance reads the contract's Files. When isolation is needed, worktrees take fixed slot names (`wt-1`, `wt-2`, …) and are reused within a task. **v7.1.0**: new features, work across two or more modules and GPT-lane dispatches start with a plan carrying a `Unit:` assignment table, and deliverables change only after the user approves it; a `PreToolUse` edit gate denies the first write of a user message when no judgment line or approved plan is in scope, and `plan-gate.py` checks a plan's assignment lines before `ExitPlanMode`. The read-only agy lane (`scripts/run-agy.mjs`) adds Gemini for blind dual-track plan drafts and UI copy advice; it needs the `agy` CLI on `PATH` and logged in, otherwise those scenes return `agy_unavailable` or `not_logged_in`. The codex lane registers only `gpt-6.3-astra` (default); the five older GPT models still run as requested and the route check reads them as `gpt-6.3-astra`, so an old pending spec's effort must be one the cell allows for `gpt-6.3-astra`. `scripts/dispatch.mjs --scene <name>` dispatches from five scene templates in one command. A failed agy run, or a failed codex run that `dispatch.mjs` started, starts a 300-second cooldown for that lane. The plugin does not edit home-directory files: in each config directory's global `CLAUDE.md`, replace the five-line `- Orchestration:` entry by hand with the one-line text in the 7.1.0 manual's upgrade steps. **v7.0.0** is breaking: the grok lane and Cursor support are gone — `scripts/run-grok.mjs`, `lanes-cursor.md`, the routing profile's Cursor table and the companion installer no longer exist, a batch manifest whose `runner` is not `codex` is `batch_invalid`, and the user-level Cursor files an earlier companion installer copied (`~/.cursor/rules/fable-lane-pin.mdc`, `~/.cursor/hooks/fable-lane-family-gate.py` and its entry in `~/.cursor/hooks.json`) can be deleted by hand; the codex lane's session reuse window is 1 hour; the SessionStart hook deletes receipts, verification logs, batch files and running markers under `.fable-advisor/` that are older than 7 days, keeping only the receipt and verification logs of a spec still pending; a report-mode spec with role `explorer` is `spec_invalid`; a spec with `resume_session_id` whose session has no receipt under `--cwd` with a `lane_finished_at`, or whose last activity is past the codex reuse window, is `spec_invalid` unless `allow_stale_reuse_reason` carries the past-window note; receipts gain `reason`, `next_action` and `allow_stale_reuse_reason`; and route-gate deny reasons state the fix. Also, with no declaration, the default changes from choosing a posture by task artifact to per-unit delegation judgment. A delegation card is injected at session start (the SessionStart hook skips sessions whose `CLAUDE_CODE_ENTRYPOINT` starts with `sdk-`) and holds the three delegation defaults, the judgment line, the declaration sources and the decision-type gate list; `scripts/run-batch.mjs` is new: it runs several pending contracts in dependency order, runs each listed wide check once after every contract that check covers is complete (a wide check whose contracts did not all complete is recorded as skipped), and wakes the main session once; and acceptance findings are `blocking` or `suggestion`, with at most two advisor acceptance rounds per contract; work with no on-disk reference (new rules, prompts, unsettled contracts) stays with the main agent; and the hooks, the codex runner and the batch scheduler append records to `~/.fable-advisor/telemetry.jsonl`, with `scripts/flag.py` for flags (see "Telemetry and flags"). **v6.7.0** retires `gpt-6-luna` from the codex whitelist (a spec naming it is `spec_invalid`), keeps `gpt-6-astra`, `gpt-6.1-sol` and `gpt-6.1-terra` as older models that the route check reads as their profile stand-ins, and moves the profile anchors to `gpt-6.2-astra`, `gpt-6.2-sol` and `fable-5-2`. **v6.2.0** changes the dispatch format: runner specs require `role` and `tier`, plus `basis` above `mainstay`, and grok specs also require `model` and `effort` (an older spec without them is `spec_invalid`); role-pool `Agent` prompts and `SendMessage` messages open with a `Route:` line, which a `PreToolUse` hook checks. **v6.0.0** is breaking: routing profile columns are renamed `light`/`standard`/`senior` → `mainstay`/`crux`/`rescue`, with first-round entry and next-tier escalation replacing the first-round pool and senior gate; the codex whitelist is now `gpt-6-astra` (default) / `gpt-6-luna` / `gpt-6-sol`, and `gpt-5.6-*` are `spec_invalid`; the codex runner no longer falls back from `gpt-6-astra` to `gpt-6-luna` — it reports the failure and the main agent re-routes; `fallback_reason` stays in receipts and is always null; the routing profile now ships inside the plugin (`plugin/skills/orchestration/routing-profile.md`) and the skill no longer reads a caller-named profile ([ADR 0023](docs/adr/0023-routing-profile-in-plugin.md)); it also ships the unreleased 5.3.0 batch ([ADR 0019](docs/adr/0019-report-mode-skips-git-status-failed.md): report mode no longer raises `git_status_failed`; [ADR 0020](docs/adr/0020-one-executor-per-check-list.md): the runner is the single executor of a contract's verification list, expensive checks batched); run the companion installer (`python3 scripts/install-user-level.py`) after updating; see [ADR 0021](docs/adr/0021-tiers-mainstay-crux-rescue.md). **v5.2.0** is backward compatible: spec gains optional `title` (first prompt line; slug when absent; the `[fable-advisor] <slug>` line is gone); receipts gain `dirty_baseline`; report mode prepends `lane-preamble-report.md`; `gpt-5.6-sol` is back on the codex whitelist; dial notation is `model[a*, b, c]` (the `|` form is retired); `light` and `standard` are the first-round pool and `senior` is gated; run the companion installer after updating. v5.0.0 is breaking: session modes that followed from model identity are retired in favour of postures; the three old lane names become grok lane, codex lane, and claude lane (see [ADR 0014](docs/adr/0014-role-pool-posture.md)); the `implementer` agent is removed and `worker` is added; runner specs gain grok `effort` and `mode` (`implement` | `report`) on both runners, with report-mode error classes `unexpected_diff` and `empty_report`; the Cursor gate now checks only for an explicit non-inherit pin. Also breaking, without a version bump to signal it: the `subagent_type`s `fable-advisor:worker` and `fable-advisor:fable-advisor` no longer exist, and dispatching either old name returns `Agent type not found` — the retired `worker` was `effort: medium` with `model: opus` pre-pinned, so its same-dial replacement is `fable-advisor:worker-md` (also medium, but it pre-pins no model — give the model per dispatch); use `fable-advisor:worker-h` instead if you want the fill table's default worker dial. `fable-advisor:advisor-h` replaces `fable-advisor` with identical values. Agent files load only when a session starts, so restart the session after upgrading. The 4.2.0 line remains on branch `feature/v4-architect-mode`.

**Why a GPT-family lane in a Claude plugin?** Vendor diversity. Models from one family share blind spots; an independent implementation from a different lineage catches what same-family review misses. The main agent can be any model — the lanes are producers, reached by mechanism, not a ranking of who should run the session.

## Go deeper

I write [**Attention Heads**](https://attentionheads.substack.com/?utm_source=github&utm_medium=readme&utm_campaign=fable-advisor) — deep, evidence-backed writing on AI, cognition, and agentic engineering. The **Agentic Engineering Field Notes** series is where I publish practical advice on the craft of using AI. [Subscribe](https://attentionheads.substack.com/subscribe?utm_source=github&utm_medium=readme&utm_campaign=fable-advisor) to get new posts to your inbox.

## License

MIT
