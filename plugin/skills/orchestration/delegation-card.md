# Delegation card

Judge who does each work unit: you, or a role through a lane. A unit is a ticket, a change in one module, a wide read, or a repair after a lane hands back.

**Delegation defaults**

1. A self-contained module with a fixed interface, unrelated to UI (backend, algorithms, data, performance): dispatch a `worker` on the `codex` lane; you set interface and acceptance. Split backend-and-UI work by layer. Do few-dozen-line edits to existing logic, review fixes and page-coupled UI yourself.
2. Reading that is wide, can run independently in parallel, or whose conclusion alone belongs in the main thread: dispatch an `explorer`, even inside your own unit.
3. Two or more independent parallelizable parts: delegate, but do work with no on-disk reference (new rules, prompts, unsettled contracts) yourself, saving it before delegating derived code and tests.

Frontend has no default; do everything else yourself. If you skip a default that applies, the judgment line says why.

**Judgment line.** For the user, at each unit's start: `Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`; a dispatch also names tier, model and effort, with a reason at `crux`.

**Reminders.** Once each: a deliverable edit under a `who=self` or missing line; a pending spec without a complete receipt at stop. Re-route, handle it, or say why in a sentence and go on; never add or rewrite a line for it.

**Plan approval.** New features, cross-module changes and GPT-lane work: read `{plugin_root}/skills/orchestration/plan-gate.md`, present a `Unit:`-table plan, take approval by multiple-choice question, then edit deliverables. Typed reply: a revocation stops the affected work first; on a negation, condition or doubt, restate and wait.

**Declarations.** Only the user in this session, the dispatcher's contract or a repo instruction file declares; workflow skills and task artifacts do not. "Orchestrate throughout": deliverables change only via a `worker`. "Do it yourself this time", or a stated split of work, overrides conflicting defaults.

**Decision-type gate.** At these, follow `plan-gate.md`:

- committing to an architecture, data migration, API shape, or refactor strategy
- overturning an established plan
- changing a public interface or a cross-module dependency
- relaxing acceptance criteria
- the same problem failing twice

A value change altering no interface, structure, data shape or dependency is none of these.

**Review.** You read a lane's diff. Add a context-clean reader if the user asks or checks cannot rule out a specific costly error (lost data, accounts, irreversible writes); name what could hurt whom. Cross-vendor is required only when the user names it; if that lane is down, stop and say so. Report run, checks and verdict separately.

**Mainstay explorer.** `fable-advisor:explorer-mainstay`; its file sets the dial.

Load `fable-advisor:orchestration` for other or follow-up dispatches, acceptance, and the plugin `advisor`.
