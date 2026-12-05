# fable-advisor

A Claude Code / Cursor plugin that ships a role pool (explorer / worker / advisor at `mainstay` / `crux` / `rescue` tiers) reached through the grok, codex, claude and handoff lanes; any model can run the main agent, which judges for each work unit who does it, itself or a role through a lane, by the delegation card the plugin injects at session start; a posture exists only as a declaration that overrides that judgment — see [ADR 0038](docs/adr/0038-per-unit-delegation-judgment.md). This is a fork of [`DannyMac180/fable-advisor`](https://github.com/DannyMac180/fable-advisor) carrying local hardening commits — see [ADR 0001](docs/adr/0001-upstream-sync-fork.md) before syncing upstream.

## Agent skills

### Issue tracker

Issues and specs live as markdown under `.scratch/<feature-slug>/`, tracked in-repo. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical roles (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) plus the terminal state `resolved`, recorded as a `Status:` line in each issue file. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `CONTEXT.md` and `docs/adr/` at the repo root. `docs/adr/` is the only decision store. See `docs/agents/domain.md`.

### Plugin release & local update

Write the version manual (`docs/manuals/<version>.html`) → version bump (two files) → push to `origin` → per-side `claude plugin` update on WSL and Windows → run the companion installer. See `docs/agents/plugin-release.md`.

### Companion installer

`scripts/install-user-level.py` copies the two canonical user-level files (Cursor pin rule, Cursor gate script) from this checkout onto their live paths under each `--home`, and warns when `~/.cursor/hooks.json` lacks the gate entry; `--check` is what `tests/test_user_level_archive.py` runs. Live copies are never edited by hand. See [ADR 0018](docs/adr/0018-post-5-1-tuning.md).

### Cursor lane family gate

Canonical copies of the user-level Cursor `preToolUse` gate and Task pin rule live under `cursor-hooks/` (not `plugin/hooks/`). See `docs/agents/cursor-lane-gate.md`.

### Delegation card

The card the SessionStart hook injects lives at `plugin/skills/orchestration/delegation-card.md` (at most 3,000 characters, checked by `tests/test_session_start.py`), with its Chinese twin `docs/zh/skills/orchestration/delegation-card.md` under "Chinese mirror of runtime docs". It is the one rule source for the delegation defaults, the `explorer` criteria and the decision-type gate list; `tests/test_gate_list_parity.py` keeps the gate trigger copy in `SKILL.md`'s description in step with it.

### User routing profile

The profile ships inside the plugin: `plugin/skills/orchestration/routing-profile.md`, with its Chinese translation as the mirror twin `docs/zh/skills/orchestration/routing-profile.md`. The skill reads it directly; there is no live copy, and no instruction outside the plugin names it. See [ADR 0023](docs/adr/0023-routing-profile-in-plugin.md).

Edit that file (a deliverable under `plugin/**`), then release and update both sides (see "Plugin release & local update"). A changed cell is a minor version, and the declaration date in the profile's first paragraph changes with it. The profile's columns are the three tiers (`CONTEXT.md`, "档位"). The Cursor Task pin rule stays a separate user-level artifact: canonical `cursor-hooks/fable-lane-pin.mdc`, Chinese backup `cursor-hooks/zh/fable-lane-pin.mdc`.

### Delegation boundary by artifact class

This repo declares no standing posture. The main agent judges each work unit by the delegation card ([ADR 0038](docs/adr/0038-per-unit-delegation-judgment.md)) and names in each judgment line who changes the deliverable. The boundary below binds only when the user declares "orchestrate throughout" for a session or task: then the main agent never edits deliverables, whatever the size — they go through a `worker` ([ADR 0013](docs/adr/0013-delivery-contract-not-build-instructions.md)). Coordination artifacts the main agent writes directly, with or without a declaration. In this repo:

- Deliverables (only through a `worker` under a declared "orchestrate throughout"): `plugin/**`, `tests/**`, `cursor-hooks/**`, `scripts/**`, `README.md`, `docs/zh/**`, `docs/manuals/**`.
- Coordination artifacts (main agent may write): `.scratch/**`, `docs/adr/**`, `CONTEXT.md`, `AGENTS.md`, `CLAUDE.md`, `docs/agents/**`, `docs/upstream-sync/**`, `.agent-discuss/**`, `.fable-advisor/**`, and the two version fields named in `docs/agents/plugin-release.md`.

Whenever the doctrine prose under `plugin/skills/**` (except `routing-profile.md`) and `plugin/agents/**` is delegated, it goes through same-model dispatch. The artifact class triggers it, not how central the text feels. The routing profile records the user's declared values, so a profile edit goes through an ordinary `worker`.

### Chinese mirror of runtime docs

Every `plugin/**/*.md` has a Chinese twin at the same relative path under `docs/zh/` (`docs/zh/skills/orchestration/…`, `docs/zh/agents/…`). A change to a runtime `.md` updates its twin in the same commit. `python3 tests/test_zh_mirror.py` checks the one-to-one existence (not content). The mirror is repo-only and does not ship. The Chinese backup of the Cursor pin rule stays in `cursor-hooks/zh/`; it does not live under `docs/zh/`.

### Wording of shipped text

Text that ships under `plugin/**`, together with its `docs/zh/**` twins, states settled results: the rules and facts its reader acts on. This covers prose, agent and skill descriptions, manifest and hook descriptions, code comments and user-facing messages. Write "The models show no clear difference in speed.", not a remark on what the text lists. A "because" clause that explains why a rule holds stays. How the text came to be goes to a coordination artifact:
- what the text lists or omits, why a file exists, and which rule replaced which → an ADR;
- retired names → `_Avoid_` in `CONTEXT.md`;
- dated observations and unverified status → the task file or ADR.

`python3 tests/test_shipped_wording.py` fails on known phrasings of this kind; a pass does not prove the rule as a whole.

### Canonical notation for the user's declarations

The user often declares models and dials in loose notation: `opus5.5`, `opus5-5`, `6-sol`, `sol`, `astra[low, medium]`, `[low* medium]`. Every artifact writes them in canonical form, with no note on the original spelling:
- models as the full id in the routing profile's anchor list (`opus-5-5`, `gpt-6.2-sol`, `gpt-6.2-astra`);
- dials as `model[a*, b]` (`CONTEXT.md`, "拨盘"); a multi-effort dial without `*` gets it on the first listed effort, which is already its default.

Verbatim quotes of the user in specs and discussion records stay as written. Ask only when a loose name fits more than one model.

The same test checks shipped text and `README.md`: every dial uses an anchored id and canonical brackets, every routing-profile table cell is an anchored id, and no known loose model name appears.
