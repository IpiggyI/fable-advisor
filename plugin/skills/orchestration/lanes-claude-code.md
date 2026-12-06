# The claude lane in Claude Code

Read this before the first claude-lane dispatch in Claude Code. The claude lane is a plain subagent dispatch, no runner. It keeps the plugin self-contained when the codex CLI is missing. Its role pool ships as one agent file per (role, effort), addressed as `fable-advisor:<name>`, with the effort abbreviated in the name (`l`, `md`, `h`, `xh`): `explorer-md`, `explorer-h`, `explorer-xh`, `worker-md`, `worker-h`, `worker-xh`, `advisor-l`, `advisor-md`, `advisor-h`, `advisor-xh`. Because effort has no per-dispatch parameter and the model does, the dial is split: the file fixes the effort, the per-dispatch `model` picks the fill. So `explorer-*` and `worker-*` carry no `model:` key at all — a dispatch that omits `model` runs `CLAUDE_CODE_SUBAGENT_MODEL`, or the session model when that variable is unset, rather than the fill that the fill table named, so the route gate denies a role-pool dispatch without `model` ("The route gate", rule 2). `advisor-*` set `model: fable`. Pinning a worker's `model` to the session model is same-model dispatch. The harness's built-in Explore agent takes no effort of its own — given no explicit `model` it runs on the session model (capped at Opus on the Claude API), so an unpinned Explore costs session price. Claude-lane reports return inside the Task result; a background dispatch's report is read from that task's output file. Claude Code caps subagent nesting at three layers below the main session.

Agent files load only when the session starts. A file added or renamed mid-session cannot be dispatched — the call fails with `Agent type '<name>' not found` — so a change to this pool takes effect only after the session is restarted.

Every assistant record in `~/.claude/projects/<project>/<session>/subagents/agent-*.jsonl` carries the `model` and `effort` actually in force.

Model resolution order: a per-dispatch `model` wins, then the agent file's `model:`, then `CLAUDE_CODE_SUBAGENT_MODEL`, then the main session's model. Rule 2 of "The route gate" covers `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` and alias resolution.

Fable as the advisor needs usage credits enabled on the account. When a `fable` dispatch fails, treat it as an unavailable candidate and re-route (SKILL.md "Re-routing"). A model is a request, not an execution guarantee: cite a receipt's model as submitted, not observed, and read `message.model` in the subagent transcript for what ran.

A background subagent can be corrected while it runs. `SendMessage` to the `agentId` its dispatch returned, with no `name` needed and the route line first (SKILL.md "The route"), is delivered at the subagent's next tool call; while one long tool call is in progress, such as a foreground runner, the message waits until that call returns. A correction changes the contract: send one only when an Objective, Constraint or Verification item turns out wrong, and judge acceptance against the contract plus that message.

For a claude-lane subagent, the reuse window (SKILL.md "Session reuse") counts from the timestamp of the last assistant record in its `subagents/agent-<id>.jsonl`.

Contracts that run at the same time share one working directory only under the four conditions in SKILL.md "Parallelism"; otherwise each runs in its own `git worktree add` directory, with the claude-lane contract's Files and Verification commands pointing into it.

## The route and the preamble

A claude-lane dispatch has no runner to prepend it. The first line of its prompt is literally the route line; the second line is an instruction to read the preamble its role needs before anything else — `lane-preamble.md` for a worker, `lane-preamble-report.md` for an explorer or advisor — by its absolute path under this skill's base directory. A bare path label is not enough. Every `SendMessage` message to a subagent of this role pool also has the route line as its first line.

### The route gate

A plugin `PreToolUse` hook, `hooks/route-gate.py` (the **route gate**), checks every `Agent` dispatch whose `subagent_type` is `fable-advisor:*` and every `SendMessage` message to a subagent of this role pool. A failing call is denied, and the reason states the fix. For an `Agent` route error it gives a route line template for the route's tier (`mainstay` when no tier can be read), that cell's legal dials and, above `mainstay`, the legal basis kinds; when the derived dial sits in another tier's cell, write that tier with its basis, or change the model and agent file. For a `SendMessage` the template keeps the target's dial and names a tier whose cell holds it, or `same-model` for a worker on the session model. Correct the call as the reason says and send it again. The gate checks the submitted configuration; what ran is still the `message.model` in the subagent's record. The rules:

1. **Role.** The route's role matches the agent file's prefix: `explorer-*`, `worker-*` or `advisor-*`.
2. **Dial.** Every role-pool `Agent` dispatch carries an explicit `model`; the dial is that model with the agent file's `effort:`, so `explorer-h` with `sonnet` routes as `sonnet-5-5[high]`. An alias of the session model's family runs the session model; any other alias resolves through its `ANTHROPIC_DEFAULT_<FAMILY>_MODEL` variable when that is set, else to its profile anchor. A model that does not normalize to an anchor is denied: in a session on `claude-sonnet-4-5`, `sonnet` runs `claude-sonnet-4-5`. When `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is truthy, the host removes `model`, and the gate derives the dial from `CLAUDE_CODE_SUBAGENT_MODEL`, or from the session model when that variable is unset or `inherit`.
3. **Tier.** Except under `same-model` (rule 5), the dial sits in the Claude Code table's cell for the route's role and tier.
4. **Basis.** Above `mainstay`, the basis kind is one that SKILL.md's basis table accepts, with a non-empty ref.
5. **Same-model.** Only a `worker-*` dispatch takes `tier=same-model`, with basis kind `same-model`, and its model equals the session model: the `message.model` of the last assistant record in the session transcript that is not `<synthetic>`. A session's first reply has no such record, so a same-model dispatch there is denied. The artifact class stays the main agent's judgment.
6. **No `name`.** A role-pool dispatch with `name` is denied, because `name` voids the agent file's effort.
7. **`SendMessage`.** A message to a role-pool subagent, pauses and corrections included, has the route line as its first line, with the dial the target actually runs; the deny reason gives that dial. A message to a name, `main`, another session or an agent outside `fable-advisor:` is not checked, and neither is a subscription without a message or `TaskStop`. A target shaped like an agentId with no record in this session is denied.
8. **Deny.** An unreadable routing profile is denied too. The gate denies; it never asks.

The gate does not cover:

- A machine without Python: the gate lets the call through and writes one line to stderr, as the receipt gate does.
- Built-in agents (`general-purpose`, `Explore` and the like): they are outside this role pool.
