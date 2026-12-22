# Claude Code 中的 claude lane

在 Claude Code 中第一次派发 `claude lane` 之前阅读本文。`claude lane` 是普通的子代理派发，无 runner。它的角色池按（角色，档位）每组一份 agent 文件，派发时寻址为 `fable-advisor:<角色>-<档位>`：`explorer-mainstay`、`explorer-crux`、`worker-mainstay`、`worker-crux`、`advisor-mainstay`、`advisor-crux`。每份文件的 `model` 与 `effort` 是路由档案中该角色、该档位那一格的第一个 Claude 拨盘，所以按默认派发时两者都不传。要用格内其他拨盘时，按次传入 `model` 与 `effort`，两者都覆盖文件的值；`model` 只接受别名 `haiku`、`sonnet`、`opus`、`fable`。派发不带 `name`。同模派发是 `worker-mainstay`，`model` 钉为会话模型。

agent 文件只在会话启动时加载：会话中途新增或改名的文件，在会话重启之前无法派发。Claude Code 把主会话之下的子代理嵌套限制为三层。后台派发的报告从该任务的输出文件读取。

模型是请求值，不是执行保证。`~/.claude/projects/<项目>/<会话>/subagents/agent-*.jsonl` 里的每条 assistant 记录都带着生效的 `model` 与 `effort`；引用一次派发的模型时写提交值，实际运行的模型看其中的 `message.model`。与会话型号同家族的别名跑会话型号：在跑 `claude-sonnet-4-5` 的会话里，`sonnet` 跑的是 `claude-sonnet-4-5`。`fable` 派发失败（它需要账户有 usage credits）时，它是不可用的候选：按 SKILL.md「改道」改道。

后台子代理可以在运行中被纠偏：按派发结果返回的 `agentId` 发出的 `SendMessage`，在子代理下一次调用工具时送达，正在进行的长工具调用要先返回。只在 Objective、Constraint 或 Verification 某一项被发现有错时发送，验收依据契约加这条消息。子代理的续用窗口（SKILL.md「会话续用」）从它的 `subagents/agent-<id>.jsonl` 里最后一条 assistant 记录的时刻算起。

## 前言

插件的 `SubagentStart` 钩子注入子代理角色所需的执行侧前言，所以提示里不指向它。这个钩子与 SessionStart 钩子一样需要 Python：会话上下文里没有 SessionStart 钩子注入的判断卡时，提示的第一行给出前言的绝对路径。派发提示和后续的 `SendMessage` 都不写路由行。
