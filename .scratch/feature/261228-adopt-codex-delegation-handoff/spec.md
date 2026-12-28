# 调用 Codex 时的隔离、按系列选型、续用与执行摘要

Status: resolved

来源：`codex-advisor` 仓库 `.scratch/explorer-to-worker/handoffs/fable-advisor.md`（2026-12-27）。椰椰 2026-12-28 批准本方案，选定场景默认写系列名，完成后只在本地提交。`gemini-advisor` 随后移植同一设计。

## 决定

1. **只停用 Codex Advisor。** `run-codex.mjs` 新建和续用都传 `-c plugins.codex-advisor@codex-advisor.enabled=false`，不改其他参数及其顺序。
2. **系列名。** `luna`、`sol`、`astra` 是 GPT 系列。场景拨盘与路由档案写系列名。运行器启动 Codex 前运行 `codex debug models`，取该系列版本号最大的可见型号，把完整型号传给 Codex。
   - 候选：`slug` 匹配 `gpt-<数字版本>-<系列>` 且 `visibility` 为 `list`；逐段按数字比较。
   - 目录读不到、系列没有候选、所选强度不在该型号的 `supported_reasoning_levels` 里、或者同时传了 `profile`：以 `model_unresolved` 结束，写明原因和可用项，不换档。`codex debug models` 不接受 `--profile`，所以带配置档时要求完整型号。
   - 完整型号原样传递，不读目录。默认强度按系列取：`luna` 为 `xhigh`，`sol` 为 `high`，`astra` 为 `medium`；`terra` 保持 `high`。
3. **续用保留原选择。** `dispatch.mjs --resume` 从该会话最近一份回执取车道、完整型号和强度。显式的 `--effort` 优先；显式的 `--model` 是完整型号时优先；写同一系列名时仍用原型号；写另一个系列名时报错，要求写完整型号或新开会话。找不到回执时报错，要求写完整型号和强度。会话属于另一条车道时报错。运行器收到续用而型号缺失或只是系列名时，以 `spec_invalid` 结束。
4. **评审规则只给评审。** 评审分级从只读前言移到 `scenes/review.md` 的「Findings」。SubagentStart 钩子给插件的 `advisor` 注入只读前言，再加 `scenes/review.md` 从「## Findings」起的内容。
5. **待验证假设与既定前提。** 见 `lane-preamble.md`。`GAPS` 移到报告最前面。
6. **摘要直接给出执行报告。** `--scene work` 结束时，标准输出含执行报告，`GAPS` 不会因截断丢失。

## Batch checks

- 全部 `tests/test_*.py`：主代理，代码验收之后和提交之前。结果：14 个文件全部通过。Windows 原生的 `test_runner_lifecycle_windows.cjs` 通过。
- WSL 与 Windows 各一次真实的新建和续用：主代理，评审之后。结果：通过，Codex CLI 0.180.0。WSL 用评审场景，`astra` 解析为 `gpt-6.3-astra[high]`；Windows 用执行场景，`sol` 解析为 `gpt-6.2-sol[low]`，执行者推翻了标为待验证的错误猜测并继续。续用都沿用原会话、型号和强度。

## Comments

- 2026-12-28：GPT 评审两轮，首轮 `ACCEPT-WITH-REWORK`（四项发现均已修复），第二轮 `ACCEPT`。没有保留证据文件。
