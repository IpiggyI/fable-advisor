# 03 — 删减机械检查守住的散文

Status: ready-for-agent

上游：[spec](../spec.md)；[ADR 0039](../../../docs/adr/0039-review-severity-and-mechanical-checks.md) 决策 5、[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 14 有约束力。依赖工单 02（两张工单改同一批文件）与工单 05（调度器接口以验收后的实现为准）验收通过。

## 第一步：删减清单（`explorer`）

扫描 `plugin/**` 下的运行时 md，找出由以下检查强制执行的规则：
- `plugin/hooks/route-gate.py`；
- `plugin/scripts/run-codex.mjs` 与 `run-grok.mjs` 的 spec 校验（`spec_invalid`）；
- `plugin/scripts/routing-profile.mjs` 的 `validateRoute`；
- `plugin/hooks/receipt-gate.py`。

每条规则返回四项：
1. 规则原文的 `file:line` 与原句；
2. 守它的检查的 `file:line`；
3. 拒绝信息原文；
4. 拒绝信息是否写明了怎么改。

主代理核对后，把清单写进下方「删减清单」。

## 契约（同模派发）

**Objective**：按清单删减。验收标准：

1. 拒绝信息写明了怎么改的规则，删除文字。
2. 只部分守住的规则，只留一句，并写明由哪个检查守着。
3. 没有拒绝信息，或拒绝信息不说明怎么改的规则，原样保留。
4. 每处删改都对应清单里的一行；清单以外的文字不动（第 6 条新增的用法除外）。
5. `docs/zh/` 孪生同步。
6. `runners.md` 新增批次调度器用法：何时用（同一批有两份以上 runner 契约）、后台 Bash 调用、读批次回执、隔离契约的工作树由主代理合并、每份契约的验收仍归主代理。用法按工单 05 验收后的实际接口写。

**Files**：清单涉及的 `plugin/skills/orchestration/*.md`（`routing-profile.md` 只删散文，不动表格与映射）、`plugin/skills/orchestration/runners.md`（第 6 条），及其孪生。

**Interfaces**：钩子与 runner 的代码不改。

**Constraints**：不改判断卡；不改工单 02 新写的规则。

**Verification**：`python3 tests/test_zh_mirror.py`；`python3 tests/test_shipped_wording.py`；`python3 tests/test_route_gate.py`；`python3 tests/test_routing_profile_parity.py`。

## 删减清单

（待填）

## Comments
