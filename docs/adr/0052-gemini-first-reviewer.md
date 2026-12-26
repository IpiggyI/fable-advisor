# 0052 — 评审默认交给 Gemini，explorer 与 Claude 一侧的强度上调，换型号时派发入口自己换车道

- **Status**: accepted（2026-12-21 椰椰定下各格取值和版本号 7.4.1；随 7.4.1 发布；决策 1 的 `explorer` 行已被 [ADR 0054](./0054-widen-worker-default-review-slim-docs.md) 决策 4 删除，`advisor` 两格的顺序和 Gemini 的强度也已修订；决策 2、3、4 已被其决策 2、11 修订：评审默认改回 GPT，GPT 写过的改动由 Gemini 评审，不再按风险分两档）
- **Date**: 2026-12-21
- **影响范围**:
  - 路由档案 `plugin/skills/orchestration/routing-profile.md`；`scenes/review.md`、`plan-gate.md`、`agy-lane.md`、`SKILL.md`；代理文件 `explorer-mainstay`、`explorer-crux`、`advisor-mainstay`；以上各文件的 `docs/zh/` 孪生；`README.md`。
  - `plugin/scripts/dispatch.mjs`；测试 `tests/test_dispatch.py`、`tests/test_routing_defaults.py`。
  - 协调件：`CONTEXT.md`「agy lane」、`docs/agents/periodic-review.md`、两个版本字段。
- **关联**: 修订 [ADR 0045](./0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 2 的「不用于代码验收」、[ADR 0046](./0046-two-tiers-review-triage-worktree-slots.md) 决策 2 的填充表、[ADR 0048](./0048-gate-scope-and-non-git-runners.md) 决策 12、[ADR 0050](./0050-shrink-function-surface-reminders-not-refusals.md) 决策 6 和 11 的取值。写法沿用 [ADR 0051](./0051-claude-models-by-alias.md)。

## 背景

1. 编排和 `worker` 都由 Claude 与 GPT 承担。7.4.0 的评审默认取 GPT，GPT `worker` 的改动取 Claude，读者总是出自干活的两家之一。椰椰要一个完全的第三方。
2. ADR 0045 决策 2 只给 agy 车道开放方案与文案两类用途，代码验收留在 codex 车道。
3. `agy` 没有可靠的命令行只读模式。运行器按工具事件判写入，经命令间接写入的文件只在回执的 `commands` 里留下命令原文。

## 决策

1. **填充表。** 没有列出的格不变：

   | 角色 | `mainstay` | `crux` |
   |---|---|---|
   | explorer | `haiku[high*, xhigh]` | `sonnet[high*, xhigh]` › `opus[high*, xhigh]` |
   | worker | `sonnet[high*, xhigh]` › `gpt-6.3-astra[medium]` | 不变 |
   | advisor | `gemini-4-neon[high]` › `gpt-6.3-astra[medium]` › `opus[high]` › `fable[medium]` | `gemini-4-neon[xhigh]` › `gpt-6.3-astra[high*, xhigh]` › `opus[xhigh]` › `fable[high*, xhigh]` |

2. **评审默认交给 Gemini。** 验收形状和决策形状都取 `gemini-4-neon[high]`；高风险改动取 `crux` 的 `[xhigh]`。高风险按后果判断（2026-12-21 椰椰批准）：改动写错时，会不会让人多付或少付钱、让不该进的人进来、把消息发给不该收的人，或弄坏无法从别处还原的数据；只改文案、样式或注释的不算。原先按文件类别判断，会把支付页的文案改动算进来，又漏掉影响结算的公共函数。评审的触发条件不变（ADR 0050 决策 18）。
3. **合并过 Gemini 草案的方案交 GPT 复核。** 方案的一部分出自 Gemini，再由它评审就不是第三方。
4. **agy 车道不可用时换没有写这份改动的一家。** 自写与 Claude 的改动交 `gpt-6.3-astra`，GPT 的改动交 claude 车道的 `opus`。账号被封和未登录两类停下来告诉椰椰，不换读者。
5. **型号决定车道。** `dispatch.mjs --model` 收到 `gpt-` 开头的型号走 codex 车道，收到 `gemini-` 开头的型号走 agy 车道，其余走场景文件写的车道。`work` 场景配 Gemini 型号时报错，因为 agy 车道只读。这样 agy 不可用时，同一条评审命令加 `--model gpt-6.3-astra` 就能换读者。换型号时强度取运行器的默认值 `medium`，所以 `crux` 还要加 `--effort high`，档案的 advisor 映射写明了这条命令。
6. **写入风险照旧只记录。** 不加快照，不加副本。主代理在 `commands` 非空时核对 `git status` 与 `git diff`（ADR 0045 决策 2）。
7. **版本 7.4.1。** `AGENTS.md` 规定改一格升次版本；椰椰为本轮指定修订版本号，这一次以指定为准，规定不变。

## 未采纳

- **为评审新增副本隔离或内容快照**：椰椰在 ADR 0045 已否决，本次用途扩大没有带来新的实例。
- **agy 失败时由派发入口自动换车道**：换读者要先看改动出自哪一家，这由主代理判断；自动换还会绕过账号类错误的停止。

## 已知缺口

- 评审会让 `agy` 读到完整差异，也更可能运行命令。经命令写入的文件不会让这次运行失败。
- 没装 `agy` 的机器上，`--scene review` 以 `agy_unavailable` 结束，要加 `--model gpt-6.3-astra`。

## 复盘条件

椰椰要求先观察一段时间。窗口是两侧都更新到 7.4.1 之日起两周，口径见 [periodic-review.md](../agents/periodic-review.md)。

1. Gemini 的 `blocking` 发现经主代理核对后成立与被推翻的次数；推翻多于成立 → 重议决策 2。
2. Gemini 判 `ACCEPT` 之后又在同一份改动里发现 `blocking` 缺陷，1 次即报告。
3. agy 车道失败次数和改用 GPT 或 `opus` 的次数；失败占评审的一半以上 → 重议候选顺序。
4. 评审期间 `agy` 改动了工作区文件，1 次即重议决策 6。
