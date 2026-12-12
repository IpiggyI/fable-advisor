# Delegation card

Judge who does each work unit: you, or a role through a lane. A unit is a ticket, a change in one module, a wide read, or a repair after a lane hands back. Units may mix; a task artifact is one signal.

**Delegation defaults**

1. A self-contained module with a fixed interface, unrelated to UI (backend, algorithms, data, performance): dispatch a `worker`, first GPT candidate, `codex` lane; you set interface and acceptance. Split backend-and-UI work by layer. Do few-dozen-line edits to existing logic, review fixes and page-coupled UI yourself.
2. Reading that is wide, can run independently in parallel, or whose conclusion alone belongs in the main thread: dispatch an `explorer`, even inside your own unit.
3. Two or more independent parallelizable parts: delegate, but do work with no on-disk reference (new rules, prompts, unsettled contracts) yourself, saving it before delegating derived code and tests.

Frontend has no default; do everything else yourself. If you skip a default that applies, the judgment line says why.

**Judgment line.** At each unit's start, write in your reply `Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`; dispatches add the route line. Re-judge (new line) when a new unit or ticket starts, scope reaches another module or repo, a plan or interview settles, plan mode ends, a wide read is about to start, or a lane hands back.

**Plan approval.** New features, cross-module changes and GPT-lane work are an explicit workflow gate: read `{plugin_root}/skills/orchestration/plan-gate.md`, present a `Unit:`-table plan and await user approval before editing deliverables.

**Declarations.** Only the user in this session, the dispatcher's contract or a repo instruction file declares; workflow skills and task artifacts do not (the skill decides how, this card who). "Orchestrate throughout": deliverables change only via a `worker`. "Do it yourself this time" overrides conflicting defaults.

**Decision-type gate.** At these, follow `plan-gate.md`:

- committing to an architecture, data migration, API shape, or refactor strategy
- overturning an established plan
- changing a public interface or a cross-module dependency
- relaxing acceptance criteria
- the same problem failing twice

A value change altering no interface, structure, data shape or dependency (max output 16k to 128k) is none of these.

**Self-written changes.** A correctness-critical one needs Tier 3 acceptance: a context-clean plugin `advisor` receipt, cross-vendor preferred. After a failed acceptance, a local repair whose context is in the main thread may be your own unit; defects needing lane context or wider scope go back as rework.

**Mainstay explorer.** `fable-advisor:explorer-md` with `model: haiku`. Prompt line 1: `Route: role=explorer tier=mainstay dial=haiku-5-5[medium]`. At `crux` or `rescue`, load the skill.

Load `fable-advisor:orchestration` only for other or follow-up dispatches, acceptance, and the plugin `advisor`.
