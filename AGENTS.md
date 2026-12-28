# fable-advisor

A Claude Code plugin with two aims: keep long output out of the main thread by handing work to a `worker` or the built-in `Explore`, and have another vendor's model plan and review. Work goes out through the codex, claude and agy lanes; any model can run the main agent, which follows the delegation card the plugin injects at session start; what the user or a repo instruction file states overrides the card — see [ADR 0054](docs/adr/0054-widen-worker-default-review-slim-docs.md). This is a fork of [`DannyMac180/fable-advisor`](https://github.com/DannyMac180/fable-advisor) carrying local hardening commits — see [ADR 0001](docs/adr/0001-upstream-sync-fork.md) before syncing upstream.

## Agent skills

### Issue tracker

Issues and specs live as markdown under `.scratch/<type>/<YYMMDD>-<slug>/`, tracked in-repo; closing a work item prunes its evidence in the same step. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) plus the terminal state `resolved`, recorded as a `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `CONTEXT.md` and `docs/adr/` at the repo root. `docs/adr/` is the only decision store. See `docs/agents/domain.md`.

### Plugin release & local update

Write the version manual (`docs/manuals/<version>.html`) → version bump (two files) → push to `origin` → per-side `claude plugin` update on WSL and Windows. See `docs/agents/plugin-release.md`.

### Delegation card

The card the SessionStart hook injects lives at `plugin/skills/orchestration/delegation-card.md`, with its Chinese twin under "Chinese mirror of runtime docs". It is the one rule source for what to hand out, when to plan first and when to review, and a plain dispatch reads nothing else. `tests/test_session_start.py` checks that the agent, command and options it names exist.

The character caps of the runtime docs live in `tests/test_context_budget.py`: set a cap before trimming, and never raise one from a measurement ([ADR 0044](docs/adr/0044-code-over-prose-round-two.md) decision 8).

### User routing profile

The profile ships inside the plugin: `plugin/skills/orchestration/routing-profile.md`, with its Chinese translation as the mirror twin `docs/zh/skills/orchestration/routing-profile.md`. There is no live copy, and no instruction outside the plugin names it. See [ADR 0023](docs/adr/0023-routing-profile-in-plugin.md).

Edit that file (a deliverable under `plugin/**`), then release and update both sides (see "Plugin release & local update"). A changed cell is a minor version, and the declaration date in the profile's first paragraph changes with it. The profile's columns are the two tiers (`CONTEXT.md`, "档位").

### Delegation boundary by artifact class

This repo's instruction files make no declaration, so the delegation card applies. The boundary below binds only when the user declares "orchestrate throughout" for a session or task: then the main agent never edits deliverables, whatever the size — they go through a `worker` ([ADR 0013](docs/adr/0013-delivery-contract-not-build-instructions.md)). Coordination artifacts the main agent writes directly, with or without a declaration. In this repo:

- Deliverables (only through a `worker` under a declared "orchestrate throughout"): `plugin/**`, `tests/**`, `scripts/**`, `README.md`, `docs/zh/**`, `docs/manuals/**`.
- Coordination artifacts (main agent may write): `.scratch/**`, `docs/adr/**`, `CONTEXT.md`, `AGENTS.md`, `CLAUDE.md`, `docs/agents/**`, `docs/upstream-sync/**`, `.agent-discuss/**`, `.fable-advisor/**`, and the two version fields named in `docs/agents/plugin-release.md`.

### Delegating prose

A `worker` reads only its contract and the disk ([ADR 0040](docs/adr/0040-prose-delegation-by-on-disk-reference.md)):

- Prose with no on-disk reference (new rules, prompts, agent definitions, unsettled contracts, decision records, the glossary, behaviour descriptions without a source) stays with the main agent, unless "orchestrate throughout" is declared; then the deliverables among it go through same-model dispatch.
- Write and save the source first, then delegate what derives from it: the Chinese twins, a manual, code and tests.
- Same-model dispatch is `fable-advisor:worker` with `model` set to the session model. Whenever the doctrine prose under `plugin/skills/**` (except `routing-profile.md`) and `plugin/agents/**`, `README.md`, `docs/manuals/**` or `docs/zh/**` (except the `routing-profile.md` twin) is delegated, it goes this way. The artifact class triggers it, not how central the text feels. The routing profile records the user's declared values, so a profile edit and its twin go through an ordinary `worker`.
- Other long prose synthesised from several sources goes to a `crux` dial. Its contract, like a version manual's, requires a source anchor on every behavioural statement, and the main agent checks each one on return.

### Usage review

The plugin keeps no telemetry ledger ([ADR 0047](docs/adr/0047-remove-telemetry-on-demand-review.md)). When the user asks for a usage review, the main agent reads the raw data on the spot: Claude Code transcripts under each side's config directories, codex session records under `$CODEX_HOME/sessions/`, and receipts under each target repo's `.fable-advisor/receipts/` (kept 30 days). The prompt for the review every one to two weeks is in [docs/agents/periodic-review.md](docs/agents/periodic-review.md). [ADR 0041](docs/adr/0041-telemetry-and-audit.md) "会话记录的读法" describes the transcript format, and its "复盘口径表" can serve as a checklist; its rows that read the ledger have no data.

These sources hold client project paths and code, so they stay where they are. A review written into this repo replaces client paths with aliases and quotes no client code; read it through before committing.

### Chinese mirror of runtime docs

Every `plugin/**/*.md` has a Chinese twin at the same relative path under `docs/zh/` (`docs/zh/skills/orchestration/…`, `docs/zh/agents/…`). A change to a runtime `.md` updates its twin in the same commit. `python3 tests/test_zh_mirror.py` checks the one-to-one existence (not content). The mirror is repo-only and does not ship.

### Wording of shipped text

Text that ships under `plugin/**`, together with its `docs/zh/**` twins, states settled results: the rules and facts its reader acts on. This covers prose, agent and skill descriptions, manifest and hook descriptions, code comments and user-facing messages. Write "The models show no clear difference in speed.", not a remark on what the text lists. A "because" clause that explains why a rule holds stays. How the text came to be goes to a coordination artifact:
- what the text lists or omits, why a file exists, and which rule replaced which → an ADR;
- retired names → `_Avoid_` in `CONTEXT.md`;
- dated observations and unverified status → the task file or ADR.

`python3 tests/test_shipped_wording.py` fails on known phrasings of this kind; a pass does not prove the rule as a whole.

### Canonical notation for the user's declarations

The user often declares models and dials in loose notation: `opus5.5`, `opus5-5`, `6-sol`, `astra[low, medium]`, `[low* medium]`. Every artifact writes them in canonical form, with no note on the original spelling:
- models as the name in the routing profile's anchor list: a Claude model as its alias `haiku`, `sonnet`, `opus` or `fable`, with no version ([ADR 0051](docs/adr/0051-claude-models-by-alias.md)); a GPT model as its series `luna`, `sol` or `astra`, with no version ([ADR 0055](docs/adr/0055-codex-series-isolation-and-report-summary.md)); a Gemini model as its full id (`gemini-4-neon`). A full `gpt-…` id is written only where the version itself matters: code, tests, receipts and records of what ran;
- dials as `model[a*, b]` (`CONTEXT.md`, "拨盘"); a multi-effort dial without `*` gets it on the first listed effort, which is already its default.

Verbatim quotes of the user in specs and discussion records stay as written. Ask only when a loose name fits more than one model.

The same test checks shipped text and `README.md`: every dial uses an anchored name and canonical brackets, every routing-profile table cell is an anchored name, and no known loose model name appears. In shipped text it also rejects a full `gpt-…` id, and a Claude name with a version, except a full `claude-…` id.
