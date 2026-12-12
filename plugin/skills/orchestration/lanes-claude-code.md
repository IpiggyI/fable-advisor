# The claude lane in Claude Code

Read this before the first claude-lane dispatch in Claude Code. The claude lane is a plain subagent dispatch, no runner. Its role pool is one agent file per (role, effort), addressed as `fable-advisor:<name>` with the effort abbreviated (`l`, `md`, `h`, `xh`): `explorer-md`, `explorer-h`, `explorer-xh`, `worker-md`, `worker-h`, `worker-xh`, `advisor-l`, `advisor-md`, `advisor-h`, `advisor-xh`. The file fixes the effort and the per-dispatch `model` picks the fill, so every role-pool dispatch carries an explicit `model` and no `name`. Pinning a worker's `model` to the session model is same-model dispatch.

Agent files load only when the session starts: a file added or renamed mid-session cannot be dispatched until the session restarts. Claude Code caps subagent nesting at three layers below the main session. A background dispatch's report is read from that task's output file.

A model is a request, not an execution guarantee. Every assistant record in `~/.claude/projects/<project>/<session>/subagents/agent-*.jsonl` carries the `model` and `effort` in force; cite a dispatch's model as submitted, and read `message.model` there for what ran. A failed `fable` dispatch (it needs usage credits on the account) is an unavailable candidate: re-route (SKILL.md "Re-routing").

A background subagent can be corrected while it runs: a `SendMessage` to the `agentId` its dispatch returned is delivered at the subagent's next tool call, after any long tool call in progress returns. Send one only when an Objective, Constraint or Verification item turns out wrong, and judge acceptance against the contract plus that message. The subagent's reuse window (SKILL.md "Session reuse") counts from the timestamp of the last assistant record in its `subagents/agent-<id>.jsonl`.

Concurrent contracts share one working directory only under the four conditions in SKILL.md "Parallelism"; otherwise each runs in a slot, a `git worktree add` directory named `wt-1`, `wt-2` …, one per concurrent writer, with its Files and Verification commands pointing into it. If a new writer's Files hold uncommitted changes, commit them or use a slot. Within a task, reuse a slot with nothing left to merge: save its receipts and logs, delete leftover pending specs, then `git reset --hard <base>` and `git clean -fd` (no `-x`); never re-create it. At the task's end, save them and remove it. The main agent's trial merge also takes a slot name. Rework continues in its original worktree, or, if that is gone and no other writer runs, as a short repair in the main directory.

## The route and the preamble

The first line of a claude-lane dispatch prompt, and of every `SendMessage` to a role-pool subagent, is the route line. The plugin's `SubagentStart` hook injects the executor-side preamble the subagent's role needs, so the prompt does not point at it. The hook needs Python, as the SessionStart hook does: in a session whose context lacks the delegation card that hook injects, the prompt's second line gives the preamble's absolute path.

### The route gate

A plugin `PreToolUse` hook, the **route gate**, checks every role-pool `Agent` dispatch and every `SendMessage` to a role-pool subagent. It denies a failing call and the reason states the fix, such as a route line template with the cell's legal dials and basis kinds; correct the call as the reason says and send it again. Two cases to know before choosing a dial:

- An alias of the session model's family runs the session model, and a model that does not normalize to a profile anchor is denied: in a session on `claude-sonnet-4-5`, `sonnet` runs `claude-sonnet-4-5`.
- Same-model dispatch reads the session model from the session transcript's last assistant record, so it is denied before the session's first reply.

The gate checks the submitted configuration, not what ran. Built-in agents (`general-purpose`, `Explore` and the like) are outside the role pool and unchecked.
