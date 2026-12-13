# 07 — 删除自动台账：遥测、打点与复盘脚本；复盘改为需要时用提示词当场挖掘会话记录与回执

Status: resolved

依据：椰椰 2026-12-12 的原话：

> 还有一项在隔壁仓库发现的改动：我计划1-2周左右回顾一遍插件的使用情况，对其进行评估，以找出一些存在的问题，因此需要形成一套有效的反馈机制。在该仓库下的讨论结果是去掉插件自带的自动记账逻辑，改成需要时使用提示词来触发，届时让agent直接挖掘真实会话与回执，不依赖手工标记或新增字段；因为很多时候问题都是积累起来才发现的，比如子代理的同模派发问题，需要看到好几次这种情况后我才会察觉是插件问题而不是巧合，那么这个时候还会翻出之前出现过的会话来记账吗？不如直接在需要时当场查，避免又回到为了边界情况增加逻辑的弯路上去

本工单推翻 [ADR 0041](../../../../docs/adr/0041-telemetry-and-audit.md)，属于决策类型门「推翻既定方案」；2026-12-12 已咨询会话内顾问。新决定记入 ADR 0047（07c 新建）。`../gemini-advisor` 仓库里没有这次讨论的书面记录，椰椰的原话是唯一来源。

前置依赖：工单 06 的改动已提交，因为 07a 要改的 `tests/test_dispatch.py` 带有工单 06 尚未提交的改动（`runners.md` 第 1 节：契约的 Files 有未提交改动时，先提交或用槽位）。

## 现状（2026-12-12 主代理核实）

- 台账只写不读。写入方：`plugin/hooks/session-start.py:118-136`、`route-gate.py:892-912`、`receipt-gate.py:120-136`、`edit-gate.py:226-244`（`ledger()` 与 `allow_after_deny`）、`plugin/scripts/runner-common.mjs:343` 与 `:387-409`（`recordReceipt`）、`run-batch.mjs:503-515`。每处都包在独立的异常处理里，不影响判定。唯一的读取方是 `scripts/audit-telemetry.py`。
- 发现计数解析 `runner-common.mjs:347-385`（`findingLabel`、`findingCounts`）只供 `recordReceipt` 使用。
- `edit-gate.py:238-244` 的 `allow_after_deny` 只写台账；它创建的 `.seen` 标记也只为它服务。每条用户消息只拒一次，靠的是 `:263-264` 的 `create_once(marker, …)`，与它无关。
- 两侧台账：WSL 131 条，Windows 106 条。两侧都没有 `flags.jsonl`，`flag.py` 从未用过。
- 数据保留：Claude Code 会话记录的 `cleanupPeriodDays` 是 1800（ADR 0041 决策 4，2026-12-06 核对六个配置目录）；codex 会话记录 `~/.codex/sessions/` 从 2026-01 起都在；回执由 `session-start.py:14` 保留 7 天，业务仓库结案时也会删掉 `.fable-advisor/`。回执内容只有在主代理读过时才进入会话记录：前台运行的 stdout，或主代理读取后台输出文件。

## Objective

- 插件不再写 `~/.fable-advisor/telemetry.jsonl` 与 `~/.fable-advisor/flags.jsonl`。钩子、runner 与批次调度器的判定、输出、退出码和回执都不变。
- 仓库里没有遥测代码：`flag.py`、`scripts/audit-telemetry.py`、两个写入模块和三份测试都删除。
- 复盘改为需要时由椰椰用提示词触发，主代理当场读会话记录、codex 会话记录与回执。数据来源写进 ADR 0047；`AGENTS.md`「Telemetry audit」一节改写为指向它。
- `.fable-advisor/` 下的回执、日志、批次文件与标记保留 30 天（原为 7 天），覆盖每 1 至 2 周一次的复盘；仍在 pending 的 spec 的回执与核验日志照旧保留。

## 分工表（椰椰 2026-12-12 拍板）

按 `AGENTS.md`「Delegation boundary by artifact class」与判断卡的默认规则拟定。执行者开工时仍写自己的判断行；与本表不同时说明理由，改变分工的要重新拍板。

```
Unit: 07a 删除台账代码与测试、hooks.json 描述 who=worker basis=默认 1：后端，接口固定（判定、输出、退出码与回执不变），以删除为主，验证明确 dial=gpt-6.3-astra[medium]
Unit: 07b README、runners.md 与孪生里的台账文字 who=self basis=删几句文字，默认 1 的自做出口
Unit: 07c ADR 0047，ADR 0041、0038、0039 状态行，CONTEXT.md，AGENTS.md，工单 05 清单 who=self basis=协调件
```

验收：07a 由主代理读路径范围的 diff 与回执（GPT 写，Claude 读，已跨厂商）。07b 只删文字，不派第 3 层；工单 05 的说明书事实核查会读 README 这一段。

## Files

07a（worker）：

- 删除：`plugin/hooks/telemetry.py`、`plugin/scripts/telemetry.mjs`、`plugin/scripts/flag.py`、`scripts/audit-telemetry.py`、`tests/test_telemetry.py`、`tests/test_flag.py`、`tests/test_audit_telemetry.py`、`tests/fixtures/telemetry/`。
- 改：上面「现状」列出的六个写入方；`runner-common.mjs` 的 `findingLabel` 与 `findingCounts`；`run-agy.mjs:34` 的 `includeProducer`（只供台账时一并删）；`plugin/hooks/hooks.json` 的 `description` 中关于台账的两句。
- 测试引用：`tests/test_edit_gate.py:111` 与 `:333-338`；`tests/test_agy_runner.py:282-299`；`tests/test_batch_scheduler.py:401`；`tests/test_dispatch.py:406`。
- 回执保留期改为 30 天：`session-start.py:14`、`hooks.json` 描述中的「7 days」，以及 `tests/test_session_start.py` 里依赖这个值的用例。

07b（主代理）：

- `README.md`：「Telemetry and flags」整节删除；v7.2.0 升级说明加一句：插件不再写台账，`scripts/flag.py` 已删除，两侧家目录里已有的 `telemetry.jsonl` 可手动删除；`.fable-advisor/` 下的文件保留 30 天。
- `plugin/skills/orchestration/runners.md`：「Report mode」的台账计数一段；「The agy runner」一段的「and the ledger code」；第 4 节的「older than 7 days」改为 30 天。中文孪生同步。

07c（主代理）：

- 新建 `docs/adr/0047-…md`：记录本决定、椰椰原话、复盘的数据来源（会话记录、codex 会话记录、回执），并说明 ADR 0041「会话记录的读法」与「复盘口径表」作为当场复盘的读法与清单继续有效。
- ADR 0041 状态行改为被 0047 取代；ADR 0038、0039 状态行中「复盘条件的数据来源与判定规则见 ADR 0041」补「台账已由 ADR 0047 删除，改为当场复盘」。
- `CONTEXT.md`：「台账」「打点」两条移入 `_Avoid_`。
- `AGENTS.md`：「Telemetry audit」一节改写。
- 工单 05「必须写到的内容」：删去「账本不计 `rare`」与已知缺口「账本解析的未查明缺陷」，加上本工单的变更。

## 不做

- 不删两侧家目录里已有的 `telemetry.jsonl`：由椰椰手动删，README 升级说明写明。
- `lane-preamble-report.md` 的 `rare` 标签与标题规则不改。它们仍帮主代理定级；是否简化是另一项行为规则决定。
- 已发布的说明书（`docs/manuals/7.0.0.html` 等）不改。
- 不新增复盘脚本、钩子、字段或提示词模板文件。
- 测试子进程使用临时家目录的设置保留，只删对台账文件的断言。
- 工单 06 第 4 项（回执的 `mode`）保留：回执仍是当场复盘的数据来源。

## Verification

1. `grep -rnE "telemetry|flags\.jsonl|appendEvent|append_event|recordReceipt|findingCounts|false_positive" plugin/ scripts/ tests/` 无输出。
2. 07a 涉及的测试全部通过：`test_session_start.py`、`test_route_gate.py`、`test_receipt_gate.py`、`test_edit_gate.py`、`test_runner_contract.py`、`test_runner_lifecycle.py`、`test_agy_runner.py`、`test_batch_scheduler.py`、`test_dispatch.py`。拒绝、放行与回执相关的现有断言不减少（只删台账断言）。
3. `python3 -c "import json; json.load(open('plugin/hooks/hooks.json'))"` 通过。
4. 07b：`test_zh_mirror.py`、`test_shipped_wording.py`、`test_context_budget.py` 通过；`grep -n "flag.py\|telemetry" README.md` 只剩 v7.0.0 与 v7.2.0 两段升级说明里的历史与删除说明。

## Comments

- 2026-12-12 椰椰的回答（结构化提问）：
  - 方案与分工表：「批准，并入 7.2.0」。
  - 回执保留期：「改为 30 天」。理由：复盘每 1 至 2 周一次，7 天的保留期会让大部分回执在复盘前被删掉。
  - 开工前：「先本地提交，不推送」。提交工单 06 的改动与本批协调件后，07a 在主目录里做。
- 2026-12-12 07b 与 07c 由主代理完成：
  - 07b：README 删去「Telemetry and flags」整节，v7.0.0 升级说明去掉指向它的「(see "Telemetry and flags")」，v7.2.0 升级说明加台账删除与 30 天保留期一句；`runners.md` 删去台账计数一段与「and the ledger code」，第 4 节改为 30 天，孪生同步。检查：`test_zh_mirror` 28/28、`test_shipped_wording` 78/78、`test_context_budget` 7/7；`runners.md` 12,178 / 15,000 字符。
  - 07c：新建 ADR 0047；状态行除 0041、0038、0039 外，另改了 0042（决策 5 的 7 天保留期）与 0045（决策 6、9 的台账部分），因为这两份 ADR 定过被本次改动的内容；`CONTEXT.md`「追溯」的「台账」「打点」合并为新条目「当场复盘」，旧名进 `_Avoid_`；`AGENTS.md`「Telemetry audit」改为「Usage review」；工单 05 的清单已更新。
- 2026-12-12 07a 由 codex 车道 `worker` 完成，主代理验收通过：
  - 路由 `Route: role=worker tier=mainstay dial=gpt-6.3-astra[medium]`；回执 `29838f1d…`，`error_class: complete`，会话 `01a26bca-b111-7551-84c0-331d42527ae1`。契约的 11 条验证命令全部退出码 0：grep 无命中（派发前为 96 行），`hooks.json` 可解析，`test_session_start` 11/11，`test_route_gate` 53/53，`test_receipt_gate` 17/17，`test_runner_contract` 28/28，`test_edit_gate`、`test_agy_runner`、`test_dispatch` OK，`test_runner_lifecycle` 与 `test_batch_scheduler` 通过。
  - 第 1 层（主代理读路径范围 diff）：改动都在 07a 的 Files 内；删掉的只有台账写入与只供台账的代码（`route-gate.py` 的 `target` 收集、`edit-gate.py` 的 `writes`/`coding_messages`/`false_positive`/`allow_after_deny`、`runner-common.mjs` 的 `recordReceipt` 与计数解析、`emitReceipt` 的 `laneSessionId` 参数、`run-agy.mjs` 的 `includeProducer`）；判定、输出与回执的代码路径没有变。测试只删了台账断言，判定与回执断言都在；`test_session_start` 的边界用例改为 30 天加减 60 秒，保留期不是 30 天时会失败。
  - 补充检查：`emitReceipt`/`emitReceiptWithStatus` 的调用方都已不传第三个参数；钩子 `py_compile` 与脚本 `node --check` 通过，没有多余的 import；其余测试 `test_context_budget` 7/7、`test_zh_mirror` 28/28、`test_shipped_wording` 75/75（被检查的随包文件少了三个）、`test_gate_list_parity` 10/10、`test_plan_gate` OK、`test_routing_profile_parity` 17/17、`test_subagent_start` 4/4。
  - `edit-gate.py` 的 `expire_markers` 仍清理 `.seen` 后缀：升级前留下的 `.seen` 标记照样过期删除，保留。删除样例后留下的空目录 `tests/fixtures/` 已移除。
  - 没有派第 3 层：07a 是车道交回的 diff，已由主代理（另一厂商）逐行读过；07b 只删文字。
- 2026-12-12 7.2.0 发布后，椰椰：「需要有一份提示词模板，我在gemini-advisor仓库里放了」。上文「不新增……提示词模板文件」一条由此取消：模板放在 `docs/agents/periodic-review.md`，改编自 `gemini-advisor` 仓库的同名文件；ADR 0047 决策 4 已修订，见它的「2026-12-12 追记」。
