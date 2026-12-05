# 04 — 路由档案加高风险验收行

Status: ready-for-agent

上游：[spec](../spec.md)；[ADR 0039](../../../docs/adr/0039-review-severity-and-mechanical-checks.md) 决策 4 有约束力。执行者：普通 `worker`，因为路由档案记录的是椰椰声明的取值（`AGENTS.md`「User routing profile」）。解读已经椰椰确认（spec「椰椰的决定」第 4 项）。

## 契约

**Objective**：验收标准：

1. `plugin/skills/orchestration/routing-profile.md` 的「Advisor mapping」在「Acceptance shape」一行之后加一行：差异触及钱或计费、权限与登录、对外发送消息、关键数据写入或数据迁移的文件时，验收形状用 `crux`，即 `gpt-6.2-sol[xhigh]`。
2. 第一段的声明日期改为 2026-12-05。
3. 中文孪生 `docs/zh/skills/orchestration/routing-profile.md` 同步。

**Files**：上述两个文件。

**Interfaces**：两张候选表与其他映射行不变；`plugin/scripts/routing-profile.mjs` 与 `route-gate.py` 的解析不受影响。

**Constraints**：不改其他行。

**Verification**：`python3 tests/test_routing_profile_parity.py`；`python3 tests/test_shipped_wording.py`；`python3 tests/test_route_gate.py`；`python3 tests/test_runner_contract.py`。

## Comments
