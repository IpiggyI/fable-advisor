# 05 — 删除批次调度器

Status: resolved

Blocked by: 03, 04

依据：[规格](../spec.md)实现决定第 16 条；自检报告 5.0、5.2。

## 要做什么

批次调度器只运行过 1 次冒烟测试，整体删除。

- 删除调度器脚本 `run-batch.mjs`、它的两份测试（`test_batch_scheduler.py`、`test_batch_lifecycle_windows.cjs`）、它的文档 `batch-scheduler.md` 和中文孪生，以及字符上限测试里它的条目。
- 清掉其他部件对它的引用：收尾关口认运行器命令的名单；会话开始钩子对批次文件的清理；运行器共用内核和 agy 运行器里只为它服务的部分；`docs/agents/issue-tracker.md` 里提到它的一句。
- 「并发写入要隔离」「合并之后再验证」两条做法留在技能正文的并行规则里，由工单 08 落字。

## 验收标准

- [x] `plugin/`、`tests/`、`docs/agents/` 里检索不到 `run-batch` 和 `batch-scheduler`。
- [x] 留下的运行器共用内核没有只被调度器用到的导出。
- [x] 会话开始钩子仍然清理过期回执和运行中标记，并保护待验收规格对应的回执。
- [x] `python3 tests/test_session_start.py`、`test_receipt_gate.py`、`test_runner_contract.py`、`test_runner_lifecycle.py`、`test_agy_runner.py`、`test_context_budget.py`、`test_zh_mirror.py` 通过。

## Comments

- 2026-12-21：与工单 06 合成一张契约，交 codex 车道 `gpt-6.3-astra[medium]`，续用工单 04 的会话 `01a29902-96ac-7632-8305-cfd711b15dc0`；钩子一侧（收尾关口的运行器名单、会话开始钩子的批次清理）已随工单 11 的契约完成。回执 `complete`，11 条验证全部退出 0。验收标准第 4 条里的 `test_receipt_gate.py` 已由工单 11 改名为 `test_receipt_reminder.py`，按新名运行。第 1 层验收读了 `dispatch.mjs`、`run-agy.mjs`、`runner-common.mjs` 的差异：`takeBatchPid`、`latestLaneActivity`、`claimMarker` 的批次接管分支、`CODEX_ROUTE_MODELS` 已删，`MARKER_STALE_MS` 和 `claimMarker` 不再导出；`docs/agents/issue-tracker.md` 的那半句已在工单 02 改掉。
- 验收标准第 1 条还没满足：`plugin/skills/orchestration/SKILL.md`、`plan-gate.md`（工单 08）和 `runners.md`（工单 09）的正文及中文孪生仍提到 `batch-scheduler` 或 `run-batch`。08、09 改完后复查，再关闭本工单。
- 2026-12-21：工单 08、09 改完后复查，`grep -rln -e run-batch -e batch-scheduler plugin tests docs/agents docs/zh` 没有命中（退出码 1）。四条验收标准都满足，关闭。
