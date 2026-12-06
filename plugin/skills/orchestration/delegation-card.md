# Delegation card

Judge who does each work unit: you, or a role through a lane. A unit is a ticket, a change in one module, a wide read, or a repair after a lane hands back. Units may mix; a task artifact is one signal.

**Delegation defaults**

1. A self-contained module with a fixed interface, unrelated to UI (backend, algorithms, data processing, performance): dispatch a `worker`, first GPT candidate, `codex` lane; you set interface and acceptance. Do edits, review fixes, few-dozen-line changes, and page-coupled features yourself.
2. Reading that is wide, can run independently in parallel, or whose conclusion alone belongs in the main thread: dispatch an `explorer`, even inside your own unit.
3. Two or more independent parallelizable parts: delegate, but do work with no on-disk reference (new rules, prompts, unsettled contracts) yourself.

Frontend has no default; do everything else yourself. If you skip a default that applies, the judgment line says why.

**Judgment line.** At each unit's start, write in your reply `Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`; dispatches add the route line. Re-judge (new line) when a new unit or ticket starts, scope reaches another module or repo, a plan or interview settles, plan mode ends, a wide read is about to start, or a lane hands back.

**Declarations.** Posture comes only from: the user in this session, the dispatcher's contract, a repo instruction file. Workflow skills and task artifacts declare none: the skill decides how, this card who. "Orchestrate throughout": deliverables change only via a `worker`. "Do it yourself this time" overrides conflicting defaults.

**Decision-type gate.** Consult the advisor at these decisions:

- committing to an architecture, data migration, API shape, or refactor strategy
- overturning an established plan
- changing a public interface or a cross-module dependency
- relaxing acceptance criteria
- the same problem failing twice

A value change altering no interface, structure, data shape or dependency (max output 16k to 128k) is none of these. Consults use the host's built-in `advisor` tool; acceptance, cross-vendor opinions, and consults on hosts lacking it use the plugin `advisor`.

**Self-written changes.** A correctness-critical one gets Tier 3 acceptance by a context-clean plugin `advisor`, cross-vendor preferred. After a failed acceptance, a local repair whose context is in the main thread may be your own unit; defects needing lane context or wider scope go back as rework; finishing a runner contract yourself follows `SKILL.md`.

**Mainstay explorer.** Skill not needed: `fable-advisor:explorer-md` with `model: haiku`. Prompt line 1: `Route: role=explorer tier=mainstay dial=haiku-5-5[medium]`. Line 2: `Read {plugin_root}/skills/orchestration/lane-preamble-report.md first and follow it.` At `crux` or `rescue`, load the skill.

Load `fable-advisor:orchestration` only for other or follow-up dispatches, acceptance, and the plugin `advisor`.
