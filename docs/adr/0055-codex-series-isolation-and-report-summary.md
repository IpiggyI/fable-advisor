# 0055 — 调用 Codex 时停用 Codex Advisor，GPT 按系列选最新型号，执行报告直接进摘要

- **Status**: accepted（2026-12-28 椰椰批准方案，并选定场景默认写系列名）
- **Date**: 2026-12-28
- **影响范围**:
  - 脚本与钩子：`run-codex.mjs`、`dispatch.mjs`、新增 `codex-models.mjs`、`subagent-start.py`。
  - 规则文字：`plugin/skills/orchestration/` 的判断卡、技能正文、两份前言、路由档案与三份场景，`plugin/agents/advisor.md`，以及它们的 `docs/zh/` 孪生；`README.md`。
  - 协调件：`AGENTS.md`「Canonical notation for the user's declarations」、`CONTEXT.md`。
- **关联**: [规格](../../.scratch/feature/261228-adopt-codex-delegation-handoff/spec.md)。修订 [ADR 0051](./0051-claude-models-by-alias.md) 决策 2、4 中 GPT 的部分；补充 [ADR 0054](./0054-widen-worker-default-review-slim-docs.md) 决策 7、10。

## 背景

1. `codex-advisor` 面向直接使用 Codex 的主会话。本插件把 Codex 当执行端时，它的技能和钩子也会加载，两套编排规则同时出现。
2. 场景与档案写死 `gpt-6.3-astra`。GPT 换代要改文件并发版，之前一直派旧型号。
3. 规划与评审共用一份只读前言，规划也收到评审的分级和裁决要求。
4. 执行者遇到契约里的错误前提时，旧规则让它做完不受影响的部分再报告，可能在错误方向上继续。
5. `--scene work` 的输出没有执行报告。主代理不另读回执，就看不到执行者写的缺口。

## 决策

1. **只停用 `codex-advisor`。** 新建和续用都传 `-c plugins.codex-advisor@codex-advisor.enabled=false`，保留 Codex 原生子代理和其他插件。没有安装该插件时，这个参数没有影响。独立安装在 `$CODEX_HOME/agents` 的角色仍然可见。
2. **GPT 型号写系列名。** 运行器用 `codex debug models` 取 `luna`、`sol`、`astra` 中该系列版本号最大的可见型号。读不到目录、系列没有候选、强度不受支持或同时使用配置档时，以 `model_unresolved` 停下并写明可用项，不换档。完整型号原样传递；它与场景拨盘同系列时，沿用拨盘的强度。
3. **续用保留原选择。** 车道、完整型号和强度取自该会话最近的回执；`--effort` 或 `--model` 里的完整型号可以改掉它们；换到另一个系列时要写完整型号，或新开会话。目录更新不会让进行中的会话换型号。
4. **评审分级只给评审。** 它移到 `scenes/review.md`；插件的 `advisor` 由钩子注入同一段，规则仍只有一处。
5. **待验证假设可以由执行者推翻，既定前提不可以。** 主代理把猜测标为 `to verify`。执行者判断既定前提必须推翻时，立即停止并报告，由主代理决定是否重新派发。
6. **摘要直接给出执行报告，缺口在前。** 报告过长时先保留 `GAPS`，并写明有截断；报告缺失或没有 `GAPS` 一节时明确说出，不当作没有缺口。

## 已知缺口

- `-c` 在 Codex CLI 0.180.0 已标为弃用；`codex debug models` 是调试命令，输出格式没有稳定性承诺。Codex 升级后要复测这两处。
- 新型号自动生效时，同一强度的效果和用量可能与旧型号不同，插件不会提示。
- 目录按 Codex 当前登录和默认配置返回，不证明某次派发一定能用该型号；不能用时由 Codex 报错。

## 复盘条件

- Codex 提供在 `exec` 里按系列选型号的参数，或不再接受 `-c`。
- 某次 GPT 换代后，默认型号明显不合适：派发时用 `--model` 写完整型号，再决定是否调整场景的强度。
- 执行者因既定前提停下，而主代理仍当作完成，2 次：在脚本输出里加提示。
