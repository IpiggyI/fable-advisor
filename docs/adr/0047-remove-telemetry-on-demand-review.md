# 0047 — 删除自动台账：遥测、打点与复盘脚本退役，复盘改为需要时当场挖掘；回执保留 30 天

- **Status**: accepted（2026-12-12 椰椰在 `gemini-advisor` 仓库的讨论中定下方向，同日在本仓库会话中批准工单 07 与分工表，并选定回执保留 30 天；2026-12-12 随 7.2.0 发布；决策 4 的「不新增提示词模板」已于 2026-12-12 发布后修订：复盘提示词放在仓内维护文档 [`docs/agents/periodic-review.md`](../agents/periodic-review.md)，见「2026-12-12 追记」）
- **Date**: 2026-12-12
- **影响范围**:
  - 删除：`plugin/hooks/telemetry.py`、`plugin/scripts/telemetry.mjs`、`plugin/scripts/flag.py`、`scripts/audit-telemetry.py`、`tests/test_telemetry.py`、`tests/test_flag.py`、`tests/test_audit_telemetry.py`、`tests/fixtures/telemetry/`。
  - 写入方：`plugin/hooks/session-start.py`、`route-gate.py`、`receipt-gate.py`、`edit-gate.py`；`plugin/scripts/runner-common.mjs`、`run-agy.mjs`、`run-batch.mjs`；`plugin/hooks/hooks.json` 的 `description`。
  - 保留期：`session-start.py` 的 `RETENTION_SECONDS` 由 7 天改为 30 天；`tests/test_session_start.py` 随之调整。
  - 测试：`tests/test_edit_gate.py`、`test_agy_runner.py`、`test_batch_scheduler.py`、`test_dispatch.py` 中的台账断言与 `telemetry.mjs` 复制。
  - 说明：`README.md`、`plugin/skills/orchestration/runners.md` 及孪生；协调件 `AGENTS.md`、`CONTEXT.md`。
- **关联**: 取代 [ADR 0041](./0041-telemetry-and-audit.md)；删去 [ADR 0045](./0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 6、9 中的台账部分；修订 [ADR 0042](./0042-drop-grok-cursor-prune-codex-window.md) 决策 5 的保留期。[ADR 0038](./0038-per-unit-delegation-judgment.md) 复盘条件 1–8、[ADR 0039](./0039-review-severity-and-mechanical-checks.md) 复盘条件 1–4 与 ADR 0045 复盘条件 8 改为当场复盘时从原始数据判断（决策 4）。任务件：[工单 07](../../.scratch/refactor/261212-simplify-for-7-2-0/issues/07-remove-telemetry.md)。

## 背景

- ADR 0041 为 ADR 0038、0039 的 12 条复盘条件建了家目录台账、命令行打点和入库的复盘脚本。到 2026-12-12，两侧台账共 237 条（WSL 131 条，Windows 106 条）；两侧都没有 `flags.jsonl`，打点从未用过；读台账的只有复盘脚本。
- 椰椰计划每 1 至 2 周复盘一次插件的使用情况。问题往往要出现多次，才看得出是插件问题而不是巧合，例如子代理的同模派发。察觉时要查的是此前所有相关会话，事先写下的台账事件不一定对应这个问题。
- 原始数据本来就在：Claude Code 会话记录保留 1800 天（ADR 0041 决策 4，2026-12-06 核对六个配置目录）；codex 会话记录 `$CODEX_HOME/sessions/` 不自动清理（2026-12-12 本机最早一批在 2026-01）。回执只保留 7 天（ADR 0042 决策 5），业务仓库结案时也会删掉 `.fable-advisor/`。

椰椰的原话（2026-12-12）：

> 还有一项在隔壁仓库发现的改动：我计划1-2周左右回顾一遍插件的使用情况，对其进行评估，以找出一些存在的问题，因此需要形成一套有效的反馈机制。在该仓库下的讨论结果是去掉插件自带的自动记账逻辑，改成需要时使用提示词来触发，届时让agent直接挖掘真实会话与回执，不依赖手工标记或新增字段；因为很多时候问题都是积累起来才发现的，比如子代理的同模派发问题，需要看到好几次这种情况后我才会察觉是插件问题而不是巧合，那么这个时候还会翻出之前出现过的会话来记账吗？不如直接在需要时当场查，避免又回到为了边界情况增加逻辑的弯路上去

## 决策

1. **删除台账。** 钩子、runner 与批次调度器不再写 `~/.fable-advisor/telemetry.jsonl`。两个写入模块删除；只为台账存在的代码一并删除：`runner-common.mjs` 的 `recordReceipt` 与发现计数解析，`edit-gate.py` 的拒后放行记录与误拒判定。门禁的判定、输出、退出码与回执不变。

2. **删除打点。** 删除 `plugin/scripts/flag.py`；插件不再写 `~/.fable-advisor/flags.jsonl`。

3. **删除复盘脚本。** 删除 `scripts/audit-telemetry.py` 及其测试与样例数据。

4. **复盘改为当场挖掘。** 椰椰需要复盘时用提示词触发，主代理当场读三类原始数据：两侧各配置目录下的 Claude Code 会话记录，codex 会话记录，目标仓库 `.fable-advisor/receipts/` 下的回执。不新增钩子、脚本或字段；提示词模板见「2026-12-12 追记」。ADR 0041「会话记录的读法」继续说明会话记录的格式，「复盘口径表」可作清单；其中依赖台账的数据（`session_start.config_dir`、`runner_receipt` 与 `batch_receipt` 的摘要、打点）不再存在。ADR 0045 复盘条件 8 的误拒改从会话记录判断：被拒调用所在的那条助手消息里已有判断行。

5. **回执保留 30 天。** SessionStart 钩子删除 `.fable-advisor/` 下超过 30 天的回执、日志、批次文件与标记；仍在 pending 的 spec 的回执与核验日志照旧保留。30 天覆盖每 1 至 2 周一次的复盘，并留有余量。业务仓库结案时删掉的回执不再找回；它们的要点通常已在主代理读回执时进入会话记录。

6. **隐私。** 会话记录、codex 会话记录与回执含客户项目路径与代码，原地不动。写进本仓库的复盘结果把客户路径换成别名，不引客户代码，提交前通读一遍。

7. **已有台账文件不由插件删除。** 两侧家目录里的 `telemetry.jsonl` 由椰椰手动删除，README 的升级说明写明。

## 核心理由

1. 台账记的是事先选定的事件，问题却在事后、在多次积累中才显形。到那时总要回到原始会话，台账省不下这一步。
2. 打点依赖人在当场察觉，而这类问题恰恰要积累多次才看得出；零条使用记录与此一致。
3. 台账的每个字段都要格式规则、截断、独立的异常处理与测试（ADR 0041 决策 2 与「事件格式」），这正是为边界情况增加的逻辑。删掉后，门禁与 runner 各少一条失败路径。

## 未采纳

- **保留台账，只删打点**：台账独有的价值主要是让回执摘要挺过清理。回执保留期延长到 30 天后，1 至 2 周的复盘可以直接读回执。
- **保留复盘脚本，改为只读会话记录**：脚本要跟着会话记录的格式变化维护（ADR 0041 复盘条件 5），口径也要事先定死；当场复盘由主代理按当时的问题取数。
- **回执保留期维持 7 天**：1 至 2 周的复盘时，大部分回执已被删除。椰椰选定 30 天。

## 复盘条件

1. 当场复盘时，同一类问题因为回执已被删除而无法定性，累计两次 → 重新评估回执保留期，或补回最小的回执摘要。
2. 任一配置目录的 `cleanupPeriodDays` 短于复盘窗口，或 codex 开始自动清理会话记录 → 当场复盘的前提不成立，重新评估。

## 决策门核对

- 本 ADR 推翻 ADR 0041，属于决策类型门「推翻既定方案」。2026-12-12 本会话调用了宿主自带的 `advisor`；按 ADR 0045 决策 13，它的意见只作参考。意见已并入：回执 7 天保留期与复盘周期的冲突交椰椰选定（决策 5）；`lane-preamble-report.md` 的 `rare` 标签与标题规则不在本次范围，是否简化另作行为规则决定；工单 06 第 4 项的回执部分保留。
- 方案与分工表由椰椰批准，记录在工单 07 的 `## Comments`。

## 2026-12-12 追记：复盘提示词模板

椰椰的原话（2026-12-12，7.2.0 发布后）：

> 需要有一份提示词模板，我在gemini-advisor仓库里放了

修订决策 4：复盘用固定的提示词模板，放在仓内维护文档 [`docs/agents/periodic-review.md`](../agents/periodic-review.md)，不随插件打包。模板只是提示词，不新增钩子、脚本或字段；决策 4 其余部分不变。

模板改编自 `gemini-advisor` 仓库的同名文件，保留它的 7 个排查方向、四栏输出与判定纪律，并做了这些改动：
- 数据来源补上 codex 会话记录（`$CODEX_HOME/sessions/`）。
- 加入 ADR 0038、0039、0045、0047 复盘条件的逐条核对，因为决策 4 把这些条件交给当场复盘。
- 第 3、5、6、7 个方向换成本仓库的车道、钩子、工作树槽位与回执错误类别。
- 不用 `/schedule` 提醒：它启动云端代理，云端代理读不到本机两侧的会话记录。

两个仓库各有一份模板，改动一份时对照另一份。这次修订推翻了决策 4 的一句，属于决策类型门「推翻既定方案」；决定由椰椰做出。本会话调用了宿主自带的 `advisor`，按 ADR 0045 决策 13，它的意见只作参考；数据来源与复盘条件两项改动采纳了它的意见。
