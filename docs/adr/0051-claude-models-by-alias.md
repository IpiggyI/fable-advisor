# 0051 — 路由档案用别名写 Claude 型号，不带版本号

- **Status**: accepted（2026-12-21 椰椰提出，经选择题批准，并选定「换代不重估」；随 7.4.1 发布）
- **Date**: 2026-12-21
- **影响范围**:
  - 路由档案 `plugin/skills/orchestration/routing-profile.md` 及其 `docs/zh/` 孪生；`README.md`。
  - 测试 `tests/test_shipped_wording.py`、`tests/test_routing_defaults.py`。
  - 协调件：`AGENTS.md`「Canonical notation for the user's declarations」、`CONTEXT.md`「别名槽位」、`docs/agents/periodic-review.md`。
- **关联**: [ADR 0016](./0016-effort-per-agent-file-role-pool.md)、[ADR 0021](./0021-tiers-mainstay-crux-rescue.md)、[ADR 0050](./0050-shrink-function-surface-reminders-not-refusals.md)。本 ADR 改掉「声明里的 Claude 型号一律写完整 id」的写法约定，以及档案「任一相关模型换代时重估」中 Claude 的部分。

## 背景

1. claude 车道按别名派发：7.4.0 的六个代理文件的 `model` 是 `haiku`、`sonnet` 或 `opus`，档案规定按次派发的 `model` 也用别名。带版本号的写法（如 `opus-5-5`）只出现在档案、说明文字和测试里。
2. 别名指向的型号由 Claude Code 决定。型号换代后派发会直接用新型号，档案里的版本号却要改文件并发版才能更新，在这之前与实际运行的型号不符。

## 决策

1. **Claude 型号写别名。** 档案的锚点、表格、升档示例与 advisor 映射都写 `haiku`、`sonnet`、`opus`、`fable`，拨盘写成 `opus[medium*, high]`。
2. **GPT 与 Gemini 仍写完整 id。**（GPT 部分由 [ADR 0055](./0055-codex-series-isolation-and-report-summary.md) 修订为写系列名。） 两个运行器把 `model` 原样交给各自的命令行，场景文件与运行器的已知型号表也用完整 id。
3. **Claude 换代不触发重估。** 条目的强度沿用到别名指向的新型号；椰椰觉得不合适时再改。GPT 与 Gemini 换代仍重估。
4. **测试守住写法。** 锚点只接受四个别名和 `gpt-`、`gemini-` 开头的 id；随插件发布的文字里出现带版本号的 Claude 名称即失败。`claude-…` 形式的完整 id 例外，它用来说明实际运行的型号。`README.md` 含升级历史，不查这一条，仍查拨盘和已知的松散写法。

## 后果

- Claude 型号升级时，档案与文档不用改。
- 同一个强度名在新旧型号上的效果和用量可能不同，插件不会提示。
- 别名不保证指向最新型号：环境变量可以改变指向，与会话型号同家族的别名运行会话型号。要知道一次派发实际用了什么，读子代理记录的 `message.model`。

## 复盘条件

- Claude Code 改变别名的集合或解析方式。
- 某次 Claude 换代后，原有强度明显不合适。
