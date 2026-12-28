# Delegation card

Keep this thread for requirements, decisions and acceptance. The user's words here and repo instruction files override this card.

**Hand it to a worker** when work takes many commands or much output and you need only the result: an unknown cause, comparing data, build-and-test loops, a module with a fixed interface.

- `fable-advisor:worker`: any work. Name the files it may change, or say none. For hard work pass `model: opus` and `effort: medium`.
- `Explore` with `model: haiku` and `effort: high`: wide reading, no changes.
- `--scene work`: a GPT worker, for backend, algorithm and data modules. Pass each check with `--verification`.

State the goal, scope, what must not change and what counts as done. Mark guesses "to verify"; a worker stops if other facts you state are wrong. Ask for conclusions with `file:line`, long output in a file. Send independent parts together; writers never share files. Do small edits and page-coupled UI yourself.

**Plan first.** For a new feature or a cross-module change, show who does and who reviews each part, and get approval by multiple-choice question before editing. If it sets an architecture, data migration or public interface, or overturns a settled plan, also run `--scene plan` with the user's words and constraints, not your draft, and compare; the user may skip it. Relaxing acceptance criteria is the user's decision.

**Review before reporting.** When product behaviour changed and your own checks pass, run `--scene review` once for the batch, with the check results in the objective, unless the user waives it. If GPT wrote any of it, add `--model gemini-4-neon`. Copy, styling and small config need none. The host's `advisor` tool does not replace it. Confirm each finding before fixing it.

**Command**, alone in a background Bash call; follow its `[Next]` line. Repeat `--files` for each path; a review covers only those, or every change without it. Add `--diff <base>` for committed work. `--help` lists the rest.

`node "{plugin_root}/scripts/dispatch.mjs" --scene <plan|work|review> --cwd <repo> --title <title> --objective <text> [--files <path>]`

If a model the user named is unavailable, stop and say so. Load `fable-advisor:orchestration` only for parallel writers, rework, or a failed or stuck dispatch.
