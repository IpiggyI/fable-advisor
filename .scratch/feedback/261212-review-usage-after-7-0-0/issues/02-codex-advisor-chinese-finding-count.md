# 02 — run-codex.mjs 台账解析漏计中文分组格式的 advisor 发现数量

Status: resolved

关联：[7.0.0 使用核查与问题汇总](../problem-report.md)、[ADR 0039](../../../../docs/adr/0039-review-severity-and-mechanical-checks.md)、[ADR 0041](../../../../docs/adr/0041-telemetry-and-audit.md)、[run-codex.mjs](../../../../plugin/scripts/run-codex.mjs)、[lane-preamble-report.md](../../../../plugin/skills/orchestration/lane-preamble-report.md)。

## 现象与复现证据（已核实）

在 7.0.0 唯一一次通过 `codex` 车道运行的跨厂商插件 `advisor` 验收会话 `c096f052`（`2026-12-09`，报告模式，`gpt-6.2-sol`，`medium` 档）中，两轮验收报告均输出了明确的裁决、阻断项与建议项，但写入 `~/.fable-advisor/telemetry.jsonl` 的两条 `runner_receipt` 事件都将 `blocking_count` 与 `suggestion_count` 记为了 `0`：

1. **第 1 轮（`spec_hash` 前缀 `1c5701dd`，`12:05:02Z`）：** 报告文本开头为 `椰椰，**ACCEPT-WITH-REWORK**。四项阻断需要修正后复验。`，随后以独立小标题 `**阻断（blocking）**` 分组列出 `1.` 至 `4.` 共 `4` 项阻断。台账记录 `verdict: "ACCEPT-WITH-REWORK"`、`blocking_count: 0`、`suggestion_count: 0`。
2. **第 2 轮（`spec_hash` 前缀 `d032c131`，`12:09:06Z`）：** 报告文本开头为 `椰椰，**ACCEPT-WITH-REWORK**。第 1 项通过……第 2 项降为建议，第 4 项仍阻断验收。`，随后以 `**阻断（blocking）**` 列出 `1` 项阻断，以 `**建议（suggestion）**` 列出 `1` 项建议。台账记录 `verdict: "ACCEPT-WITH-REWORK"`、`blocking_count: 0`、`suggestion_count: 0`。

## 根因定位（已核实）

问题位于 `plugin/scripts/run-codex.mjs:933-939`：

```js
    if (mode === "report" && role === "advisor") {
      fields.verdict = report.match(/\b(?:ACCEPT-WITH-REWORK|REJECT|ACCEPT)\b/)?.[0] ?? null;
      const markers = report.matchAll(/^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)?(?:\*\*|`|\[)?(blocking|suggestion)(?:\*\*|`|\]|[ \t]*:|[ \t]*$)/gim);
      fields.blocking_count = 0;
      fields.suggestion_count = 0;
      for (const [, marker] of markers) fields[`${marker.toLowerCase()}_count`] += 1;
    }
```

第 935 行的正则表达式要求 `blocking` 或 `suggestion` 必须出现在行首（允许前置列表标记及 `**`、`` ` ``、`[` 包裹），但中文评审报告常采用中文分组标题（如 `**阻断（blocking）**`、`### 建议（suggestion）`）再在标题下逐条列举发现。由于行首是中文词汇而非 `blocking` 或 `suggestion`，整段正则零匹配，计数退化为 `0`。

## 影响

ADR 0041 的复盘条件 `0039-2`（「被标为 `suggestion` 的问题之后造成缺陷」）与 `scripts/audit-telemetry.py` 依赖 `runner_receipt.suggestion_count > 0` 检索需要回溯的 `advisor` 回执；该缺陷会导致所有采用中文分组标题的跨厂商验收报告被静默漏报，同时也使 `blocking_count` 无法反映实际阻断项数。

## 候选修复方向与验收要点（未定案）

1. **代码侧（推荐为主）：** 改进 `plugin/scripts/run-codex.mjs:935-938` 的发现计数逻辑，兼容三种格式：
   - 原有行首独立标记（含 `- blocking: ...`、`**blocking** ...` 等）；
   - 带中文标签的前置标记（如 `- **阻断（blocking）**：...`、`- [blocking] ...`）；
   - 分组小标题模式（如 `**阻断（blocking）**` 或 `### 建议 (suggestion)` 下的列表条目，直到下一个分组标题或非列表正文结束；仅在标题下无任何列表项且不含逐条行首标记时避免误计）。
   - 在 `tests/test_telemetry.py` 中补充中英文逐条标记与中英文分组标题的计数测试。
2. **随包散文侧（可选）：** 评估是否在 `plugin/skills/orchestration/lane-preamble-report.md` 第 5 节补充格式约束要求每条发现行自带 `blocking` 或 `suggestion` 标记（注意该文件属交付物散文，修改需同步 `docs/zh/` 孪生）。

## Comments

- 2026-12-12 主代理（椰椰选定标为 `resolved`）：缺陷已在 7.1.0 由 [swimlane-7-1 工单 04](../../../feature/261212-add-swimlane-workflow-7-1-0/issues/04-codex-finding-count-and-audit-prefilter.md) 修复；7.2.0 的 [ADR 0047](../../../../docs/adr/0047-remove-telemetry-on-demand-review.md) 又删除了台账与发现计数解析，本工单不再有待办。
