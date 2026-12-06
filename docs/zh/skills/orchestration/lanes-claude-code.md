# Claude Code 中的 claude lane

在 Claude Code 中第一次派发 `claude lane` 之前阅读本文。`claude lane` 是普通的子代理派发，无 runner。codex CLI 缺失时，它让插件保持自包含。它的角色池按（角色，effort）每组一份 agent 文件随插件发布，派发时寻址为 `fable-advisor:<name>`，名字里的强度用缩写（`l`、`md`、`h`、`xh`）：`explorer-md`、`explorer-h`、`explorer-xh`、`worker-md`、`worker-h`、`worker-xh`、`advisor-l`、`advisor-md`、`advisor-h`、`advisor-xh`。因为 effort 没有按次参数而 model 有，拨盘被拆成两半：文件定死 effort，派发时的 `model` 选定具体填充。所以 `explorer-*` 与 `worker-*` 根本不带 `model:` 键——派发时省略 `model`，跑的是 `CLAUDE_CODE_SUBAGENT_MODEL`，该变量未设时跑会话模型，而不是填充表点名的那个填充；因此路由门拒绝不带 `model` 的本角色池派发（「路由门」规则 2）。`advisor-*` 都写 `model: fable`。把一个 `worker` 的 `model` 钉为会话模型，即同模派发。宿主内置的 `Explore` agent 自己没有 effort——不给显式 `model` 时它跑在会话模型上（Claude API 上封顶为 Opus），因此未钉死的 `Explore` 按会话价格计费。`claude lane` 的报告在 `Task` 结果内返回；后台派发的报告从该任务的输出文件读取。Claude Code 把主会话之下的子代理嵌套限制为三层。

agent 文件只在会话启动时加载。会话中途新增或改名的文件无法派发——调用会以 `Agent type '<name>' not found` 失败——所以对这个角色池的改动只有在会话重启之后才生效。

`~/.claude/projects/<项目>/<会话>/subagents/agent-*.jsonl` 里的每条 assistant 记录都带着实际生效的 `model` 与 `effort`。

模型解析顺序：按次 `model` 优先，然后是 agent 文件的 `model:`，然后是 `CLAUDE_CODE_SUBAGENT_MODEL`，最后是主会话模型。`CLAUDE_CODE_SUBAGENT_MODEL_FORCE` 与别名解析见「路由门」规则 2。

Fable 作为 advisor 需要账户启用 usage credits。`fable` 派发失败时，把它当作不可用的候选，按 SKILL.md「改道」改道。模型是请求值，不是执行保证：引用 receipt 的模型时写提交值，不是观测值；实际运行的模型看子代理转写里的 `message.model`。

后台子代理可以在运行中被纠偏。按派发结果返回的 `agentId` 调用 `SendMessage`，不需要 `name`，第一行是路由行（SKILL.md「路由」），消息在子代理下一次调用工具时送达；子代理正在执行一次很长的工具调用时（例如在前台运行 runner），消息要等那次调用返回。纠偏会改变契约：只在 Objective、Constraint 或 Verification 某一项被发现有错时发送，验收依据契约加这条消息。

`claude lane` 子代理的续用窗口（SKILL.md「会话续用」）从它的 `subagents/agent-<id>.jsonl` 里最后一条 assistant 记录的时刻算起。

同时进行的契约只在满足 SKILL.md「并行」里的四个条件时共用一个工作目录；否则各在自己的 `git worktree add` 目录里运行，`claude lane` 契约的 Files 与 Verification 命令指向其中。

## 路由与前言

`claude lane` 派发没有 runner 替它前置前言。它的提示第一行就是路由行本身；第二行是一条指令：先于其他一切，按绝对路径读取其角色所需的前言——`worker` 读 `lane-preamble.md`，`explorer` 或 `advisor` 读 `lane-preamble-report.md`——路径取自本技能的基础目录。只写一行裸路径标签不够。发给本角色池子代理的每条 `SendMessage` 消息，第一行同样是路由行。

### 路由门

插件的 `PreToolUse` 钩子 `hooks/route-gate.py`（**路由门**，`route gate`）校验每一次 `subagent_type` 为 `fable-advisor:*` 的 `Agent` 派发，以及每一条发给本角色池子代理的 `SendMessage` 消息。未通过的调用被拒绝，理由写明改法。`Agent` 的路由有误时，理由给出按路由所写档位填写的路由行模板（读不出档位时按 `mainstay`）、那一格的合法拨盘，以及高于 `mainstay` 时合法的依据种类；推出的拨盘落在另一档位的格里时，改写那个档位并带上它的依据，或者改型号与 agent 文件。对 `SendMessage`，模板保留目标的拨盘，并写出一个格里含有该拨盘的档位；目标是跑在会话型号上的 `worker` 时，写 `same-model`。按理由所说改正调用后重新发出。路由门校验提交的配置；实际运行的型号仍以子代理记录里的 `message.model` 为准。规则如下：

1. **角色。** 路由写的角色与 agent 文件的前缀一致：`explorer-*`、`worker-*` 或 `advisor-*`。
2. **拨盘。** 本角色池的每次 `Agent` 派发都显式带 `model`；拨盘是这个型号加 agent 文件的 `effort:`，所以 `explorer-h` 配 `sonnet` 的路由写 `sonnet-5-5[high]`。别名所属家族与会话型号相同时，跑会话型号；其他别名在设了它的 `ANTHROPIC_DEFAULT_<FAMILY>_MODEL` 变量时按变量解析，否则对应到它的档案锚点。规范化后不是锚点型号的，拒绝：在跑 `claude-sonnet-4-5` 的会话里，`sonnet` 跑的是 `claude-sonnet-4-5`。`CLAUDE_CODE_SUBAGENT_MODEL_FORCE` 为真时，宿主去掉 `model`，路由门改按 `CLAUDE_CODE_SUBAGENT_MODEL` 推出拨盘，该变量未设或为 `inherit` 时按会话型号推出。
3. **档位。** 除 `same-model`（规则 5）外，拨盘出现在 Claude Code 表里，路由所写角色、档位的那一格。
4. **依据。** 高于 `mainstay` 时，依据种类是 SKILL.md 依据表接受的一种，且 `ref` 非空。
5. **同模派发。** 只有 `worker-*` 派发可以写 `tier=same-model`，依据种类为 `same-model`，且它的型号与会话型号相同；会话型号取会话记录里最后一条不是 `<synthetic>` 的 assistant 记录的 `message.model`。会话的第一条回复之前没有这样的记录，所以在那里做的同模派发会被拒绝。产物类别仍由主代理判断。
6. **不带 `name`。** 带 `name` 的本角色池派发一律拒绝，因为 `name` 会让 agent 文件的强度失效。
7. **`SendMessage`。** 发给本角色池子代理的消息，暂停、纠正等消息在内，第一行是路由行，拨盘写目标实际运行的拨盘；拒绝理由给出这个拨盘。发给名字、`main`、别的会话或 `fable-advisor:` 之外的 agent 的消息不受校验，不带消息的订阅和 `TaskStop` 也不受校验。形如 agentId、却在本会话找不到记录的目标，拒绝。
8. **拒绝。** 路由档案读不出也拒绝。路由门只拒绝，从不询问。

路由门覆盖不到：

- 没有 Python 的机器：路由门放行，并向 stderr 写一行说明，与 receipt gate 相同。
- 内置代理（`general-purpose`、`Explore` 等）：它们不属于本角色池。
