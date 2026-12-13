# 04 — 路由档案加高风险验收行

Status: resolved

上游：[spec](../spec.md)；[ADR 0039](../../../../docs/adr/0039-review-severity-and-mechanical-checks.md) 决策 4 有约束力。执行者：普通 `worker`，因为路由档案记录的是椰椰声明的取值（`AGENTS.md`「User routing profile」）。解读已经椰椰确认（spec「椰椰的决定」第 4 项）。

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

- 2026-12-05 验收通过。执行：claude 车道 `worker`，`sonnet-5-5[high]`，在独立工作树里改，差异已应用到主工作区。四项检查中，`test_routing_profile_parity.py` 29/29、`test_shipped_wording.py` 49/49、`test_route_gate.py` 45/45 通过。`test_runner_contract.py` 有间歇失败：车道跑 4 次失败 1 次，主代理复跑 3 次失败 1 次，失败的都是 `idle diagnostic` 用例（`max_idle_ms` 与 `end_to_close_ms` 的时间断言）。失败时另一条 codex 车道在并发运行；本工单只改两份 md，不涉及 runner。这条间歇失败留给批次全量测试复核。
- 2026-12-05 补做第 3 层验收。`sonnet-5-5` 和主代理同属 Claude 家族，按 6.7.0 的「同家族差异」规则本应走第 3 层，首次验收时漏了。这次由插件 `advisor` 做（codex 车道报告模式，`gpt-6.2-sol[medium]`，和工单 06 合在一次），结论 `ACCEPT`：三项标准都满足，两套解析器读出的候选表在提交前后一致。
