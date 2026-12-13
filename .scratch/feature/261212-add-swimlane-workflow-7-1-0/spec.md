# 四阶段泳道协同、只读 `agy` 车道、首次写入关口与 7.0.0 复盘修补（7.1.0）

Status: ready-for-human

依据：[ADR 0045](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md)（`Status: accepted`，2026-12-12 椰椰审定）。相关复盘证据：[7.0.0 使用核查与问题汇总](../../feedback/261212-review-usage-after-7-0-0/problem-report.md)及其工单 [01](../../feedback/261212-review-usage-after-7-0-0/issues/01-judgment-line-missing-and-delegation-drift.md)、[02](../../feedback/261212-review-usage-after-7-0-0/issues/02-codex-advisor-chinese-finding-count.md)、[03](../../feedback/261212-review-usage-after-7-0-0/issues/03-audit-telemetry-since-prefilter.md)。外部参考：`docs/多模型协助.md`（未入库）、[分享一个我自己的Agent调度Skill.md](../../../docs/分享一个我自己的Agent调度Skill.md) 及本地 MIT 开源参考 `agent-cast`。

## 目标

- 在现有判断卡与三档路由之上落地四阶段泳道协同与三级分级：Claude 主控理解与查码 → 小改写 `Unit:` 行直出；新功能、跨两模块及以上或需派 GPT 车道的任务先发带 `Unit:` 分工表的方案拍板；触发决策类型门规划三项或用户点名时经 Gemini 盲双轨独立出稿并对照代码四栏合并后再拍板 → 按拍板分工执行（界面与小改归 Claude，独立后端交 `codex` 车道） → 完成后走跨厂商第 3 层验收（保持 ADR 0039 不重跑已通过测试）与授权提交。
- 新增只读 `agy` 车道（`plugin/scripts/run-agy.mjs`）、共用运行器内核 `plugin/scripts/runner-common.mjs` 与统一单命令快捷派发入口 `plugin/scripts/dispatch.mjs`：仅服务复杂方案盲双轨与界面文案交互顾问（保守触发）两类只读 `advisor` 报告场景，默认拨盘 `gemini-4-neon[high]`（极复杂架构 `gemini-4-neon[xhigh]`）；采用「默认临时副本隔离 + 超阈值大仓库原目录降级并开跑前备份 + 工具事件写入检测 + 真实工作区快照（副本模式只提醒）」保障只读（`run-codex.mjs` 行为不变），并将 `agent-cast` 的 6 项运行器工程能力吸收进共用内核（`run-batch.mjs` 保持 `codex`-only）。
- 落地升级后的 ADR 0038 决策 16 首次写入硬拒绝一次关口 `plugin/hooks/edit-gate.py`（判断范围内既无已批准的方案、也无合法编码 `Unit:` 行时，每条用户消息的首次写入 `deny` 并写明改法，仅拦第一次）与 `ExitPlanMode` 方案格式检查 `plugin/hooks/plan-gate.py`（只用 `PreToolUse`），并向台账写入 `edit_gate` 事件。
- 收紧判断卡自做出口、加一行拍板触发句、删去宿主自带 `advisor` 一句并写明第 3 层验收以插件 `advisor` 回执为准，保持判断卡在 `3,000` 字符以内（基线 `2,886`）；拍板细则（决策类型门各项去向、单行 `dispatch.mjs` 快捷入口等）拆入按需文件 `plan-gate.md`，`agy` 车道契约拆入 `agy-lane.md`（上限 `6,000`），并新增 `scenes/{plan,check,ui-copy,review,work}.md` 五份场景模板（含二轮防发散条款）。
- 打包修复 7.0.0 复盘中已定位的 `run-codex.mjs` 中文分组发现计数归零缺陷与 `audit-telemetry.py` 忽略 `--since` 预过滤超时缺陷，并提供双侧 `8` 份全局 `CLAUDE.md` 更新指引（落实 ADR 0038 决策 18）。

## 证据（基线，截至 `2026-12-12T08:04Z`）

| 指标 | 基线 | 目标 | 来源 |
|---|---|---|---|
| 活跃会话 `worker` 派发 | `0 / 34` 会话（`0` 次） | 独立后端模块在拍板后稳定进入 `codex` 车道 | [反馈总报告](../../feedback/261212-review-usage-after-7-0-0/problem-report.md)、[工单 01](../../feedback/261212-review-usage-after-7-0-0/issues/01-judgment-line-missing-and-delegation-drift.md) |
| 判断行缺失与全 `who=self` | `0038-1` 达 `11/24`；`26/26` 判断行全为 `who=self` | 首次写入关口与重判断点消除静默漏判 | 同上 |
| 宿主内置 `advisor` 替代第 3 层验收 | `23/34` 会话使用内置 `advisor`；多文件自改缺跨厂商验收 | 正确性关键改动稳定经 `codex` 插件 `advisor` 验收 | 同上 |
| `run-codex.mjs` 中文分组计数 | `c096f052` / `4552492e` 均漏计归零 | 英文与中文分组标题、前置标签均准确计数 | [反馈工单 02](../../feedback/261212-review-usage-after-7-0-0/issues/02-codex-advisor-chinese-finding-count.md) |
| `audit-telemetry.py --since` 耗时 | WSL 跨盘扫描超时（`> 90s`） | 秒级完成，支持 `edit_gate` 与 `lane: "agy"` | [反馈工单 03](../../feedback/261212-review-usage-after-7-0-0/issues/03-audit-telemetry-since-prefilter.md) |
| 运行时文档字符预算实测 | `SKILL.md` `25,949/26,000`；`routing-profile.md` `4,992/5,200`；`delegation-card.md` `2,886/3,000` | 新增文字靠精简或按需外移，守住全部既定上限 | `test_context_budget.py`、`test_session_start.py` |

## 计划

**实施工作规则。** 实施期沿用仓库现行 `AGENTS.md`（不设常设「全程编排」声明，按单元与产物类别边界分工）：协调件（ADR、spec、工单、`CONTEXT.md`、版本字段）由主代理编写；代码、测试与 `routing-profile.md` 经普通 `worker`（后端 JS 与 Python 优先 `codex` 车道）完成；英文准则散文由主代理编写，`docs/zh/**` 孪生、`README.md` 与 `docs/manuals/7.1.0.html` 经同模派发同步。所有代码与关键散文改动均需通过独立第 3 层跨厂商验收。

| 工单 | 内容 | 预计执行者 | 依赖 | 对应反馈 |
|---|---|---|---|---|
| [01](issues/01-agy-cli-and-pretooluse-probes.md) | Windows `agy.exe` 长提示词与进程清理、`ExitPlanMode` 双钩子与 `bypassPermissions`、`PreToolUse` 子代理识别与同消息去重状态、副本复制耗时基准 | 主代理实跑 | 无（前置） | — |
| [02](issues/02-agy-runner-and-profile-plumbing.md) | `run-agy.mjs`（混合隔离、降级备份、写入检测）、共用内核 `runner-common.mjs`、快捷入口 `dispatch.mjs`、`routing-profile.mjs`、`route-gate.py`、`receipt-gate.py`、`hooks.json`、`routing-profile.md`（含 `Price` 排序）与孪生及测试 | `codex` 车道 `worker`（档案孪生同步用普通 `worker`） | 01 的探针 1、3（`agy` 事件一项）与 4 | — |
| [03](issues/03-edit-gate-and-plan-gate-hooks.md) | 必选 `plugin/hooks/edit-gate.py`（每条用户消息硬拒绝一次）、`plugin/hooks/plan-gate.py`（只用 `PreToolUse`）、`hooks.json` 注册与 `tests/test_edit_gate.py` / `tests/test_plan_gate.py` | `codex` 车道 `worker` | 01 的探针 2 与 3 | [反馈工单 01](../../feedback/261212-review-usage-after-7-0-0/issues/01-judgment-line-missing-and-delegation-drift.md) |
| [04](issues/04-codex-finding-count-and-audit-prefilter.md) | `run-codex.mjs` 中文分组计数修复、`scripts/audit-telemetry.py` `--since` 预过滤与 `edit_gate` / `lane: "agy"` / `Bash` 改码口径、回归测试 | `codex` 车道 `worker` | 02 的共用内核搬移（同改 `run-codex.mjs`）；之后可与 02、03 其余部分并行 | [反馈工单 02](../../feedback/261212-review-usage-after-7-0-0/issues/02-codex-advisor-chinese-finding-count.md)、[03](../../feedback/261212-review-usage-after-7-0-0/issues/03-audit-telemetry-since-prefilter.md) |
| [05](issues/05-delegation-card-and-swimlane-docs.md) | `delegation-card.md` 收紧与一行拍板触发句、按需文件 `plan-gate.md` 与 `agy-lane.md`、5 份 `scenes/*.md` 场景模板、`SKILL.md`/`runners.md` 指针、`CONTEXT.md`、`README.md`、`docs/zh/**` 孪生、`test_context_budget.py`、历史 ADR 回指 | 英文准则主代理；`docs/zh/**` 与 `README.md` 同模派发；协调件主代理 | 02、03 接口定型；ADR 0045 转 `accepted` | [反馈工单 01](../../feedback/261212-review-usage-after-7-0-0/issues/01-judgment-line-missing-and-delegation-drift.md) |
| [06](issues/06-global-claude-md-sync-and-7-1-0-release.md) | 产出双侧 8 份全局 `CLAUDE.md` 更新指引、编写 `docs/manuals/7.1.0.html`、版本字段升 `7.1.0`、批次验收、授权后推送与双端更新 | 说明书同模派发；版本字段主代理；全局 `CLAUDE.md` 与推送更新归椰椰授权 | 01–05 全部完成验收 | [反馈工单 01](../../feedback/261212-review-usage-after-7-0-0/issues/01-judgment-line-missing-and-delegation-drift.md) |
| [07](issues/07-simplify-agy-runner.md) | 精简 `run-agy.mjs`：原工作区只读运行，写入只按工具事件判定；去掉临时副本隔离与路径还原、原目录降级与备份、内容哈希快照与机密变量黑名单，删回执键 `isolation_mode`、`backup_dir`、`copy_writes`、`real_tree_changed` 与台账字段 `isolation_mode`、`real_tree_overlap` | ADR 主代理；代码与测试经 `codex` 车道 `worker` | 02、04 的修正契约已交付 | 椰椰 2026-12-12 决定「精简」 |

**分工表（`Unit:` 行，按 `AGENTS.md` 产物类别边界）：**

- `Unit: 01 探针 who=self basis=要在本机 Claude Code 会话与 Windows agy 上实跑，结果决定 02、03 的接口`
- `Unit: 02a 共用内核原样搬移 who=worker basis=默认 1：后端模块，接口固定 dial=gpt-6.2-sol[medium]`
- `Unit: 02b1 agy 运行器与路由钩子 who=worker basis=默认 1 dial=gpt-6.2-sol[medium]`
- `Unit: 02b2 dispatch.mjs 快捷入口 who=worker basis=默认 1 dial=gpt-6.2-sol[medium]`
- `Unit: 02c 路由档案与孪生 who=worker basis=AGENTS.md：档案与孪生走普通 worker dial=sonnet-5-5[high]`
- `Unit: 03 两个钩子 who=worker basis=默认 1 dial=gpt-6.2-sol[medium]`
- `Unit: 04 随版修复 who=worker basis=默认 1 dial=gpt-6.2-sol[medium]`
- `Unit: 05 英文准则散文 who=self basis=新规则，磁盘上无参照源（ADR 0040 决策 2）`
- `Unit: 05 中文孪生与 README who=worker basis=AGENTS.md：同模派发 dial=opus-5-5[high]`
- `Unit: 06 说明书 who=worker basis=AGENTS.md：同模派发 dial=opus-5-5[high]`
- `Unit: 06 版本字段、全局指引、ADR 与工单 who=self basis=协调件`
- `Unit: 验收 who=advisor basis=第 3 层，跨厂商 dial=gpt-6.2-sol[medium]`；共用内核与两个钩子属高风险文件，用 `gpt-6.2-sol[xhigh]`。

顺序：02a 先行，`run-codex.mjs` 现有测试全部通过后（测试只允许改两处复制清单，见决定 10），再按下面「并发与隔离」的串行顺序推进 02c、02b1、02b2、03、04。2026-12-12 椰椰决定精简 `agy` 运行器后，余下顺序改为：07 → 工单 04 的第 3 层验收（在精简后的状态上审）→ 05 → 06。07 与 04 同改 `runner-common.mjs`、`telemetry.mjs`、`hooks/telemetry.py`、`scripts/audit-telemetry.py`，必须串行。推送与双端更新、改动双侧全局 `CLAUDE.md`，都要椰椰当次授权。

- **并发与隔离（2026-12-12 改为串行）：** 02a 之后按 02c、02b1、02b2、03、04 串行，都在主工作区运行。原因：
  - 共用文件：02b 与 03 都改 `plugin/hooks/hooks.json`；02b 与 04 都可能改 `plugin/scripts/run-codex.mjs`；02b、03、04 都改 `tests/test_telemetry.py`。
  - 独立 `git worktree` 只能从已提交的版本建立，02a 的改动未提交；提交要椰椰授权。椰椰授权提交后，可以改回并行。
  - 02b 拆成 02b1 与 02b2（2026-12-12）：`dispatch.mjs` 读场景文件，场景文件格式是接口，已先写进 ADR 0045 决策 12；一份契约含三个新脚本加六个测试文件，超出一条车道的合理上下文；两份都改 `runner-common.mjs`，所以串行。02b2 的测试用临时目录里的夹具场景文件，不在 `plugin/skills/` 下建文件。
  - 02c 先于 02b：02b 的 `routing-profile.mjs` 解析与 `test_routing_profile_parity.py` 依赖 02c 写入档案的 `gemini-4-neon` 与 `agy lane` 续用窗口。05 在 02、03 合入主工作区并锁定路径、CLI 标志与预算上限后再开始撰写，确保散文与代码一对一对齐。
- **独立验收：** 每次核心代码或规则改动完成后，经 `run-codex.mjs` 报告模式交 `gpt-6.2-sol` 做第 3 层验收，两轮阻断未清零时停下交椰椰裁决。

## 椰椰的决定（2026-12-12）

1. **`agy` 车道职责：** 承担复杂方案盲双轨出稿 + 界面文案与交互顾问（均走只读报告模式，不改代码；界面文案顾问按保守规则触发：新建页面、调整核心交互流程或成段空状态/引导/报错文案，琐碎状态词微调默认不触发）。
2. **复杂方案盲双轨与决策门二分：** 规划阶段命中决策类型门三项（架构选型/数据迁移/API 形状/重构策略；推翻既定方案；修改公共接口或跨模块依赖）或用户显式点名时，由「Gemini 盲双轨 + 合并 + 拍板」完成方案级决策门，不再另外咨询宿主自带 `advisor`；执行中途的「放宽验收标准」「同一问题两次失败」两项照旧咨询宿主自带 `advisor`（这两项的去向已由第 8 条取代）。
3. **拍板分界线、分工表与收尾范围：** 几十行内、单一模块、结果唯一且无歧义的小修写 `Unit:` 行直接做；新功能、跨两模块及以上改动或需派 GPT 车道的任务，必须先发带 `Unit:` 语法分工表的方案给椰椰拍板后再动工。「完成后延时」仅指第 3 层跨厂商验收（维持 ADR 0039 不重跑测试），合并请求到上线流程不在插件范围。
4. **默认拨盘、价格排序与版本打包：** 路由档案先只登记 `gemini-4-neon`（`flagship`），价格顺序里 `gemini-4-neon` 最低且排在 `gpt-6.2-sol` 之前；默认 `gemini-4-neon[high]`（置 `advisor/mainstay` 末位）并在 `crux` 置 `gemini-4-neon[xhigh]` 末位，在 `Advisor mapping` 显式点名盲双轨与界面文案用 `agy`，代码验收仍走 `codex`（`gpt-6.2-sol`）。7.1.0 同版打包 `codex worker` 轻量直派（`dispatch.mjs --scene work` + `agy-lane.md`）、第 3 层验收归属以及 7.0.0 复盘缺陷修复（中文分组计数、`--since` 预过滤、全局 `CLAUDE.md` 更新指引）。
5. **与 `agent-cast` 整合路线：** 保持 `fable-advisor` 独立自含，7.1.0 不引 ACP，吸收 `agent-cast` 的 6 项运行器内核能力、5 份场景模板（`plan`、`check`、`ui-copy`、`review`、`work`）、二轮防发散条款以及单命令快捷派发入口 `dispatch.mjs`，并在借鉴代码/提示词文件头注明 MIT 出处；风控停用错误（`"violation of Terms"` / `"PERMISSION_DENIED"`）不重试、不换候选，直接交椰椰。
6. **四项分歧合并裁决（A1–A4）：**
   - **A1 只读隔离：** 采用混合策略——默认临时副本隔离防脏（含路径映射回相对路径与续用传新副本路径），超过体积/文件数阈值的大仓库改为原目录配合提示词约束；**双模式均执行真实工作区精确内容哈希 + `HEAD` 前后快照（脏基线也检查）**。（2026-12-12 椰椰修订为精简方案：原工作区只读运行，写入只按工具事件判定，副本、降级备份与快照都删去，见工单 07。）
   - **A2 首次写入关口：** 采用每条用户消息无批准标记且无合法新编码 `Unit:` 行时**首次写入硬拒绝一次（`deny`）**并写明改法，同一消息第二次放行。
   - **A3 `ExitPlanMode` 钩子：** 先在工单 01 探针验证 `ExitPlanMode` 双钩子与 `bypassPermissions` 兼容性，通过则并入 `plan-gate.py`，不通过则降级为仅靠 `edit-gate.py` + 对话式拍板。（探针结果不在这两个分支内，见决定 9。）
   - **A4 批次调度与工作区合并：** `run-batch.mjs` 在 7.1.0 保持 `codex`-only；合并定稿入统一 ADR 0045 与 `.scratch/feature/261212-add-swimlane-workflow-7-1-0/` 并删除重复草稿 `.scratch/swimlane-flow-7-1/`。

7. **A1 补充与文档拆分（2026-12-12，Claude 会话逐条核对后确认）：**写入检测、降级模式备份两项已由工单 07 修订：只保留工具事件检测，备份与快照删去。
   - **写入检测：** 若工单 01 探针 3 证实 `agy` 的 `stream-json` 事件带工具名与目标路径，直接检测 `agy` 调用的写入类工具；否则副本模式下真实工作区快照的变化只在回执 `real_tree_changed` 列出路径作提醒，不判失败。原目录降级模式有变化仍判 `unexpected_diff`。
   - **降级模式备份：** 原目录模式开跑前把已修改与未跟踪文件复制到临时备份目录，判 `unexpected_diff` 时回执写出 `backup_dir`。
   - **`codex` 不变：** 内容哈希快照只用于 `agy`；`run-codex.mjs:1243-1246` 报告模式脏基线跳过逻辑保持不变，共用内核原样搬移。
   - **改写方：** ADR 0045 与本目录工单由 Claude 会话独自改写。
8. **插件规则与宿主自带 `advisor` 解绑（2026-12-12）：** 插件不规定宿主自带 `advisor` 何时调用，也不把它算作满足任何插件关口。放宽验收标准交椰椰定；同一问题两次失败派插件 `advisor`（`check` 场景，`gpt-6.2-sol[high]`）；第 3 层验收以插件 `advisor` 回执为准。见 ADR 0045 决策 13。
9. **工单 01 探针结论（2026-12-12）：** 探针 1–4 全部完成，记录见[工单 01](issues/01-agy-cli-and-pretooluse-probes.md) Comments。椰椰按结果定四项：
   - **`plan-gate.py` 只保留 `PreToolUse` 检查：** 批准框默认项「清上下文并批准」不触发 `PostToolUse`，不写批准标记；`edit-gate.py` 从 transcript 识别批准（原会话的批准结果，或新会话带 `planContent` 的第一条用户记录）。
   - **接受同一条消息里的判断行导致的多拒一次（每条用户消息至多一次）：** 交互式会话里钩子读不到同一条消息里的判断行；这类拒绝在台账记为误拒（`false_positive: true`），复盘单独统计。
   - **机密变量只在 `agy` 车道按名字剥离：** 剥离 `CLAUDE`、`CODEX_`、`ANTIGRAVITY_` 前缀与含 `API_KEY`、`TOKEN`、`SECRET`、`PASSWORD`、`CREDENTIAL` 等的变量；`codex` 车道保持原样，记入 ADR 0045 已知缺口。（2026-12-12 椰椰修订：机密变量黑名单删去，`agy` 车道只去掉宿主前缀，见工单 07。）
   - **删除两条含外发机密的 `agy` 探针会话记录：** 已删除。
   决定 1–3 写入 ADR 0045 决策 2、6、「未采纳」「已知缺口」与复盘条件 8，以及工单 02–05。
10. **02a 的测试约束（2026-12-12）：** 两个测试辅助函数（`tests/test_runner_contract.py:50-63` 的 `copy_runner`、`tests/test_runner_lifecycle_windows.cjs:55-57`）搭临时插件目录时只复制 `run-codex.mjs` 与 `routing-profile.mjs`，搬出 `runner-common.mjs` 后测试会加载失败。椰椰确认只允许这两处各加一行复制 `runner-common.mjs`，任何断言不改。已写入 ADR 0045 决策 2 与工单 02。

## Batch checks

- **Python 全量与结构测试（WSL）：** 逐一运行 `tests/test_*.py`（含 `test_agy_runner.py`、`test_dispatch.py`、`test_edit_gate.py`、`test_plan_gate.py`、`test_routing_profile_parity.py`、`test_route_gate.py`、`test_receipt_gate.py`、`test_session_start.py`、`test_subagent_start.py`、`test_telemetry.py`、`test_audit_telemetry.py`、`test_runner_contract.py`、`test_runner_lifecycle.py`、`test_batch_scheduler.py`、`test_flag.py`、`test_context_budget.py`、`test_gate_list_parity.py`、`test_zh_mirror.py`、`test_shipped_wording.py`）。时机：工单 02–05 全部合入且版本号字段待/已更新后，在工单 06 统一执行；执行者：主代理或指定检查员。结果：passed（2026-12-12，版本字段升级前全量 19 个文件退出码均为 0；升级后重跑 `test_shipped_wording` 78/78、`test_session_start` 11/11）。
- **Windows 原生生命周期与混合隔离/非 Git 快照校验：** 在 Windows 临时副本上运行 `node tests/test_runner_lifecycle_windows.cjs` 与 `node tests/test_batch_lifecycle_windows.cjs`，并对 `run-agy.mjs` 的 Windows 长提示词临时文件读取、中断、风控错误识别、**临时副本隔离路径还原、大仓库原目录降级与脏基线/非 Git 目录内容哈希快照**执行跨平台实测。时机：工单 02 合入后、工单 06 发布前；执行者：主代理。结果：passed（2026-12-12，`<win-temp>\fa-71` 副本：`test_runner_lifecycle_windows.cjs` 3 项、`test_batch_lifecycle_windows.cjs` 1 项通过；两侧脏仓真实运行见工单 07）。（工单 07 删去副本隔离、降级与快照后，这一项的后半改为两侧各跑一次脏仓真实运行，见工单 07「Verification」。）
- **字符预算与判断卡基线：** 核对 `tests/test_context_budget.py` 与 `tests/test_session_start.py` 全部 PASS，记录 `delegation-card.md`（基线 `2,886 ≤ 3,000`）、`agy-lane.md`（`≤ 6,000`）、`SKILL.md`（基线 `25,949 ≤ 26,000`）与 `routing-profile.md`（基线 `4,992 ≤ 5,200`）实测字符数。时机：工单 05 验收与工单 06 发版前；执行者：主代理。结果：passed（2026-12-12：`delegation-card.md` 2,989、`agy-lane.md` 5,399、`plan-gate.md` 4,536、`SKILL.md` 25,997、`runners.md` 11,923、`routing-profile.md` 4,961；两个测试全部通过）。
- **复盘脚本端到端实测（WSL 跨双侧家目录）：** 运行 `python3 scripts/audit-telemetry.py --home <wsl-home> --home <win-home> --since 2026-12-07 --redact`，验证耗时明显低于原超时阈值、输出正常且支持 `edit_gate`、`lane: "agy"` 与 `Bash` 改码抽检。时机：工单 04 与 02/03 完成后；执行者：主代理。结果：passed（2026-12-12，退出码 0，用时 15.6 秒；输出含 `edit_gate` 统计、`agy` 派发与 `error_class` 分布、`Bash` 改码抽检）。
- **7.1.0 说明书自检与双端发布后抽检：** 验证 `docs/manuals/7.1.0.html` 完整覆盖 7.1.0 全貌与相对 7.0.0 变更，授权推送并更新 WSL 与 Windows 双端后，核对两侧缓存目录版本 `7.1.0` 与实际行为（含 `SessionStart` 注入、`edit-gate.py`、`run-agy.mjs` 与条件 `plan-gate.py`）。时机：工单 06 收尾；执行者：主代理（推送/全局入口改动需椰椰当次授权）。结果：说明书自检 passed（结构、锚点、型号写法检查与第 3 层核查后修正，见工单 06 Comments）；双端发布后抽检 pending（需椰椰授权推送与更新）。

## Comments

### 2026-12-12 Claude 会话对合并定稿的逐条核对

对象：ADR 0045（`-edit-gate.md`，01:10 版）与本目录 01:11 版工单。Claude 侧原稿按 A4 已删除，本条是 Claude 侧唯一留存。核对结论：两边的合并稿除下列五处外一致。第 1、3 条改动椰椰的 A1，第 2 条是 A1 原文之外的范围扩展，这三条待椰椰定；第 4、5 条不涉及椰椰的决定，由改写方直接落实。

1. **真实工作区内容哈希会把并发写入误判为 `unexpected_diff`（ADR 决策 2 第 3 款）。** 盲双轨时主代理「在起草自己方案的同时后台调起 `run-agy.mjs`」（决策 3）。本仓 `.scratch/` 受 Git 跟踪，主代理在这里写方案就会改动真实工作区；椰椰在编辑器里的改动、同仓另一个会话（今天两个会话就是并发写同一仓库）也一样。副本模式下 `agy` 本来写不到真实工作区，这道检查只防它用绝对路径写回，却会因别人的写入判定整次运行失败。Claude 原稿的「第二道检测」有同样的问题。可选做法：其一，照 A1 判失败；其二，副本模式下只在回执列出变化的路径作提醒，原目录降级模式仍判 `unexpected_diff`；其三，若工单 01 实测 `stream-json` 的 `step_update` 事件带工具名与目标路径，改为直接检测「`agy` 调用了写入类工具」，两种模式都适用，也不受别人写入的影响。两种模式都排除 `.fable-advisor/`。改动 A1，待椰椰定。
2. **替换 `run-codex.mjs:1243-1246` 的跳过逻辑缺少依据。** 该处 `shortcut` 注释写的替换条件是「报告模式车道在 `dirty_baseline` 为真时写入」，`codex` 至今没有出现；`codex` 报告模式有真正的只读沙盒。替换后，椰椰常见的脏工作区里每次后台 `codex` 验收都会遇到第 1 条的误判。A1 原文只说双模式快照，没有提到 `codex`，这一项来自 ADR 的展开。建议：`codex` 保留原逻辑，内容哈希只用于 `agy`；工单 02a 保持原样搬移，`run-codex.mjs` 行为不变。待椰椰定。
3. **原目录降级模式是事后检测，椰椰未提交的改动可能被覆盖后无法找回（A1 第 2 款）。** 检测到时 `agy` 已经写完，快照只存哈希，不存内容。建议：降级模式开跑前把已修改与未跟踪文件复制到临时备份目录，判 `unexpected_diff` 时回执写出备份路径。这一条改动椰椰的 A1，需椰椰确认。
4. **工单 01 探针 3 漏了一项会让关口误拦每次合规写入的时序。** 模型在同一条助手消息里先写 `Unit:` 行、再调 `Edit`，`PreToolUse` 触发时这段文字是否已进 `transcript_path`。若尚未写入，每条用户消息的第一次合规写入都会被拒一次。落实：探针 3 加这一项，并一并实测 `stream-json` 事件是否带工具名与目标路径（第 1 条做法三）；若文字未写入，放行条件改为读钩子负载里能拿到的同消息文本，或改用 `.fable-advisor/` 状态文件。
5. **拍板规则放在 `agy-lane.md`（决策 8）。** 普通方案不经过 `agy`，主代理却要读 `agy-lane.md` 才拿得到三级分级与分工表格式，文件名与内容不符。落实：拍板流程单列 `plan-gate.md`，`agy-lane.md` 只写车道契约；两份文件的上限在工单 05 动笔前一起写进 `tests/test_context_budget.py`。

另记一项风险：判断卡余 `114` 字符，要新增拍板关口、盲双轨触发、文案审阅触发、中途咨询分工、`dispatch.mjs` 一行与内置 `advisor` 禁替代，还要收窄默认 1、补默认 3。决策 7 照原文写不进判断卡。落实：判断卡只加一行触发句指向 `plan-gate.md`，细则放按需文件；工单 05 先写判断卡并过 `tests/test_session_start.py`，再写其他文档。

已落实（2026-12-12）：第 1–3 条按椰椰回答写入 ADR 0045 决策 2、「未采纳」与工单 02，第 4 条写入工单 01 探针 3 与工单 03，第 5 条与判断卡风险写入 ADR 0045 决策 7、8 与工单 05；椰椰的回答记为上文「椰椰的决定」第 7 条。
