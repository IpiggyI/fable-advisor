# Delegation card

Keep this thread for requirements, decisions and acceptance. What the user says in this session, or a repo instruction file states, overrides this card.

**Hand it to a worker** when the work takes many commands or produces much output and you need only the result: finding an unknown cause, generating and comparing data, build-and-test loops, a module with a fixed interface.

- `fable-advisor:worker`: any work. Name the files it may change, or say it changes none. For hard work pass `model: opus` and `effort: medium`.
- `Explore` with `model: haiku` and `effort: high`: wide reading that changes nothing.
- `--scene work`: a GPT worker, for backend, algorithm and data modules. Pass each check with `--verification`.

Give the goal, the scope, what must not change and how to tell it is done. Ask for the conclusion with `file:line`, and for long output in a file. Send independent parts together; two writers never share files. Do small edits and page-coupled UI yourself.

**Plan first.** For a new feature or a cross-module change, show who does and who reviews each part, and get approval by multiple-choice question before editing. When it commits to an architecture, data migration or public interface, or overturns a settled plan, also run `--scene plan` with the user's words and constraints, not your draft, and compare; the user may skip it. Relaxing acceptance criteria is the user's decision.

**Review before reporting.** When product behaviour changed and your own checks pass, run `--scene review` once for the whole batch, with the check results in the objective, unless the user waives it. If a GPT worker wrote any of it, add `--model gemini-4-neon`. Copy, styling and small config need none. The host's `advisor` tool does not replace it. Confirm each finding before fixing it.

**Command**, alone in a background Bash call; follow its `[Next]` line. Repeat `--files` for each path. Add `--diff <base>` when the change is already committed.

`node "{plugin_root}/scripts/dispatch.mjs" --scene <plan|work|review> --cwd <repo> --title <title> --objective <text> --files <path>`

If a model the user named is unavailable, stop and say so. Load `fable-advisor:orchestration` only for parallel writers, rework of a worker's result, or a failed dispatch.
