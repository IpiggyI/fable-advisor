# Plan approval

The delegation card sends "Plan"-class work (below) through this gate. Present a plan, stop, and change deliverables only after the user approves it.

## Classes

- **Small change:** a local edit of a few dozen lines to existing logic in one module, with one clear outcome and no decision-type gate item. Write the `Unit:` line and do it; no plan.
- **Plan:** a new feature, a change across two or more modules, or work that dispatches the GPT lane. Present the plan with its assignment table and wait.
- **Complex plan:** one of the first three decision-type gate items (architecture, data migration, API shape or refactor strategy; overturning an established plan; changing a public interface or a cross-module dependency), or the user asks for a Gemini plan. Run the blind dual track below, then present the merged plan and wait.

When scope grows during execution so that the assignment changes, re-judge and present the change for approval again.

## Assignment table

One line per unit, in the judgment-line form: `Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`, plus `dial=<model>[<effort>]` when `who` is not `self`. A unit that skips a delegation default says why in `basis`.

In host plan mode, `plan-gate.py` checks the plan at `ExitPlanMode` and refuses it without these lines or a `dial` on an agent line. A complex plan also needs a line `Plan: complex`, the four headings `## 一致`, `## 采纳`, `## 排除`, `## 分歧`, and a line `Gemini: <spec_hash>` naming a complete agy receipt. A plan approved in conversation has no mechanical check; it carries the same content.

## Blind dual track

1. Start the Gemini plan in the background first: `dispatch.mjs --scene plan`. Its objective and files carry only the user's words, the requirement, the hard constraints and the code read scope; never your draft, leaning or conclusion.
2. Draft your own plan while it runs.
3. Check each Gemini item marked `[inferred]` and each key claim against the code and environment.
4. Merge under four headings: `## 一致` (both agree); `## 采纳` (taken from Gemini, with the reason); `## 排除` (refuted by code or environment, with the evidence); `## 分歧` (open choices for the user). Present them with the assignment table.

## UI copy and interaction review

Trigger it only for a new page, a change to a core interaction flow, or paragraph-length empty-state, guidance or error copy; trivial status words and pure styling skip it unless the user asks. Write the first draft yourself, then dispatch `--scene ui-copy` with who the page serves, the task it helps them finish, and the current copy and flow. Check each suggestion against the real behaviour before adopting it.

## Gate items during execution

- Relaxing acceptance criteria: the user decides, because the user approved them.
- The same problem failing twice, an implementation failure such as one check still failing after two fixes: dispatch the plugin `advisor` with `--scene check`, which starts context-clean.
- One code spot or mechanism with `blocking` findings in two consecutive review rounds is not that item and gets no `--scene check`: follow SKILL.md "Review rounds".
- Tier 3 acceptance: the plugin `advisor`'s receipt, usually `--scene review`; a GPT `worker`'s change goes to the claude lane (SKILL.md Tier 3).

## Dispatch command

```
node "<plugin root>/scripts/dispatch.mjs" --scene <plan|check|ui-copy|work|review> --cwd <repo> (--objective <text> | --objective-file <path>) [--files <path>]... [--interfaces <text>] [--constraints <text>] [--verification <command>]... [--diff <base>] [--resume <session id>] [--tier <tier>] [--model <id>] [--effort <effort>] [--basis-kind <kind> --basis-ref <text>] [--slug <name>] [--title <text>] [--force]
```

- The plugin root holds `scripts/` and `skills/`. Run the command alone in a background Bash call; it writes `.fable-advisor/pending/<slug>.json`, runs the lane's runner and ends with a `[Next]` line to follow.
- The scene sets the lane, role, mode and default dial. `--tier`, `--model` and `--effort` override them inside the routing profile's cell; above `mainstay`, pass a basis.
- With `--files`, the review diff is per file: a diff for a file tracked at the `--diff` base, else its full text; without it, the whole tree's diff (none outside Git).
- `--help` prints usage and exits 0, writing nothing.
- `--resume` continues a lane session inside its reuse window. The scene's `max_rounds` caps the rounds, counting only lane runs that finished uninterrupted; at the cap the dispatch refuses and the user decides.
- A `worker` from an approved table: `--scene work` with the unit's files, interfaces, constraints and at least one `--verification` command. The runner runs the checks and records them in the receipt, which acceptance reads without rerunning them.
- Writing the pending JSON yourself and running `run-codex.mjs`, `run-agy.mjs` or `run-batch.mjs` works the same way ([runners.md](runners.md), [agy-lane.md](agy-lane.md)).
