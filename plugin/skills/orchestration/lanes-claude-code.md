# The claude lane in Claude Code

Read this before the first claude-lane dispatch in Claude Code. The claude lane is a plain subagent dispatch, no runner. Its role pool is one agent file per (role, tier), addressed as `fable-advisor:<role>-<tier>`: `explorer-mainstay`, `explorer-crux`, `worker-mainstay`, `worker-crux`, `advisor-mainstay`, `advisor-crux`. Each file's `model` and `effort` are the first Claude dial of the routing profile's cell for its role and tier, so a dispatch at the default passes neither. Another dial in the cell passes `model` and `effort` per dispatch, and both override the file; `model` accepts only the aliases `haiku`, `sonnet`, `opus` and `fable`. A dispatch carries no `name`. Same-model dispatch is `worker-mainstay` with `model` pinned to the session model.

Agent files load only when the session starts: a file added or renamed mid-session cannot be dispatched until the session restarts. Claude Code caps subagent nesting at three layers below the main session. A background dispatch's report is read from that task's output file.

A model is a request, not an execution guarantee. Every assistant record in `~/.claude/projects/<project>/<session>/subagents/agent-*.jsonl` carries the `model` and `effort` in force; cite a dispatch's model as submitted, and read `message.model` there for what ran. An alias of the session model's family runs the session model: in a session on `claude-sonnet-4-5`, `sonnet` runs `claude-sonnet-4-5`. A failed `fable` dispatch (it needs usage credits on the account) is an unavailable candidate: re-route (SKILL.md "Re-routing").

A background subagent can be corrected while it runs: a `SendMessage` to the `agentId` its dispatch returned is delivered at the subagent's next tool call, after any long tool call in progress returns. Send one only when an Objective, Constraint or Verification item turns out wrong, and judge acceptance against the contract plus that message. The subagent's reuse window (SKILL.md "Session reuse") counts from the timestamp of the last assistant record in its `subagents/agent-<id>.jsonl`.

## The preamble

The plugin's `SubagentStart` hook injects the executor-side preamble the subagent's role needs, so the prompt does not point at it. The hook needs Python, as the SessionStart hook does: in a session whose context lacks the delegation card that hook injects, the prompt's first line gives the preamble's absolute path. Dispatch prompts and `SendMessage` follow-ups carry no route line.
