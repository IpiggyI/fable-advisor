# 规则触发频次（工单 10，E1）

2026-12-06，主代理。只含计数，不含路径、提示词或会话内容。

## 口径

- 范围：两侧 Claude Code 主会话记录（WSL 与 Windows 各一个 `projects` 目录；四个配置目录都链接到同一个目录，已去重），时间从 6.0.0 发布（提交 `50e1151`，2026-09-27）到 2026-12-06。只计加载过编排技能、派过角色池或跑过 runner 的会话，共 **119 个**。不含子代理记录。
- 脚本：`evidence/scripts/rule_frequency.py`（本机保留，不入库）。
- 「很少触发」的阈值在统计之前定好：触发事件只出现在 **2 个及以下会话**里。依据：ADR 0038 复盘条件第 1、2、4 条都以 3 次作为「反复出现」的门槛，低于 3 就不算反复出现。
- 偏差：119 个会话含本仓库自己的开发会话，runner 调用次数里有人工测试 runner 的命令，次数偏高；关键词类计数只抓固定说法，会漏掉换了说法的情形。所以非零计数偏高，零计数可能偏低，但方向可靠：一段规则在 119 个会话里一次都没被触发，不会是噪音造成的。

## 结果

| 事件 | 会话数 | 次数 | 对应规则 | 判定 |
|---|---|---|---|---|
| 竞速两份填充（关键词） | 0 | 0 | `SKILL.md`「Parallelism」末段 | 很少触发：移进按事件读取的文件，`SKILL.md` 留指针 |
| 写交接车道规格（`.fable-advisor/handoff/`） | 0 | 0 | `SKILL.md`「The handoff declaration」 | 很少触发：声明规则移进 `handoff-lane.md`，`SKILL.md` 留指针 |
| 超窗复用（关键词） | 1 | 1 | `SKILL.md`「Session reuse」例外 | 很少触发；C1-3 起由 runner 机械检查，散文压缩，保留 runner 拒绝信息指向的那几项要求 |
| 低置信度出口（关键词） | 0 | 0 | `SKILL.md`「The low-confidence escape hatch」 | 检测只能抓固定说法；它是高风险任务的安全规则，按 ADR 0043 决策 3 第 5 条属于判断类，保留 |
| `rescue` 档派发 | 1 | 1 | 升级梯 | 升级梯属于判断类核心，保留 |
| 依据为 `failure` 的升档 | 0 | 0 | 升级梯 R2 | 同上 |
| 报告模式规格 | 4 | 6 | `runners.md`「Report mode」 | 保留 |
| 带 `resume_session_id` 的规格 | 4 | 7 | 返工票、续用 | 保留 |
| 运行中 `kill <pid>` | 12 | 27 | 运行中纠偏 | 保留 |
| `TaskStop` | 6 | 10 | 运行中纠偏的注意事项 | 保留 |
| 同一条命令里 runner 加轮询关键词 | 11 | 20 | 「Waiting through Bash」禁止自写等待循环 | 有散文仍有违规，保留；以后的版本可重议拦截钩子 |
| 回执 `verification_failed` | 4 | 4 | `runners.md` 第 4 节 | C1-2 起由 `next_action` 给出处置，逐类散文压缩为指针 |
| 回执 `timeout`、`no_diff`、`git_status_failed` | 各 1 | 各 1 | 同上 | 同上 |
| 回执 `idle_timeout`、`interrupted`、`unexpected_diff`、`empty_report`、`spec_invalid` | 0 | 0 | 同上 | 同上 |
| 路由门拒绝 | 33 | 64 | `lanes-claude-code.md`「The route gate」 | 拒绝常见；C1-1 起拒绝信息写明改法，细则压缩 |
| 派发带 `name` | 0 | 0 | 路由门规则 6 | 由路由门拒绝并说明改法，散文留一句 |
| 同模派发 | 8 | 12 | 同模派发 | 保留 |
| 给角色池子代理的 `SendMessage` | 42 | 149 | 续派、纠偏 | 保留 |
| `git worktree add` | 32 | 64 | 隔离 | 保留 |
| 回执门阻断 | 12 | 17 | 回执门 | 保留 |
| claude 车道派发 | 70 | 315 | — | 背景量 |
| `mainstay` / `crux` 路由行 | 50 / 25 | 189 / 79 | — | 背景量 |
