# 7.2.0 档位简化、路由档案瘦身、三档审查复判与工作树纪律 — Gemini 独立方案

Status: resolved

日期：`2026-12-12`。提出方：Gemini（7.1.0 盲双轨规则下的 Gemini 独立方案）。目标版本：`7.2.0`（归入 7.x 迭代，不升 `8.0.0`，待 7.1.0 发布落地后在其基线上实施）。

> **盲双轨隔离提示**：按 7.1.0 `plan-gate.md` 的盲双轨流程，Claude 在基于用户原话与仓库源码独立完成自己的方案初稿之前，请勿先阅读本文件；初稿完成后再读取本文件，逐条核验标有 `[inferred]` 的条目，并按 `## 一致`、`## 采纳`、`## 排除`、`## 分歧` 四栏合并交用户拍板。

关联基线与来源：
- 当前工作区 7.1.0 基线：`plugin/skills/orchestration/{SKILL.md,delegation-card.md,routing-profile.md,runners.md,lanes-claude-code.md,lanes-other-hosts.md,plan-gate.md,agy-lane.md,lane-preamble-report.md,batch-scheduler.md}`、`plugin/skills/orchestration/scenes/review.md`、`plugin/hooks/route-gate.py`、`plugin/scripts/{routing-profile.mjs,run-codex.mjs,run-agy.mjs,runner-common.mjs,dispatch.mjs,run-batch.mjs}`、`scripts/audit-telemetry.py`、`tests/test_context_budget.py`。
- 历史决策：[ADR 0021](../../../docs/adr/0021-tiers-mainstay-crux-rescue.md)、[ADR 0039](../../../docs/adr/0039-review-severity-and-mechanical-checks.md)、[ADR 0044](../../../docs/adr/0044-code-over-prose-round-two.md)、[ADR 0045](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md)。
- 现状调查：[工作树过度创建现状调查与改动清单](../../fix/261212-limit-worktree-creation/problem-report.md)。
- 外部参考：`https://github.com/phuryn/product-engineering`（`ai-shipping/skills/independent-review/SKILL.md` 及 `references/triage-cases.md`、`code-review`、`release-gate`、`static-audit`、`agent-teams/skills/delegation`）。

## 已确认的需求与硬约束（2026-12-12 椰椰定案）

1. **前提背景（7.1.0 已在推进）**：因 OpenAI 将 `gpt-6.3-astra` 的订阅额度提升为上一代的 3 倍，在 6.3 系列其他模型推出前，GPT 车道统一改用 `gpt-6.3-astra`。
2. **档位简化（路径 A）**：取消 `rescue` 档，合并为 `mainstay`（主力）与 `crux`（攻坚）两档；取消 `crux` 失败升 `rescue` 的第三阶升级梯、R3 单型号升档计数与四段位定位下限；将 `xhigh` 并入 `crux` 作为非默认可选强度（默认仍为 `*` 强度，`xhigh` 仅用于失败接管或用户声明）。
3. **路由档案瘦身**：删除 `routing-profile.md` 中的价格排序（`Price:`）、速度声明、`Declared assumptions` 节，以及「价格低也算擅长点」的相关措辞（换代维护提醒迁入 ADR 或 `CONTEXT.md`，不再进入运行时档案）。
4. **GPT 审查收敛（三档优先级复判）**：针对 GPT 审查过于保守、易在极端边界卡审核的问题，落地四条规则，并采用三档优先级（高、中、低）：
   - 结论划分三档优先级，最高优先级默认处理；
   - 修复任何问题前，先用一句话说明真实用户会遇到什么问题以及发生频率；需要罕见配置或罕见前提才能复现的问题定为低优先级，列出来，不修（越过严重后果硬红线者除外）；
   - 当没有新增问题高于低优先级时立刻停止审查与返工，审查者的严重度标签不算数；
   - 同一处代码或机制连续两轮被标出问题时停止打补丁，改为三选一：删除回退、一次性简化（须减少复杂度），或询问负责人。
5. **工作树隔离纪律**：落实 `worktree-isolation-discipline/problem-report.md` 的 P0-1（补齐禁止建树反向边界，并修正脏树单写逃逸口）与 P0-2（固定槽位命名与复用前清场）；P1-3 采纳选项 A（暂不改 `run-batch.mjs`）；P2-4 延后观察。
6. **版本与仓库约束**：
   - 打包纳入 `7.2.0`（不升 `8.0.0`，视作针对 6.x 体系的 7.x 阶段性收敛改动）。
   - 严守 `tests/test_context_budget.py` 与 `tests/test_session_start.py` 既定字符上限，不得抬高上限。
   - 修改任何 `plugin/**/*.md` 须在同一提交同步更新 `docs/zh/**` 中文孪生，交付文案只写定案规则与生效理由，型号与拨盘使用规范记法。

## 实证基线（2026-12-12 本机只读核查）

- **当前字符预算（`tests/test_context_budget.py` 实测）**：`SKILL.md` 为 `25,997 / 26,000`（余 `3` 字符），`delegation-card.md` 为 `2,989 / 3,000`（余 `11` 字符），`batch-scheduler.md` 为 `5,188 / 5,200`（余 `12` 字符），`runners.md` 为 `11,923 / 15,000`（余 `3,077` 字符），`lanes-claude-code.md` 为 `3,437 / 4,000`（余 `563` 字符），`routing-profile.md` 为 `4,961 / 5,200`（余 `239` 字符）。
- **历史档位实测分布**：WSL `~/.claude/projects/` 主会话实际派发中，`claude` 车道 `Agent` 共 `262` 次（`mainstay` `177`、`crux` `67`、`same-model` `17`、`rescue` `1`），runner 待处理契约 `29` 次（`mainstay` `22`、`crux` `5`、`rescue` `2`）；双侧 `2026-12-07` 至 `2026-12-12` `telemetry.jsonl` 共 `59` 次 runner 回执（`mainstay` `45`、`crux` `14`、`rescue` `0`）。全部 `350` 次记录中，`basis=failure` 升档为 `0` 次，`rescue` 的 `3` 次均来自 `user-declaration`。
- **历史价格与速度引用实测**：扫描 WSL 侧 `66` 个非本仓会话中 `967` 次派发前的 `233` 段非空助手正文与思考块（`138` 段 `thinking`、`95` 段 `text`），引用路由档案价格排序或速度声明参与选型的次数为 `0`（统计边界：未扫描 Windows 侧，且部分旧日志的 `thinking` 块为空）。
- **近期 Codex 审查结果分布**：双侧 `2026-12-09` 至 `2026-12-12` `telemetry.jsonl` 中，`codex` `advisor` 共 `23` 次，直接 `ACCEPT` 仅 `2` 次；`23` 次中有 `21` 次 `suggestion_count` 为 `0`，大量边界发现均被 GPT 标成 `blocking`（`tests/test_telemetry.py:80-102` 亦保留了并发旧锁竞争、非 UTF-8 编码、混合斜杠 UNC 路径等真实 GPT 过度阻断样本）。

---

## 1. 结论（Conclusion）

建议在 7.1.0 稳定发布后，将「两档路由简化 + 路由档案瘦身」「三档优先级审查复判」「工作树隔离纪律 P0-1/P0-2」四项合批作为 `7.2.0` 落地。实施顺序应**先做减法、再做加法**：第一步将三档收口为 `mainstay` 与 `crux` 并清理路由档案的冗余声明，直接从仅余 `3` 字符的 `SKILL.md` 释放出可观预算；第二步用释放出的空间写入三档优先级审查复判四原则，并同步更新顾问提示词与台账计数解析；第三步在 `SKILL.md`、`runners.md` 与 `lanes-claude-code.md` 补齐工作树禁止建树反向边界（含脏树单写不建树）与固定槽位复用清场纪律；最后统一同步中文孪生、词表、ADR 与 `7.2.0.html` 版本说明书。

---

## 2. 建议清单（Recommendations）

### 模块 A：两档路由体系与路由档案瘦身

1. **`[checked]` 重写路由档案为两列候选表并移除冗余声明**（`plugin/skills/orchestration/routing-profile.md:7-60`）。
   - 将 `## Claude Code candidates` 表头改为 `| Role | \`mainstay\` | \`crux\` |`（第 55 行），建议表项：
     - `explorer`：`haiku-5-5[medium*, high]` | `sonnet-5-5[medium*, high] › opus-5-5[high*, xhigh]`（保留 `opus-5-5` 作次选，确保用户点名用 `opus` 探查时仍能过路由门）。
     - `worker`：`sonnet-5-5[high*, xhigh] › gpt-6.3-astra[medium]` | `opus-5-5[medium*, high, xhigh] › gpt-6.3-astra[high*, xhigh]`（未来接入 `gpt-6.3-sol` 时，`mainstay` GPT 候选替换为 `gpt-6.3-sol[medium*, high]`，无需再改档位结构）。
     - `advisor`：`gpt-6.3-astra[medium] › opus-5-5[medium*, high] › fable-5-2[low*, medium] › gemini-4-neon[high]` | `gpt-6.3-astra[high*, xhigh] › opus-5-5[xhigh] › fable-5-2[high*, xhigh] › gemini-4-neon[xhigh]`。
   - 删除第 24 行 `Price:`、第 25 行速度声明、第 10 行中的 `a lower price`、第 27–32 行 `## Declared assumptions`（迁入新 ADR 与 `CONTEXT.md`）以及第 41 行 `rescue` 条目。
   - 将第 14–23 行 `## Model ranking` 四段位定位表（`starter`、`midrange`、`premium`、`flagship`）简化为按家族列明专长的表格（例如 `| Family | Specialty |`，不再维护段位列）。
   - 同步更新 `tests/test_shipped_wording.py:124-142`：该测试当前通过表头 `Family` / `家族` 识别段位表并校验中间列模型锚点；表头或列结构变化后须保持锚点校验逻辑一致，防止假通过或误报。

2. **`[checked]` 同步缩减两处路由解析与门禁代码至两档**（`plugin/hooks/route-gate.py:21-38,551`、`plugin/scripts/routing-profile.mjs:8-9,31,38,93-97`、`plugin/scripts/run-codex.mjs:149-150`）。
   - `route-gate.py`：`HEADER` 改为 `["Role", "\`mainstay\`", "\`crux\`"]`，`TIERS` 改为 `("mainstay", "crux")`，从 `BASIS` 字典删除 3 条 `rescue` 键，更新第 551 行拒绝提示文案（注：`route-gate.py:633` 的 `safe_segment` 是路径段校验函数，与模型定位无关，保持不动）。
   - `routing-profile.mjs`：`TIERS` 改为 `["mainstay", "crux"]`，`HEADER` 改为两档表头，第 31 行分隔线正则改为 3 列，第 38 行 `cells.length !== 3`，第 93–97 行 `allowed` 依据分派删除 `rescue` 分支。
   - `run-codex.mjs:149-150`：将 `tier` 白名单改为 `["mainstay", "crux"]` 并更新报错提示。`run-agy.mjs:90-101` 与 `dispatch.mjs:109-111` 复用 `routing-profile.mjs`，随其自动收敛。

3. **`[checked]` 精简运行时散文中的三档与升级梯规则**（`plugin/skills/orchestration/SKILL.md:40-50,75-104`、`plugin/skills/orchestration/delegation-card.md:31`、`plugin/skills/orchestration/lanes-other-hosts.md:15-18`）。
   - `delegation-card.md:31`：`At crux or rescue, load the skill.` 改为 `At crux, load the skill.`（同步释放 10 字符）。
   - `SKILL.md`：
     - 删去 `rescue` 档、三档依据表中的 `rescue` 列、R3（单型号按完整标识计次只升一次）以及 R2 中的「段位下限」条款，删除第 99 行 `(price counts)`。
     - 升级梯收敛为三条：R1 同拨盘返工票（窗内续用、超窗或两次返工后新开会话）；R2 返工仍因能力失败则 `mainstay` 升 `crux`（换新会话带接管契约），已在 `crux` 失败则直接交用户；R3（原 R4）重大执行故障可跳过返工票直接记一次能力失败。
     - 明确 `crux` 内默认选 `*` 强度，`xhigh` 仅用于能力失败接管或用户声明。
   - `lanes-other-hosts.md:15-18`：改为两档强度映射（`mainstay` 用入口默认强度，`crux` 用高一档或最高强度），删去 `rescue` 与 R3 拨盘计次。

4. **`[inferred]` 字符预算净释放估算**：完成建议 1–3 后，预计可从 `SKILL.md` 释放约 `1,500` 至 `2,500` 字符，从 `routing-profile.md` 释放约 `900` 至 `1,200` 字符，足以覆盖模块 B 与模块 C 的全部新增条款而不触及 `26,000` 上限（具体字符数须在 7.1.0 最终提交后实测核对）。

### 模块 B：三档优先级审查复判与台账兼容

5. **`[checked]` 在验收规则与顾问提示词中建立「三档优先级 + 主代理独立复判」双端机制**（`plugin/skills/orchestration/SKILL.md:163-174`、`plugin/skills/orchestration/scenes/review.md:10,15-19`、`plugin/skills/orchestration/lane-preamble-report.md:5`、`plugin/agents/advisor-{l,md,h,xh}.md:28`）。
   - **顾问输出端（源头降噪）**：在 `scenes/review.md`、`lane-preamble-report.md` 与四份 `advisor-*.md` 中，将 `blocking` / `suggestion` 标签替换为 `high` / `medium` / `low`（中文兼容 `高` / `中` / `低`），并要求每条发现必须包含三要素：`file:line` 证据、具体触发步骤与前提是否常见、对真实用户的具体后果。保留 `ACCEPT` / `ACCEPT-WITH-REWORK` / `REJECT` 裁决首行（仅 `low` 时返回 `ACCEPT` 并附列表），延续 7.1.0 的 `=== Round 2 ===` 防发散条款。
   - **主代理复判端（终端裁决，写入 `SKILL.md`「Verification」）**：
     1. **审查者标签不算数**：顾问的严重度标签与裁决只是主张，主代理必须按以下三档独立重判每条发现。
     2. **修前一句话核验**：修复任何发现之前，先用一句话写明「真实用户会遇到什么问题，以及发生频率」。需要罕见配置、极端并发撞车、中途破坏环境或不支持的平台才能复现的，定为 `low`，只列给用户，不修。
     3. **硬红线例外（防止错放严重缺陷）**：触及以下后果的问题，无论触发前提多罕见都维持 `high`：违反契约验收标准或保留约束、契约要求的验证缺失、越权或认证绕过、跨用户数据或凭据泄漏、不可恢复的数据丢失或损坏、未经批准的不可逆外部写入、计费错误、主流程崩溃或发布失败。
     4. **三档处理与停止条件**：`high` 默认处理；`medium`（未越红线但常见操作下真实影响用户的缺陷）按修复代价决定修或向用户说明；`low` 只列出不修。当复判后没有新增高于 `low` 的问题时，立刻停止审查与返工并验收通过。
     5. **同处两轮停打补丁**：同一处代码或同一机制在连续两轮审查中被标出高于 `low` 的问题时，立刻停止打补丁，改为三选一并向用户写明：删掉或回退该改动、以减少复杂度为前提一次性简化重写（不得继续叠特判），或询问用户拍板。全局仍保留最多两轮第 3 层顾问验收上限。

6. **`[checked]` 扩展台账计数解析并保持历史日志兼容**（`plugin/scripts/runner-common.mjs:347-405`、`plugin/skills/orchestration/runners.md:93`、`scripts/audit-telemetry.py:812`）。
   - `runner-common.mjs`：`findingLabel` 与 `findingCounts` 新增对 `high` / `medium` / `low`（以及中文 `高` / `中` / `低`、`高优先级` / `中优先级` / `低优先级`）的识别，在 `runner_receipt` 事件写入 `high_count`、`medium_count`、`low_count`。
   - `audit-telemetry.py:812`：读取历史 `telemetry.jsonl` 时兼容旧版 `blocking_count` / `suggestion_count` 与新版 `high_count` / `medium_count` / `low_count`，避免旧记录失效或复盘条件统计中断。
   - `runners.md:93`：同步更新顾问报告台账字段与标签解析说明。

### 模块 C：工作树防过度创建纪律

7. **`[checked]` 补齐「何时禁止建树」的反向边界，并堵住脏树逃逸口**（`plugin/skills/orchestration/SKILL.md:145`、`plugin/skills/orchestration/runners.md:11,77,91`、`plugin/skills/orchestration/lanes-claude-code.md:11`、`plugin/scripts/run-codex.mjs:783-804`）。
   - 在 `SKILL.md:145` 写入简短总纲：单写入任务、只读报告与宽检查不建工作树；确需并发隔离时从固定槽位复用。
   - 在 `runners.md` 与 `lanes-claude-code.md` 写入四条可执行细则：
     1. **单写入不建树（修正脏树逃逸口）**：只要当前没有其他并发写入者，也没有在干净工作区运行的只读报告执行器，单一写入合同就直接在主工作区执行，不为未提交的 `.scratch/` 协调件、前序波次改动或「留着主仓做文档」而单建工作树。核实 `run-codex.mjs:788` 可知，`report` 模式在 `dirtyBaseline === true` 时已跳过 `unexpected_diff`；主工作区非干净时，验收按契约 `Files` 做路径范围 `git diff` 与 `git status --porcelain -- <Files>` 核对，确认目标路径确有变更（不依赖回执整目录 `changed_files`）。
     2. **只读任务与宽检查不建树**：`mode: "report"` 评审、只读探查与全量宽检查不得单建可写工作树；宽检查等覆盖合同合入后在主工作区跑一次，不为抢跑建临时树。
     3. **返工优先就地续跑**：原工作树未合入删除前就地返工；已合入删除且无其他并发写入时，短小修补直接在主工作区完成。
     4. **固定槽位命名与复用前清场（P0-2）**：因四条件不满足而确需并发隔离时，从固定槽位名（例如 `<wt-root>/wt-1`、`wt-2`、`wt-3`）取用，不再按工单号或日期每次生成一次性目录名；复用前必须确认上轮改动已合入且无未合入文件，先移除并重建同路径（或复位到最新 `HEAD` 并确认工作树干净）。
   - P1-3（`run-batch.mjs`）维持选项 A 暂不改动；P2-4（改造 `run-codex.mjs` 为路径范围基线差分）继续延后观察。

### 模块 D：文档同步、实施顺序与验证方案

8. **`[checked]` 同步协调件、中文孪生、测试与发版文档**（`CONTEXT.md:36-62,144-154`、`README.md:5,25,81-84`、`docs/zh/**`、`tests/`）。
   - 更新 `CONTEXT.md`：改写「档位」「升级梯」「填充表」，退役「定位（segment）」词条（入 `_Avoid_`），将「阻断项 / 建议项」更新为三档优先级口径，把原 `routing-profile.md` 的两条换代假设移入新 ADR（`docs/adr/0046-...md`）与 `CONTEXT.md`。
   - 同步更新所有受改动 `plugin/**/*.md` 在 `docs/zh/**` 下的中文孪生、`README.md` 与 `docs/manuals/7.2.0.html`，并按 `docs/agents/plugin-release.md` 升级版本号至 `7.2.0`。
   - 更新受影响测试套件：`tests/test_route_gate.py`、`tests/test_routing_profile_parity.py`、`tests/test_runner_contract.py`、`tests/test_telemetry.py`、`tests/test_audit_telemetry.py`、`tests/test_shipped_wording.py`、`tests/test_dispatch.py`、`tests/test_agy_runner.py`。

9. **`[inferred]` 建议工单切分与串并行顺序**：
   - 工单 01（先跑，释放预算）：两档路由与路由档案瘦身（`routing-profile.md`、`route-gate.py`、`routing-profile.mjs`、`run-codex.mjs`、`SKILL.md` 路由段、`delegation-card.md`、`lanes-other-hosts.md` 及对应测试）。
   - 工单 02（依赖 01 的字符余量）：三档优先级审查复判与台账解析（`SKILL.md` 验收段、`scenes/review.md`、`lane-preamble-report.md`、`advisor-*.md`、`runners.md`、`runner-common.mjs`、`audit-telemetry.py` 及测试）。
   - 工单 03（可与 02 协调共享 `SKILL.md` / `runners.md` 后合入）：工作树纪律 P0-1 与 P0-2（`SKILL.md` 并行段、`runners.md`、`lanes-claude-code.md`）。
   - 工单 04（收尾同步）：`docs/zh/**` 全量中文孪生、`CONTEXT.md`、`README.md`、ADR 0046、`docs/manuals/7.2.0.html` 与 `7.2.0` 发版。
   - **批次验证命令**：`python3 tests/test_context_budget.py`、`python3 tests/test_session_start.py`、`python3 tests/test_zh_mirror.py`、`python3 tests/test_shipped_wording.py`、`python3 tests/test_route_gate.py`、`python3 tests/test_routing_profile_parity.py`、`python3 tests/test_runner_contract.py`、`python3 tests/test_telemetry.py`、`python3 tests/test_audit_telemetry.py`、`python3 tests/test_dispatch.py`、`python3 tests/test_agy_runner.py`。

---

## 3. 风险与触发条件（Risks）

1. **`xhigh` 在 `crux` 内被静默滥用**：将 `xhigh` 并入 `crux` 后，若仅靠散文约束「仅失败接管或用户声明使用」而无机械拦截，主代理可能在首轮 `key-difficulty` 时直接派发 `gpt-6.3-astra[xhigh]` 或 `opus-5-5[xhigh]`，拉高耗时与额度消耗。触发条件：`route-gate.py` 与 `routing-profile.mjs` 对 `crux` 格内所有拨盘放行同一组依据。
2. **台账统计口径新旧混杂**：`telemetry.jsonl` 中 7.0.0 与 7.1.0 的记录使用 `blocking_count` / `suggestion_count`，7.2.0 引入 `high_count` / `medium_count` / `low_count` 后，若 `audit-telemetry.py` 未做双口径聚合，跨版本复盘统计会出现断层。触发条件：执行不带 `--since` 或跨 7.1.0/7.2.0 窗口的台账审计。
3. **脏主工作区单写掩盖 `no_diff`**：放宽 P0-1 允许主工作区存在未提交协调件或前序改动时直接跑单一写入合同后，`run-codex.mjs:798-800` 的 `state.changedFiles.length === 0` 无法捕获空跑（整树已有脏文件）。触发条件：主工作区已有未提交文件，且 `worker` 未改任何目标文件就退出。缓解方式：主代理验收必须按 `git status --porcelain -- <Files>` 与路径范围 `git diff <Files>` 核实目标路径非空变更。
4. **固定槽位工作树残留污染下轮合同**：按 `wt-1`、`wt-2`、`wt-3` 复用目录名时，若上轮合入遗漏未跟踪文件或未重置 `HEAD`，下轮执行器会带着脏树或旧基线开跑。触发条件：未执行清场检查即直接复用旧槽位目录。
5. **7.1.0 未完结导致基线漂移**：本方案基于 `2026-12-12` 进行中的 7.1.0 工作区状态测量（`SKILL.md` 为 `25,997` 字符）；若 7.1.0 最终提交又改动了路由或文档行号，工单 01 动工前须重新核对行号与字符基线。触发条件：7.1.0 收尾提交与当前工作区快照存在差异。
6. **`gpt-6.3-astra` 在安全审计类提示词下静默拒答（外部报告）**：若后续将三档审查用于安全向大范围审计，`gpt-6.3-astra` 可能触发安全策略直接返回短拒答。触发条件：审查提示词包含系统性安全渗透或漏洞审计措辞。

---

## 4. 待用户决策项（For the user to decide）

以下四处细项需在合并 Claude 方案后由椰椰最终确认（均不影响主方向）：

1. **`explorer` `crux` 是否保留 `opus-5-5` 作次选**：建议写成 `sonnet-5-5[medium*, high] › opus-5-5[high*, xhigh]`，以便你显式点名「用 opus 探查」时能通过 `route-gate.py`；还是彻底从 `explorer` 行移除 `opus-5-5`？
2. **`crux` 内 `xhigh` 的约束强度**：选「仅散文约定（默认用 `*` 强度，`xhigh` 仅失败接管或用户声明），代码不加特判」，还是在 `route-gate.py` 与 `routing-profile.mjs` 加一条硬校验「`dial` 含 `[xhigh]` 时 `basis.kind` 仅限 `failure` 或 `user-declaration`」？
3. **三档优先级的规范英文标签与台账字段**：运行时文档与顾问输出固定采用 `high` / `medium` / `low`（中文兼容 `高` / `中` / `低`），还是采用 `p1` / `p2` / `p3`？台账 `runner_receipt` 建议写入 `high_count`、`medium_count`、`low_count` 并让 `audit-telemetry.py` 兼容旧记录的 `blocking_count` / `suggestion_count`。
4. **旧版 7.0.0 / 7.1.0 中正在运行的跨版本兼容**：虽然版本号定为 `7.2.0`，但删去 `rescue` 列仍会拒绝旧格式 `tier=rescue` 的派发请求；是否接受在 `7.2.0` 直接拒绝 `rescue` 并由拒绝提示引导改写为 `mainstay` 或 `crux`（不保留静默别名映射）？

---

## 5. 未确认 / 未核查项（Not found）

1. **Windows 侧历史会话正文与思考块**：历史价格与速度零引用的统计仅覆盖 WSL `~/.claude/projects/`，未扫描 `/mnt/c/Users/*/.claude/projects/`（跨盘大目录扫描耗时高，已中止；台账 `telemetry.jsonl` 已覆盖 WSL 与 Windows 双侧）。
2. **7.1.0 最终定稿基线**：当前 7.1.0 更新任务仍在另一会话中执行，其最终提交后的 `SKILL.md`、`runners.md` 精确字符数与行号尚未定型。
3. **`gpt-6.3-astra` 安全审计拒答现象**：仅从外部仓库 `phuryn/product-engineering` 的 `static-audit` 文档核实到其 `2026-12-12` 观察记录，未在本机通过 `codex` CLI 实测复现。
4. **`plugin/scripts/run-codex.mjs` 其余非关键区段**：本次只核实了 `tier` 校验（第 149–150 行）与 `dirty_baseline` / `unexpected_diff` / `no_diff` 逻辑（第 548–605、779–805 行），未逐行通读全文 800 余行。

## Comments

- 2026-12-13 文档整理清账：状态由 `needs-triage` 改为 `resolved`。已随版本发布，依据见 `.scratch/refactor/261213-reorganize-process-docs/issues/01-converge-statuses.md` A 组。
