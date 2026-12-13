# 06 — runner 反哺三项：删除临时提示词文件、修正被拒规格的 `mode`、`dispatch.mjs` 加 `--title`

Status: resolved

依据：[`.scratch/feature/261212-backport-gemini-advisor-fixes/proposal.md`](../../../feature/261212-backport-gemini-advisor-fixes/proposal.md) 一.2(a)、一.3、一.4，以及该文件 `## Comments` 的分拣记录；椰椰 2026-12-12 选定这三项纳入 7.2.0。前置依赖：工单 01 至 04（已提交于 `73838a8`）。

## Objective

- `run-codex.mjs` 把提示词直接从内存写入 codex 子进程的 stdin，不再写临时文件再读回；子进程收到的字节不变。
- `run-codex.mjs` 在规格校验失败时，回执与台账的 `mode` 记录规格里写的 `implement` 或 `report`；规格的 `mode` 不是这两个值时，仍记 `implement`。
- `dispatch.mjs` 接受 `--title <text>`，按现行 `validateTitle` 校验后写进待处理规格的 `title`；标题不合规时在写任何文件之前拒绝。不传 `--title` 时行为不变。

## Files

- `plugin/scripts/run-codex.mjs`
- `plugin/scripts/dispatch.mjs`
- `tests/test_runner_contract.py`
- `tests/test_dispatch.py`
- `plugin/skills/orchestration/plan-gate.md` 与中文孪生 `docs/zh/skills/orchestration/plan-gate.md`：「Dispatch command」的命令格式补 `[--title <text>]`。

## 不做

- 提案一.1：删除型号白名单、未知型号透传（推翻 ADR 0003、ADR 0037，与 spec「不做清单」第 18 项冲突）。
- 提案一.2(b)：放宽 `validateTitle`（推翻 ADR 0034 决策 4）。
- 提案一.2(c)：从 `objective` 自动截取标题。
- 提案二、三。
- `run-agy.mjs` 的提示词文件：它有 ADR 0045 记录的用途，不动。

## Verification

1. `tests/test_runner_contract.py` 的 `case_mode_validation` 先改为精确断言：规格 `mode` 为 `report` 的被拒规格，回执 `mode` 必须是 `report`；其余记 `implement`。改代码前运行，确认它因本缺陷失败；改后通过。
2. `tests/test_dispatch.py` 新增：`--title` 写进规格；不合规的 `--title` 被拒且不留下待处理规格。
3. `python3 tests/test_runner_contract.py`、`python3 tests/test_dispatch.py`、`python3 tests/test_telemetry.py`；`grep -n "writePromptFile\|removePromptFile\|codex-prompt" plugin/scripts/run-codex.mjs` 无输出。
4. `python3 tests/test_context_budget.py`、`python3 tests/test_zh_mirror.py`、`python3 tests/test_shipped_wording.py`。
5. 第 3 层：插件 advisor 审路径范围差异。

## Comments

- 2026-12-12 主代理自做并验收（基线 `314b385`；改动共 6 个文件，新增 19 行、删除 29 行）：
  - V1：`case_mode_validation` 改为精确断言后，改代码前运行失败：`FAIL mode validation — AssertionError: ('report', 'implement')`（27/28）。改后 28/28。
  - V2：`tests/test_dispatch.py` 新增 `test_title_reaches_pending_spec_only_when_given`，并在 `test_argument_errors_leave_no_spec` 加一例 `--title "Ticket 06: fix"`。变异核对：删去 `validateTitle` 调用后，拒绝一例失败；删去 `spec.title` 赋值后，新测试失败。两处都已恢复，恢复后测试通过。
  - V3：`test_runner_contract.py` 28/28；`test_dispatch.py` OK；`test_telemetry.py` OK；`grep -n "writePromptFile\|removePromptFile\|codex-prompt" plugin/scripts/run-codex.mjs` 无输出。
  - V4：`test_context_budget.py` 7/7；`test_zh_mirror.py` 28/28；`test_shipped_wording.py` 78/78。`plan-gate.md` 为 4,794 / 5,000 字符，只在命令格式里加了 `[--title <text>]`，孪生同步。
  - V5：第 3 层由 codex 车道报告模式审查，路由 `Route: role=advisor tier=mainstay dial=gpt-6.3-astra[medium]`，回执 `1c77079c…`，会话 `01a26bc2-dbd5-74d3-ad35-2e71bf62a8ff`。结论 ACCEPT，零发现。
