# Plan approval

The delegation card sends "Plan"-class work (below) through this gate. Present a plan, ask for approval, and change deliverables only after the user approves it.

## Classes

- **Small change:** a local edit of a few dozen lines to existing logic in one module, with one clear outcome and no decision-type gate item. Write the `Unit:` line and do it; no plan.
- **Plan:** a new feature, a change across two or more modules, or work that dispatches the GPT lane. Present the plan with its assignment table and wait.
- **Decision plan:** one of the first three decision-type gate items (architecture, data migration, API shape or refactor strategy; overturning an established plan; changing a public interface or a cross-module dependency). Present the plan and wait; run the blind dual track below first when you judge it worthwhile or the user names it.

When scope grows during execution so that the assignment changes, re-judge and present the change for approval again.

## Approval

Ask through the host's multiple-choice question tool; the option the user picks is the decision. When the user types a reply instead, read it yourself: a revocation stops the affected work first, then gets an answer; on a negation, a condition or a reading you are unsure of, restate your understanding and wait for confirmation. No plugin check parses replies, stores approval or checks plan format.

## Assignment table

One line per unit, in the judgment-line form: `Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`, plus the tier and `dial=<model>[<effort>]` when `who` is not `self`, with a reason at `crux`.

## Blind dual track

1. Start the Gemini plan in the background first: `dispatch.mjs --scene plan`. Its objective and files carry only the user's words, the requirement, the hard constraints and the code read scope; never your draft, leaning or conclusion.
2. Draft your own plan while it runs.
3. Check each Gemini item marked `[inferred]` and each key claim against the code and environment.
4. Merge, saying what both agree on, what you took from Gemini and why, what the code or environment refuted with the evidence, and the open choices for the user. Present them with the assignment table.

## Gate items during execution

- Relaxing acceptance criteria: the user decides, because the user approved them.
- The same problem failing twice, an implementation failure such as one check still failing after two fixes: a context-clean plugin `advisor` reviews the diagnosis under a read-only contract that carries the evidence of both failures.
- One code spot or mechanism with `blocking` findings in two consecutive review rounds is not that item: follow SKILL.md "Review rounds".
- A context-clean acceptance reader, on SKILL.md Tier 3's triggers: usually `--scene review`, at the dial the routing profile's "Advisor mapping" names.
- UI copy review and a diagnosis review have no scene of their own; ask for either in a read-only contract.

## Dispatch command

```
node "<plugin root>/scripts/dispatch.mjs" --scene <plan|review|work> --cwd <repo> (--objective <text> | --objective-file <path>) [--files <path>]... [--interfaces <text>] [--constraints <text>] [--verification <command>]... [--diff <base>] [--resume <session id>] [--tier <mainstay|crux>] [--model <id>] [--effort <effort>] [--basis-kind <kind> --basis-ref <text>] [--slug <name>] [--title <text>] [--force]
```

- The plugin root holds `scripts/` and `skills/`. Run the command alone in a background Bash call; it writes `.fable-advisor/pending/<slug>.json`, runs the lane's runner and ends with a `[Next]` line to follow.
- The scene sets the lane, role, mode and two default dials; `--tier crux` takes the `crux` one. `--effort` replaces the effort and `--model` the model; a new model without `--effort` takes the runner's default effort. A basis is optional at any tier and is recorded as a label.
- With `--files`, the review diff is per file: a diff for a file tracked at the `--diff` base, else its full text; without it, the whole tree's diff (none outside Git).
- `--help` prints usage and exits 0, writing nothing.
- `--resume` continues a lane session. The runner checks neither the reuse window nor the round count; SKILL.md "Session reuse" and "Review rounds" govern both.
- `plan` and `review` run no `--verification` commands and say so; to show existing results, pass the receipt or output paths with `--files` or in the objective.
- A `worker` from an approved table: `--scene work` with the unit's files, interfaces, constraints and `--verification` commands. The runner runs the checks into the receipt, which acceptance reads without rerunning them; without checks, the summary says the runner did not verify the change.
- The summary prints `run:` and `verification:` lines, plus `verdict:` for `plan` and `review`.
- Writing the pending JSON yourself and running `run-codex.mjs` or `run-agy.mjs` works the same way ([runners.md](runners.md), [agy-lane.md](agy-lane.md)).
