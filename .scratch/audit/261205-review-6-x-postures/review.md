# 7.0.0 开发产出评审验收记录

Status: resolved

- 评审日期：`2026-12-06`
- 评审范围：`76e64b5..ca1ff32`（本地 `main` 的 `HEAD`）
- 评审模型：跨厂商只读评审（Gemini 4 Carbon High）
- 上游依据：[spec.md](spec.md)、[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md)、[ADR 0039](../../../docs/adr/0039-review-severity-and-mechanical-checks.md) 及 `issues/01` 至 `08`。
- 总体裁决：**`ACCEPT-WITH-REWORK`**（检出 **3 项 `blocking`**、**5 组 `suggestion`**；本文件仅记录问题清单供椰椰统一安排修复，本轮未修改任何交付物、未暂存、未提交）。

---

## 一、阻断项（`blocking`，共 3 项）

### B1 — 报告模式执行侧前言遗漏「仅含建议项时裁决必须为 `ACCEPT`」的规则

- **位置**：`plugin/skills/orchestration/lane-preamble-report.md:5`、`docs/zh/skills/orchestration/lane-preamble-report.md:5`。
- **现状与原文引用**：
  - `plugin/skills/orchestration/routing-profile.md:36-37` 默认将常规验收派给 `gpt-6.2-sol[medium]`、高风险验收派给 `gpt-6.2-sol[xhigh]`，经 `run-codex.mjs`（或 `run-grok.mjs`）以 `mode: "report"` 运行；运行器前置 `lane-preamble-report.md`，不读取 `claude` 车道的 `plugin/agents/advisor-*.md`。
  - 当前 `plugin/skills/orchestration/lane-preamble-report.md:5` 只写了 `blocking` 与 `suggestion` 的划分条件（`"Each advisor finding is marked blocking or suggestion."` 及其触发路径与后果清单），没有写出 `ACCEPT`、`ACCEPT-WITH-REWORK`、`REJECT` 三档裁决的映射规则。
  - 对比 `plugin/agents/advisor-l.md:31`、`advisor-md.md:31`、`advisor-h.md:31`、`advisor-xh.md:31` 均已写明：`"With only suggestion findings the verdict is ACCEPT, the suggestions appended; any blocking finding rules out ACCEPT, and the verdict is then ACCEPT-WITH-REWORK or REJECT."`。
- **触发路径与违反的依据**：当 `codex` 车道或 `grok` 车道的 `advisor` 执行第 3 层验收，且检出 0 条 `blocking` 发现与若干条 `suggestion` 发现时，执行侧契约没有禁止它返回 `ACCEPT-WITH-REWORK`。这违反了 [ADR 0039](../../../docs/adr/0039-review-severity-and-mechanical-checks.md) 决策 1（「有 `blocking` 时裁决为 `ACCEPT-WITH-REWORK` 或 `REJECT`；只有 `suggestion` 时裁决为 `ACCEPT`，建议附在后面」）。
- **建议最小修改**：在 `plugin/skills/orchestration/lane-preamble-report.md:5` 与 `docs/zh/skills/orchestration/lane-preamble-report.md:5` 同步补入与 `advisor-*.md:31` 一致的验收形状裁决映射句。

### B2 — `.claude-plugin/marketplace.json` 遗漏同类描述更新，残留 6.x 双姿态与松散型号名

- **位置**：`.claude-plugin/marketplace.json:4, 15`（关联检查：`tests/test_shipped_wording.py:10, 171`）。
- **现状与原文引用**：
  - 工单 06 更新了 `plugin/.claude-plugin/plugin.json:4` 的 `description`，工单 07 将 `.claude-plugin/marketplace.json:13` 的 `version` 升至 `"7.0.0"`，但漏改同文件两处描述：
  - `.claude-plugin/marketplace.json:4`（`metadata.description`）：`"Role pool for Claude Code and Cursor: any model as the main agent, orchestrating or implementing posture, explorer / worker / advisor at mainstay / crux / rescue, grok / codex / claude / handoff lanes, and a bundled routing profile."`
  - `.claude-plugin/marketplace.json:15`（`plugins[0].description`）：`"Role pool: any model can be the main agent; two postures (orchestrating: deliverables only through a worker; implementing: the main agent may edit directly); explorer, worker, and advisor at mainstay, crux, and rescue; grok, codex, claude, and handoff lanes. A bundled routing profile maps (role, tier) to models; GPT family via the codex runner (currently GPT-6 Astra default); escalation climbs a ladder (rework ticket, then the next tier)."`
- **触发路径与违反的依据**：宿主插件市场展示插件简介时，仍会向用户呈现过时的 6.x 双姿态规则与停留在两代之前的型号名 `"currently GPT-6 Astra default"`。这违反了 [ADR 0039](../../../docs/adr/0039-review-severity-and-mechanical-checks.md) 决策 6（同类入口一并修改）、工单 06 目标以及仓库 `AGENTS.md`「Canonical notation for the user's declarations」（`"GPT-6 Astra"` 命中 `tests/test_shipped_wording.py:68` 的松散型号名正则，仅因 `test_shipped_wording.py:10, 171` 只扫描 `plugin/**`、`docs/zh/**` 和 `README.md` 而漏过）。
- **建议最小修改**：将 `.claude-plugin/marketplace.json:4, 15` 同步改写为 `7.0.0` 的逐单元委派判断、判断卡、声明才有姿态、批次调度器、审查两级及锚定型号 `gpt-6.2-astra`；在 `tests/test_shipped_wording.py:171` 把 `.claude-plugin/marketplace.json` 纳入扫描范围。

### B3 — 版本说明书 `docs/manuals/7.0.0.html` 两处陈述与代码及仓库差异相反

- **位置**：`docs/manuals/7.0.0.html:592, 707`。
- **现状与原文引用**：
  1. `docs/manuals/7.0.0.html:592`：「调度器退出后，没有 `complete` 回执的契约保留待处理规格，标记陈旧之后回执门会挡下，直到主代理处理。」
  2. `docs/manuals/7.0.0.html:707`：「同一批删减里，`runners.md` 新增了批次调度器一节（第 12 节）。`routing-profile.md` 只删散文，表格与映射不动。」
- **触发路径与违反的依据**：
  1. 针对 `:592`：对照 `plugin/scripts/run-batch.mjs:162-165, 329-337`（`releaseMarker` 与 `finishContract`）及 `tests/test_batch_scheduler.py:231, 319, 358`，任何非 `complete` 契约（包括 `verification_failed`、`blocked`、`interrupted`、`no_receipt`）在调度器退出前已经删除主工作区 `.fable-advisor/running/<hash>.json`。主会话首次触发 `Stop` 时 `receipt-gate.py` 会立即拦截，不会留着标记等 180 秒陈旧后才挡下（只有外部运行器已持有标记的 `marker_conflict` 或进程遭 `SIGKILL` 未走清理时，磁盘上才留有新鲜标记）。此处与 `plugin/skills/orchestration/runners.md:200`（及中文孪生）相反，违反工单 07 步骤 1 准确描述批次调度器行为的验收标准。
  2. 针对 `:707`：此句误抄了 `issues/03-trim-mechanically-enforced-prose.md:34` 扫描前的 `Files` 约束括号；`git diff 76e64b5..ca1ff32 -- plugin/skills/orchestration/routing-profile.md` 仅包含工单 04 的声明日期与高风险验收行，提交 `2194c86` 未触碰 `routing-profile.md`，删减清单 `D1` 至 `D15` 也没有任何一条位于该文件。且 `:707` 与同页 `:762`、`:824`（只加了高风险一行与声明日期，其余未改）自相矛盾，违反工单 07 步骤 1 准确描述「删减后的散文」的标准。
- **建议最小修改**：把 `docs/manuals/7.0.0.html:592` 改为与 `plugin/skills/orchestration/runners.md:200`（及 `docs/zh/skills/orchestration/runners.md:200`）一致的「一旦没有新鲜标记覆盖它，回执门就会挡下」；删除 `:707` 中关于 `routing-profile.md` 删减散文的那一句。

---

## 二、建议项（`suggestion`，共 5 组）

### S1 — 同模派发、「架构师」称谓与返回时刻登记处的遗留前提

- `plugin/skills/orchestration/lanes-cursor.md:10` 与 `docs/zh/skills/orchestration/lanes-cursor.md:10` 仍写 `"in a declared orchestrating posture"` 与 `声明的编排姿态下`，`CONTEXT.md:82` 仍写「只用于编排姿态下的准则散文类交付物」。提交 `3049202` 更新后的仓库 `AGENTS.md:48` 已去掉编排姿态前提（`"Whenever the doctrine prose ... is delegated, it goes through same-model dispatch"`），与 `SKILL.md:40`、`lanes-claude-code.md:3, 39` 一致，三处可同步对齐。
- `plugin/skills/orchestration/handoff-lane.md:3`（及 `docs/zh/` 孪生）写 `"What the architect produces"` 与 `架构师产出的是`，`CONTEXT.md:94, 144, 149` 在无姿态也成立的词条中仍写 `架构师`。这偏离了 `CONTEXT.md:129, 135` 对「架构师」仅指编排姿态下主代理职责名的定义及其 `_Avoid_` 规则，建议改为「主代理」。
- `plugin/skills/orchestration/lanes-cursor.md:12`（及 `docs/zh/` 孪生）记录 `Task` 结果返回时刻仍只写 `"in the task artifact"` 与 `记进任务件`，建议比照 `SKILL.md:147, 179` 补充无任务件时记在给用户的回复里（[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 11）。

### S2 — `SessionStart` 钩子说明与文档字符串中的 `"interactive sessions"` 表述

- `plugin/hooks/hooks.json:2` 与 `plugin/hooks/session-start.py:1` 仍写 `"for interactive sessions"` 与 `"into interactive sessions"`，而 `plugin/hooks/session-start.py:11` 实际只检查 `CLAUDE_CODE_ENTRYPOINT` 是否以 `sdk-` 开头。建议与工单 06 第 3 层验收后修订的 `README.md:7, 130` 对齐，改为说明跳过 `CLAUDE_CODE_ENTRYPOINT` 以 `sdk-` 开头的会话。

### S3 — 中文孪生与领域词表细节对齐

- `docs/zh/skills/orchestration/SKILL.md:3` 将英文被动句 `"Use when orchestration or delegation is requested;"` 译为 `在以下情况使用：用户要求编排或委派；`，窄化了上层契约与仓库指令文件两种来源（对比 [ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 6「用户或上层要求编排或委派时」）。
- `docs/zh/skills/orchestration/SKILL.md:89, 173` 引用中文档案小节名时保留了英文 `「Advisor mapping」`，而 `docs/zh/skills/orchestration/routing-profile.md:34` 标题为 `## advisor 映射`（同文件 `:141` 引用的是中文标题 `「会话续用窗口」`）。
- `CONTEXT.md:155, 159` 定义了「阻断项」「建议项」，但 `docs/zh/**`（`SKILL.md:139, 175, 177`、`lane-preamble-report.md:5`、`advisor-*.md:31`）正文只写 `` `blocking` `` 与 `` `suggestion` `` 而未括注中文词条；另有 `docs/zh/skills/orchestration/runners.md:184, 192, 204` 中英文之间缺少空格（`批次 receipt的`、`批次 receipt是`、`批次 receipt与`）。

### S4 — `docs/manuals/7.0.0.html` 其余文字与排版微瑕

- `:388` 将 `"Pick another when the task falls on a specialty the profile declares for it"` 直译成「选另一个」，指代反转，建议改为「选它」。
- `:649` 将型号能力 `segment` 写成「段」（`按段排列`、`段更低`、`同一段`），建议改为 `CONTEXT.md:59` 正典词条「定位」。
- `:737` 表格首列写「文字与代码的两处出入」，同格实际列了三处，建议改为「文字与代码的三处出入」。
- `:214`、`:786` 将技能加载条件简写为「咨询时」与「咨询 `advisor` 时」，建议写明「派插件 `advisor` 时」以匹配 [ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 6、20。
- 细微排版：`:556, 585, 586` 可补一句 `<批次名>` 取清单文件名去掉扩展名（对应 `runners.md:192`）；`:602` 的 `<td>advisor</td>` 补上 `<code>`；`:673` 的 `<h3>Advisor 映射</h3>` 与中文孪生 `## advisor 映射` 对齐大小写或加 `<code>`；`:807` 把整句报错 `"stdin is not valid JSON"` 放进 `<code>`；`:847` 页脚 `工单 01 到 07` 改为 `01 到 08`。

### S5 — 批次调度器防呆、测试覆盖、常见问题段与判断卡字符余量

- `plugin/scripts/run-batch.mjs:103-110`（`validateManifest`）当前未拦截 `wide_checks` 的 `covers` 引用 `isolate: true` 契约；因宽检查在主工作区运行、看不到 `.fable-advisor/worktrees/<id>` 内尚未合并的改动，误配时会针对 `HEAD` 跑出通过结果，可考虑在 `validateManifest` 直接报 `batch_invalid`。
- `issues/05-batch-scheduler.md:66` 已记的建议级测试缺口仍在（运行器退出后不再刷新标记、隔离契约在运行器退出至回执复制期间保留标记、隔离契约不参与 `Files` 相交检查、Windows 控制台真实 `Ctrl+C` 路径）。
- `README.md:124` `"Is this Anthropic's 'advisor tool'?"` 一问可补半句说明 7.0.0 在决策类型门默认调用宿主自带 `advisor` 工具，与 `:107` 呼应。
- `plugin/skills/orchestration/delegation-card.md` 当前 `2,991` 字符（上限 `3,000` 字符，仅余 `9` 字符；展开 `{plugin_root}` 后 `3,032` 字符），后续增补内容前须先删减（[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md) 复盘条件第 6 条）。

---

## 三、工单 03 分歧评估记录

针对 `issues/03-trim-mechanically-enforced-prose.md:88` 记录的宽检查时点分歧，本次评审支持主代理保留的规则：当调度器宽检查覆盖的非隔离契约随后均无返工通过验收时，工作树字节与宽检查运行时的工作树内容完全一致，符合 `SKILL.md:179` 证据在背后代码、依赖、输入与环境未变时持续有效的条件，无须主代理唤醒后重跑相同命令。若需消除字面张力，可在 `SKILL.md:179` 补半句指向 `runners.md:190`。

---

## 四、本轮验证记录

- **已核验通过**：
  - WSL 下全部 13 个 `tests/test_*.py` 测试套件退出码均为 `0`（包括 `test_batch_scheduler.py` 全套离线桩测试与信号中断、`test_gate_list_parity.py` `10/10`、`test_shipped_wording.py` `53/53`、`test_zh_mirror.py` `20/20`、`test_routing_profile_parity.py` `29/29`、`test_route_gate.py` `45/45`、`test_receipt_gate.py` `12/12`、`test_session_start.py` `8/8`）。
  - `plugin/hooks/hooks.json` 的 `SessionStart` 外壳命令管道注入实测通过。
  - `scripts/install-user-level.py --check` 在 `/home/hyy` 与 `/mnt/c/Users/Shy` 均无漂移。
  - `docs/manuals/7.0.0.html` 解析零错误、全部页内锚点与链接有效。
- **未在本轮环境直接复测**：
  - `tests/test_runner_lifecycle_windows.cjs` 与 `tests/test_batch_lifecycle_windows.cjs`（WSL 跨 UNC 调用 `cmd.exe` 阻塞取消）。
  - 工单 07 步骤 3 至 5（推送 `origin`、两侧更新、加载行为对照）与工单 08（仓外全局入口）均待修复并授权发布后执行。

---

## 五、修复计划（2026-12-06，椰椰选定「全部修复」）

椰椰声明「全部在主会话下完成修复」：本轮所有修复由主代理在主会话里直接完成，不派 `worker`，不建工作树。这条声明覆盖 spec 里「`plugin/**` 经 `worker`、准则散文经同模派发」的实施规则。

| 组 | 覆盖 | Files |
|---|---|---|
| C1 | B1；S1 的 `lanes-cursor.md`、`handoff-lane.md`；S3 的 `docs/zh/**` 三处；S5 新校验规则写进 `runners.md`；第三节 `SKILL.md:179` 半句 | `plugin/skills/orchestration/{lane-preamble-report,lanes-cursor,handoff-lane,runners,SKILL}.md` 与 `docs/zh/` 孪生；`docs/zh/agents/advisor-{l,md,h,xh}.md` |
| C2 | B2（含工单 07 记录的同一阻断项）；S2；S5 的 `README.md:124` | `.claude-plugin/marketplace.json`（只改两处 `description`）、`tests/test_shipped_wording.py`、`plugin/hooks/hooks.json`、`plugin/hooks/session-start.py`、`README.md` |
| C3 | B3；S4；说明书补 S5 新校验规则 | `docs/manuals/7.0.0.html` |
| C4 | S5 的 `validateManifest` 新规则与工单 05 记下的三个测试缺口 | `plugin/scripts/run-batch.mjs`、`tests/test_batch_scheduler.py` |
| C5 | S1 的 `CONTEXT.md:82, 94, 144, 149` | `CONTEXT.md` |

- 新校验规则（C1、C3、C4 共用）：清单里某个宽检查的 `covers` 点名了 `isolate: true` 的契约时，批次记为 `batch_invalid`，不启动任何车道；`reason` 含 `covers isolated contract`。理由：宽检查在主工作区运行，看不到隔离契约未合并的改动，会对着 `HEAD` 跑出假通过。现有测试里没有这种清单（已 grep `tests/test_batch_scheduler.py`、`tests/test_batch_lifecycle_windows.cjs`）。
- 不修的两项：Windows 控制台真实 Ctrl+C 路径无法可靠地自动化，记为未覆盖；判断卡余量只剩 9 个字符是提示，不需要改动。
- 宽检查：全部改完后跑一次全量测试（WSL 13 个 `tests/test_*.py`，输出写文件）；Windows 原生 Node 下复跑两个 `.cjs`。C4 改了代码，spec「Batch checks」原记录（`3049202`）失效，结果重记。

## 六、修复结果（2026-12-06，主代理在主会话完成，未提交）

| 项 | 结果 | 改动与核对 |
|---|---|---|
| B1 | 已修 | `lane-preamble-report.md` 与中文孪生第 5 行补上验收形状的裁决映射，措辞与 `advisor-*.md:31` 一致。 |
| B2 | 已修（含工单 07 记录的同一阻断项） | `marketplace.json` 两处 `description` 按 7.0.0 行为改写，型号写 `gpt-6.2-astra`；`test_shipped_wording.py` 把 `marketplace.json` 纳入扫描。改描述之前先跑扩展后的测试，它在旧文本上失败（`GPT-6 Astra`，53/54），改后 54/54。 |
| B3 | 已修 | 说明书 `:592` 改为「一旦没有新鲜标记覆盖它，回执门就会挡下」；`:707` 删去 `routing-profile.md` 那一句。新用例 `case_marker_after_exit` 断言：非 `complete` 契约的 runner 退出后，标记不再出现，回执门以退出码 2 挡下。 |
| S1 | 已修 | `lanes-cursor.md:10` 去掉编排姿态前提，`:12` 补「没有任务件时记在给用户的回复里」；`handoff-lane.md:3` 改「主代理」；以上含中文孪生。`CONTEXT.md:82` 改为「仓库 `AGENTS.md` 指定的那类交付物」，`:94, 144, 149` 改「主代理」。 |
| S2 | 已修 | `hooks.json` 描述与 `session-start.py` 文档字符串改为写明跳过 `CLAUDE_CODE_ENTRYPOINT` 以 `sdk-` 开头的会话。 |
| S3 | 已修 | 中文 `SKILL.md:3` 改「用户或上层要求」；`:89, 173` 改「advisor 映射」；中文 `SKILL.md`、`lane-preamble-report.md`、四个 `advisor-*.md` 首次出现处括注「阻断项」「建议项」；中文 `runners.md` 三处补空格。 |
| S4 | 已修 | 说明书 `:214, :388, :556, :602, :649, :673, :737, :786, :807, :847` 逐条按建议改。 |
| S5 校验 | 已修 | `run-batch.mjs` 的 `validateManifest` 拒绝 `covers` 点名隔离契约的清单（`reason` 含 `covers isolated contract`）；`runners.md` 第 184、190 行、说明书校验一节与第二部分、中文孪生同步写明。用例 `case_invalid("covers_isolated")`；去掉这条校验后该用例失败。 |
| S5 测试缺口 | 部分修 | 新增两个用例：runner 退出后标记不再刷新（`case_marker_after_exit`）；隔离契约不参与 Files 相交检查，且 runner 运行期间主工作区标记仍在（`case_isolated_marker_and_files`）。让隔离契约参与相交检查的变异会被抓到。「runner 退出到回执复制完成」这段窗口只有毫秒级，测试观测不到：把标记改为 runner 退出时就删除的变异，测试仍通过。这段窗口只由代码阅读确认（`run-batch.mjs` `runContract` 与 `finishContract`）。Windows 控制台真实 Ctrl+C 路径无法可靠地自动化，仍未覆盖。 |
| S5 README | 已修 | `README.md` FAQ 第一问补一句：决策类型门的咨询用宿主自带的 `advisor` 工具，验收与跨厂商意见用插件 `advisor`。 |
| S5 判断卡余量 | 不需改动 | 只是提示；判断卡未改，`test_session_start.py` 8/8。 |
| 第三节 | 已修 | `SKILL.md`「Run each check once」末尾补一句指向 `runners.md`「The batch scheduler」，含中文孪生。 |

- 示意图 `outputs/fable-advisor-7-0-0-workflow.html` 第四部分同步了新的 `batch_invalid` 成因（不在仓库跟踪范围内）。
- 跳过的关卡：椰椰声明全部在主会话完成，所以准则散文没有经同模派发，同家族改动也没有做跨厂商第 3 层验收。本轮改动只有主代理自己读过。

## 七、发布前评审：规划核对、残留审计、姿态与精简（2026-12-06，HEAD `43dd313`）

椰椰提出三项规划之外的问题：技能文本里的「姿态」描述不妥；插件文字过多；发布前按 `docs/会话残留审计与清理.md` 审计开发内容。本节只记录。除 `spec.md` 的状态行与全量测试复跑记录之外，没有改动其他文件。

### 1. 规划核对

- 工单 01–06、09 为 `resolved`；工单 07 停在步骤 3（推送），等椰椰授权；工单 08 归椰椰，在发布后做。
- 全量测试复跑：HEAD `43dd313` 上 WSL 13 个 `tests/test_*.py` 退出码都是 0。Windows 两份 `.cjs` 没有重跑。依据：`git diff 65714da..HEAD -- plugin/scripts plugin/hooks tests` 为空，单元 4 之后记录的 Windows 结果仍然有效。
- 加载行为对照仍是 pending，要在发布并完成两侧更新后做。
- 判断卡 2,995 字符，上限 3,000。判断卡以后的任何改动都必须同时删字（ADR 0038 复盘条件 6）。
- 第六节的修复由主代理在主会话完成，没有经同模派发，也没有做跨厂商第 3 层验收。这一残余风险仍在。

### 2. 部署面

| 文件 | 部署位置与加载时机 | 读者 |
|---|---|---|
| `delegation-card.md` | `SessionStart` 钩子注入每个主会话（跳过 `sdk-` 入口） | 主代理 |
| `SKILL.md` | 技能；派发、验收、派插件 `advisor` 时加载，描述常驻技能列表 | 主代理 |
| `routing-profile.md` | 首次分配模型前读；路由门与 runner 解析 | 主代理、代码 |
| `lanes-claude-code.md`、`runners.md`、`lanes-other-hosts.md`、`handoff-lane.md` | 按事件读 | 主代理 |
| `lane-preamble.md`、`lane-preamble-report.md` | runner 前置；claude 车道按路径读 | 车道执行者 |
| `plugin/agents/*.md` | 正文是子代理系统提示词；`description` 进主代理的代理列表；frontmatter 由宿主读 | 子代理、主代理、宿主 |
| `plugin.json`、`marketplace.json` 的描述 | `/plugin` 界面 | 人类用户 |
| 钩子拒绝信息与 stderr | 回到主代理 | 主代理 |
| `plugin/hooks`、`plugin/scripts` 的代码注释 | 随包，但读者是维护者 | 维护者 |
| `README.md` | 仓库首页，不随包 | 人类用户 |
| `docs/manuals/7.0.0.html` | 仓库，不随包；第二部分是变更映射 | 椰椰（变更记录层） |
| `docs/zh/**` | 仓库，不随包 | 椰椰 |
| `AGENTS.md`、`CLAUDE.md` | 本仓库会话自动加载 | 维护本仓库的代理 |
| `CONTEXT.md`、`docs/adr/**`、`.scratch/**` | 仓库 | 维护者，溯源的家 |

### 3. 残留审计

种子词初筛覆盖 `plugin/**` 代码与 md、`docs/zh/**`、`tests/*.py`、说明书；整读覆盖全部运行时 md、`agents/*.md`、两份清单描述、`README.md`、`AGENTS.md`。代码注释与钩子信息没有发现残留。

**判定明确（待执行）。** 每项含 `docs/zh/` 孪生。

| # | 位置 | 原文摘录 | 真实性 | 归属 | 处置 | 类别 |
|---|---|---|---|---|---|---|
| A1 | `agents/advisor-{l,md,h,xh}.md:7` | `readonly: true` | 为 Cursor 加入（ADR 0010），前提随 ADR 0042 消失；Claude Code 不读这个键，路由门只解析 `effort:` | 无读者 | 删除；在 ADR 0042 补一句 | 5 |
| A2 | `runners.md:27` | the runners reject `same-model` | 现在只有一个 runner | 主代理 | 改为单数 | 2 |
| A3 | `runners.md:150` | stays valid for parallel lanes | 相对调度器出现之前的叙事 | 主代理 | 改写为正向的当前用法 | 2 |
| A4 | `runners.md:45`、`README.md:59` | No model switch. The runner never switches models. | 否定 4.0.0 的单跳回退，回退已删 | 主代理、用户 | 改写为正向：会话建立前的失败只试一次并报告，由主代理改道 | 2 |
| A5 | `handoff-lane.md:1` | — user-mediated, no mechanical gate | 真 | 标题限定词，正文第 3、9 行已写 | 删除限定词 | 7 |
| A6 | `handoff-lane.md:9` | 加粗横幅加 This is deliberate: | 真，理由有用 | 「这是有意的」面向会想修它的维护者 | 改写为正向陈述，保留理由与收尾清点 | 6、7 |
| A7 | `lanes-claude-code.md:3` | The frontmatter `effort:` keeps the full word; … | 真 | 主代理不改 agent 文件；ADR 0016 决策 1 已记录 | 删除 | 6 |
| A8 | `lanes-claude-code.md:15` | `/tasks` is not an observation point … | 否定一个从来不是观察点的入口；读者一试就知道，代价为零 | 主代理 | 删除 | 1 |
| A9 | `agents/advisor-h.md:27` | This shape is reached when … not by how many steps … | 真 | `advisor` 不决定自己何时被咨询；`SKILL.md:177` 已承载，另外三个 `advisor` 文件没有这句 | 删除 | 7 |

**待确认（不动）。**

| # | 位置 | 原文摘录 | 问题 |
|---|---|---|---|
| P1 | `README.md:126` | `--since 2026-12-07 --plan .claude-b=Pro` | 示例里是椰椰自己的配置目录与套餐。保留为自用命令，还是改成 `<date>`、`<config-dir>=<plan>` 占位？ |
| P2 | 说明书第一部分「批次清单校验」 | 这条规则由实现车道在工单 05 里加上 | 行为描述里夹了溯源。说明书已定稿；删这半句，还是保留？ |

**判定保留。**
- `runners.md:98` 的 `fallback_reason`（恒为 null）：代码仍输出这个字段，文档准确。代码里的残留字段不属于本次范围，只记录。
- `routing-profile.md:3` 的声明日期：`AGENTS.md` 要求改格时同步改日期。
- `tests/test_batch_scheduler.py:233` 用 `"grok"` 作非法 `runner`：有接口契约（`runner` 只能是 `codex`），说明书的迁移步骤也覆盖 6.7.0 的 grok 清单。
- `tests/test_shipped_wording.py:68` 的松散名正则含 `grok`：守的是规范写法这条用户要求，价值低但无害。
- 说明书第二部分的工单与 ADR 对应：工单 07 步骤 1 的要求，属于变更记录层。
- `SKILL.md:143` 列出的两条不成立的理由、`runners.md:82` 的 `TaskOutput`、`runners.md:205` 不预探登录状态：都阻止有真实代价的动作，理由写在同句。

### 4. 「姿态」

判定：措辞不妥，行为不用改。
1. 7.0.0 的默认状态没有姿态。这个词现在只指一条例外声明，却占着技能描述、标题和独立一节。读者先读到「两种姿态」，后读到实际运行的逐单元判断，主次颠倒。
2. 「实现姿态」就是「这次自己做」这条用户指令。用户指令本来就压过默认，不需要另起概念名。
3. 两份前言用 `**Posture.**` 标注执行者的权限边界，`agents/*.md` 叫它 authority boundary：一个概念两个名字。只读角色的前言也标 Posture，和「对交付物的关系」这个定义对不上。
4. `SKILL.md:22, 33` 的「architect」是第三个名字，指的就是主代理。

方案：退役「姿态」一词，只保留两句声明原话。行为对照如下：

| 位置 | 现文 | 改为 |
|---|---|---|
| `SKILL.md:33` 委派边界 | In a declared orchestrating posture, and only there | Only when "orchestrate throughout" is declared |
| `SKILL.md:40` 无磁盘参照源的文字 | Under a declared orchestrating posture | Under "orchestrate throughout" |
| `SKILL.md:109` R1 收尾修补 | Without a declared orchestrating posture … under that posture … | Unless "orchestrate throughout" is declared … under it … |
| `SKILL.md:141` 建议项归属 | without a declared orchestrating posture, a worker's under it | the main agent's own, or a worker's under "orchestrate throughout" |
| `SKILL.md:36, 167` | with or without a declared posture | 删去这个从句 |
| `SKILL.md:3, 6, 8, 18–29` | 描述、标题、Posture 一节 | 改为「Declarations」一节：两句声明、三个来源、工作流技能与任务件不是声明 |
| 判断卡第 15 行 | Posture comes only from … | 改用声明措辞，同时删字 |
| 两份前言第 1 行 | `**Posture.**` | `**Authority.**`；`tests/test_runner_contract.py:1472-1474` 的断言随之改 |

同步面：`README.md` 5 处、两份清单描述、`docs/zh/` 孪生、`CONTEXT.md` 的姿态词条转 `_Avoid_`、一条 ADR。说明书有 27 行提到姿态；在发布前做，就要重开已定稿的说明书。

### 5. 精简

现状：随包 md 共 113,239 字符，6.7.0 时为 102,738 字符。`SKILL.md` 从 23,351 涨到 30,537（+31%），`runners.md` 从 24,961 涨到 32,845（+32%），而 grok 的内容已经删掉了。派一次 codex 车道，主代理要读判断卡、`SKILL.md`、路由档案和 `runners.md`，约 7.1 万字符。ADR 0030 决策 9 取消了词数预算，所以长度没有测试上限。

方案按椰椰的思路分四层：意图清楚的写成代码，散文只留代码表达不了的判断，再用实证决定剩下的文字。

1. **纯删除，不写新代码。** 删跨文件重复与读者不据以行动的细节：
   - 共用工作目录的规则在 `SKILL.md:153`、`runners.md:11, 115`、`lanes-claude-code.md:25` 重复四处；
   - 「新会话不算升级、失败计数不变」在 `SKILL.md:143, 145`、`runners.md:131` 重复三处；
   - 型号解析顺序在 `lanes-claude-code.md:17` 与路由门规则 2 重复；
   - `runners.md:121-125, 199` 的遥测字段（1,653 字符）由 `README.md` 承载；
   - `runners.md:63-67` 的管道与信号时序（1,638 字符）只需留两条行动；
   - `lanes-claude-code.md:7-17` 的 effort 机制（2,267 字符）已由路由门规则 2、6 守住；
   - 姿态一节并入声明。
2. **先改拒绝信息，再删散文。** 工单 03 因「拒绝信息不说明怎么改」保留了 11 条规则（清单第 1、2、6、7、8、10、11、12、16、27、36 行）。`route-gate.py` 与 `run-codex.mjs` 的拒绝信息写明改法之后，这些规则可以缩成一句。路由门一节（`lanes-claude-code.md:31-47`，4,355 字符）受益最大。
3. **按事件需要的指引交给代码在事件发生时输出。**
   - 回执加 `next_action`，按 `error_class` 给出下一步，`runners.md` 第 4 节的逐类说明随之缩短；
   - spec 与批次清单各出一份 JSON Schema，字段说明以它为准；
   - 新机械检查替代散文规则：runner 用回执的 `lane_finished_at` 检查续用窗口，用 `resumed_from` 链计返工次数；路由门按 `SendMessage` 目标最后一条记录的时间检查窗口；Bash 的 `PreToolUse` 检查拒绝包住 runner 的轮询循环。
4. **实证决定剩下的判断类文字。** 委派默认、交付契约、验收三层、阻断定义和升级梯写不成代码。明确的项直接删。拿不准的段落先用 6.x 现有记录统计被触发的次数，很少触发的移进按事件读取的文件，例如竞速两份填充、交接车道、超窗例外。7.0.0 发布后，ADR 0041 的台账与复盘脚本给出遵守率数据，作为下一轮删减的依据。

量级是估计，没有逐句核对：只做第 1、2 层，`SKILL.md` 约降 15–20%，`runners.md` 约降 30–40%，`lanes-claude-code.md` 约降 40%。第 3 层还能再降多少，取决于做几条检查。

主代理当时建议的顺序（已被第 6 小节椰椰的决定取代）：发布前只做 A1–A9 与 P1、P2 的答复。姿态与精简合成一个新任务，7.0.0 发布后开工，记 ADR，在下一个版本发布。理由有三条：两件事改同一批段落；第 2、3 层要改代码，不宜加进已定稿、已两轮评审的 7.0.0；两件事都不改 7.0.0 的行为。代价是 7.0.0 带着姿态措辞发布。工单 08 的全局入口按 ADR 0038 决策 18 的建议行写，那一行不含「姿态」，不受影响。

### 6. 椰椰的决定（2026-12-06）

1. 时机：姿态退役与四层精简全部在 7.0.0 发布前做。
2. 执行方式：A1–A9 经同模派发，与 spec「计划」的规则一致。
3. P1：`README.md:126` 改成占位符 `--since <date> --plan <config-dir>=<plan>`。
4. P2：删去说明书里那半句溯源，但这一轮不改 HTML 说明书，椰椰之后重写说明书。因此工单 07 步骤 1 重新打开；说明书重写之前不推送，以免说明书与插件不一致。
5. 本地提交：授权在本地 `main` 上提交新工单 Files 列出的路径与协调件；主工作区里与本任务无关的改动不提交。推送仍需椰椰当次授权。
6. 第 3 层范围：**待定**（见第 7 小节第 1 条）。
7. 本轮只写评审记录：ADR、工单与派发都等椰椰的下一步指示。

### 7. 决策门咨询（顾问工具，2026-12-06）

推翻原定的发布计划，新增回执字段与机械检查，属于决策类型门。顾问工具的意见如下，其中第 1 条待椰椰定案。

1. **第 3 层收窄（待定）。**
   - 保留：回执加 `reason` 与 `next_action`；拒绝信息写明改法，覆盖工单 03 保留的 11 行。现状缺口：`spec_invalid` 的原因只写进 stderr，不进回执（`run-codex.mjs:937, 960, 971`）。
   - 有条件保留：runner 检查续用窗口。窗口值取自路由档案「Session reuse windows」，`routing-profile.mjs` 目前不解析这一段。回执可能缺失（`--cwd` 在工作树里、7 天清理），所以拒绝信息要同时写出两种改法：开新会话，或者设例外键。
   - 返工次数计数是一条新规则，因为现行散文没写哪些运行算一次尝试。ADR 要写明定义，并逐种情形测试。主代理的草案：同一会话里的回执，扣除 `idle_timeout`、`timeout`、`interrupted` 之后的数目，算作尝试次数，上限 3。依据：时钟中断后的续跑与运行中纠偏，在现行规则里都不算返工。
   - Bash 轮询拦截风险最高，因为本仓库的维护命令里就有 `grep … run-codex.mjs | while read`。只有一个条件下才上：在同一条命令里以 `node` 调用 `run-codex.mjs` 或 `run-batch.mjs`，同时含循环或轮询关键词，才拦截；而且用本机历史 Bash 命令回放，误拦为零。拿不到这个证据，就放弃。
   - 推迟：`SendMessage` 的续用窗口检查，因为要在消息里新设一种例外写法。
   - 去掉：JSON Schema，因为 runner 不按它校验，会成为第二份事实来源。
2. **按工单 03 的口径重分 D1。** `lanes-claude-code.md:7-17` 这类以「路由门守着」为理由的删除，正是工单 03 因拒绝信息不说明改法而保留的行，要等拒绝信息改好（C1）之后，移到 D2 再删。D1 只做真重复、读者不据以行动的细节、姿态退役、A1–A9、`README.md` 与两份清单描述。D1 的 Verification 加 `test_gate_list_parity.py` 与 `test_session_start.py`。判断卡每个会话都加载，是最值得删字的地方。
3. **提交授权在关键路径上。** runner 车道要从含 D1 的提交建工作树（已由第 6 小节第 5 条解决）。
4. **说明书。** 第 6 小节第 4 条已处理。
5. **第 4 层的两道防护。** 统计之前先定「很少触发」的阈值，并写明理由。移走的每一段，都在 `SKILL.md` 留一行指针，写明触发事件与文件名，否则移走就等于删除。记录里有客户项目的路径与提示词，写进 `.scratch` 的统计结果一律脱敏。

### 8. 执行计划草案（第 3 层定案后开工）

1. 主代理写 ADR 0043（姿态退役、代码优先于散文的删减口径、回执新字段、续用窗口与返工计数规则），同步 `CONTEXT.md` 与 `AGENTS.md`，并把第 7 小节记为该 ADR 的决策门核对。工单写进本目录（工单 10 起），先写计划再派发。
2. D1，同模派发：姿态退役、第 1 层删除、A1–A9、`README.md` 与两份清单描述，含 `docs/zh/` 孪生。验收后提交。
3. C1，`codex` 车道，在从该提交建的工作树里做：`route-gate.py`、`run-codex.mjs`、`run-batch.mjs` 的拒绝信息，回执的 `reason` 与 `next_action`，续用窗口与返工计数，以及测试。如果保留 Bash 拦截，它作为另一份契约并行。主代理同时做 E1，即第 4 层统计。
4. D2，同模派发：依赖 C1 与 E1 的散文删除，以及很少触发段落的迁移与指针。
5. 批次检查：WSL 全量测试，加 Windows 两份 `.cjs`。`run-codex.mjs` 改了，所以 Windows 必须重跑。
6. 第 3 层跨厂商验收，最多两轮：Claude `advisor` 审 GPT 写的代码，GPT `advisor`（报告模式）审 Claude 写的散文。
7. 椰椰重写说明书之后，才进入工单 07 的推送、两侧更新与加载行为对照。

---

## 八、跨厂商独立发布前评审与残留审计记录（Gemini 4 Carbon High，2026-12-06，HEAD `43dd313`）

### 1. 评审元数据与规划核对结论

- **评审范围与依据**：评审模型为跨厂商只读评审（Gemini 4 Carbon High），范围为 `76e64b5..43dd313`，上游依据为 [spec.md](spec.md)、`ADR 0038` 至 `ADR 0042`、`issues/01` 至 `09`、[drop-grok-cursor 工单 01](../../refactor/261206-drop-grok-and-cursor/issues/01-drop-grok-cursor-prune-window.md) 及 [会话残留审计与清理](../../../docs/会话残留审计与清理.md)。本节仅记录独立评审结论，未修改任何交付物。
- **已核实达标项**：
  - 工单 01 至 06、09 及 `drop-grok-cursor` 工单 01 已合入本地 `main`；`plugin/.claude-plugin/plugin.json:3` 与 `.claude-plugin/marketplace.json:13` 的 `version` 字段均为 `7.0.0`，工单 07 的推送与双侧更新按要求等待椰椰当次授权。
  - 本地 WSL 下全部 13 个 `tests/test_*.py` 复跑退出码均为 `0`，涵盖 `test_zh_mirror.py`（19/19）、`test_shipped_wording.py`（54/54）、`test_gate_list_parity.py`（10/10）、`test_routing_profile_parity.py`（20/20）、`test_route_gate.py`（45/45）、`test_receipt_gate.py`（12/12）、`test_session_start.py`（12/12）、`test_runner_contract.py`（24/24）、`test_telemetry.py`（9/9）、`test_flag.py`（8/8）、`test_audit_telemetry.py`（9/9），以及 `test_batch_scheduler.py` 与 `test_runner_lifecycle.py`；两份 `.cjs` 测试需原生 Windows 环境下运行，本轮 WSL 环境未重跑。
- **规划与契约核对检出的 6 项缺口（补充第七节未覆盖项）**：
  - **G1 — 仓外全局入口工单与版本说明书遗漏决策 19 与决策 20**：`issues/08-global-entry.md:13`、`docs/adr/0038-per-unit-delegation-judgment.md:75` 与 `docs/manuals/7.0.0.html:912` 仍写「咨询 `advisor` 时加载技能」，且漏写「`mainstay` 档 `explorer` 除外」。该写法与 `delegation-card.md:29-31` 及 `SKILL.md:3` 冲突，照此写入全局指令会继续在调用宿主自带 `advisor` 工具或直派主力档 `explorer` 时触发技能空载。
  - **G2 — 报告模式文档与路由档案校验冲突**：`plugin/scripts/run-codex.mjs:156` 在 `mode` 为 `"report"` 时允许 `role` 取 `"explorer"` 或 `"advisor"`，但路由档案 `explorer` 行已无任何 GPT 候选，`run-codex.mjs:967` 经 `validateRoute` 会把所有 `explorer` 契约规格拒绝为 `spec_invalid`；而 `plugin/skills/orchestration/runners.md:135`、`docs/zh/skills/orchestration/runners.md:135` 与 `README.md:60` 仍写报告模式可将 `explorer` 派往 GPT 家族。
  - **G3 — 两套路由档案解析器锚定不同章节标题**：`plugin/hooks/route-gate.py:107` 的 `parse_routing_profile` 查找 `## Claude Code candidates`，而 `plugin/scripts/routing-profile.mjs:50` 的 `parseRoutingProfile` 查找 `## Tiers and choosing inside a cell`，重排路由档案章节顺序会导致两套解析器分叉。
  - **G4 — 回执门提示命令存在反引号与括号错位及未展开占位符**：`plugin/hooks/receipt-gate.py:78` 输出 `` (`node <plugin-root>/scripts/run-codex.mjs`) --spec .fable-advisor/pending/<file> --cwd <repo> ``，右反引号与右括号提前闭合在脚本路径末尾，使 `--spec` 与 `--cwd` 落在括号外，且未用脚本自身已知的插件根目录展开 `<plugin-root>`。
  - **G5 — 被修订决策记录缺反向指针，协调文档存在断链与陈旧陈述**：`ADR 0042` 修订了 `ADR 0033` 的宿主分类并改写了 `ADR 0030` 决策 8 的 `codex` 续用窗口，但 `docs/adr/0033-host-classes-and-runners-split.md:3` 与 `docs/adr/0030-global-plan-route-gate-reuse-window.md:3` 的状态行均漏补反向指针；`docs/agents/domain.md:20` 的 `[ADR 0023](0023-routing-profile-in-plugin.md)` 少退一级目录导致断链（应指向 `../adr/0023-routing-profile-in-plugin.md`）；`docs/agents/issue-tracker.md:16` 仍写 `"no runner records it"`，未反映 `run-batch.mjs` 的批次回执与台账记录。
  - **G6 — 判断卡字符余量逼近上限**：`plugin/skills/orchestration/delegation-card.md` 当前 `2,995` 字符（上限 `3,000` 字符，仅余 `5` 字符），任何增改须先删字。

### 2. 「姿态」概念诊断与降级方案

- **现状问题**：7.0.0 默认按工作单元判断谁来做，主代理默认不处于任何姿态，但 `SKILL.md:3, 6, 8, 18-39, 109, 141, 167`、`delegation-card.md:15`、`README.md:15, 35, 79, 92, 100`、`plugin/.claude-plugin/plugin.json:4, 17` 与 `.claude-plugin/marketplace.json:4, 15` 仍把「姿态」与「架构师」保留在技能描述、一级标题、独立章节及十余处条件分支里。两份执行侧前言 `lane-preamble.md:1` 与 `lane-preamble-report.md:1` 以 `**Posture.**`（中文 `**姿态。**`）命名执行者的角色权限边界，且 `tests/test_runner_contract.py:1472-1474` 的 `case_real_preamble_files` 硬编码断言两份前言必须以 `**Posture.**` 开头。
- **建议方案**：撤销「姿态」与「架构师」的一级概念地位，删去独立 `## Posture` 章节与 `plugin.json:17` 的 `"architect"` 关键词；将该节并入委派边界节并改称覆盖声明（`Declarations`），直接规定「全程编排」（全部交付物经 `worker` 修改，启用产物类别边界）与「这次自己做」（主代理直接改交付物，压过委派默认）两条指令的效果；两份执行侧前言首段标题改为权限或职责类标题（如 `**Authority.**` 或 `**Role.**`），并同步更新 `tests/test_runner_contract.py:1472-1474` 与中文镜像。

### 3. 插件体量账本与「代码替代文本 + 实证留存」四层精简方案

- **当前体量账本**：
  - `plugin/skills/orchestration/*.md`（9 份文件）：共 `91,254` 字符、`14,312` 词（其中 `runners.md` `32,845` 字符、`SKILL.md` `30,537` 字符、`lanes-claude-code.md` `10,497` 字符、`routing-profile.md` `4,992` 字符、`lanes-other-hosts.md` `3,563` 字符、`delegation-card.md` `2,995` 字符、`handoff-lane.md` `2,186` 字符、`lane-preamble.md` `2,040` 字符、`lane-preamble-report.md` `1,599` 字符）。
  - `plugin/agents/*.md`（10 份文件）：共 `21,985` 字符、`3,553` 词（10 条 `description` 行共 `2,745` 字符常驻主会话）。
  - `plugin/**/*.md` 合计：`113,239` 字符、`17,865` 词。双车道 Claude Code 主会话最高累计加载 `81,866` 字符（判断卡 + `SKILL.md` + `routing-profile.md` + `lanes-claude-code.md` + `runners.md`）。
- **四层精简路径（与第七节第 5–8 小节相互补充）**：
  1. **第一层（删内部实现叙述与跨文件复写，不改代码逻辑，预计减 `13,000` 至 `16,000` 字符）**：删除 `runners.md:121-126, 199` 的台账字段说明（共 `1,656` 字符，主代理从不读写台账）；精简 `runners.md:63-70, 195-200` 信号宽限期、两秒管道排空、`Windows` 进程树终止时限及调度器标记移交状态机（其中 `63-70` 占 `2,263` 字符，仅保留主代理需执行的 `kill <pid>` 等动作）；精简 `lanes-claude-code.md:31-47` 的路由门八条细则（`4,356` 字符）；合并共用工作区四条件三处复写（`SKILL.md:153`、`lanes-claude-code.md:25`、`runners.md:11, 115`）与 `blocking` / `suggestion` 裁决映射六处复写（四份 `advisor-*.md:31` 已指向 `lane-preamble-report.md:5`）。
  2. **第二层（补齐钩子与运行器即时修复提示，预计再减约 `4,000` 字符）**：在 `route-gate.py:190-200` 等拒绝消息中直接给出标准路由行模板与单拨盘修法，覆盖工单 03 因「拒绝信息不说明怎么改」而保留的 11 条解释散文；在 `run-codex.mjs` 回执中补充失败原因与按 `error_class` 生成的下一步动作提示，压缩 `runners.md:92-116`（`6,015` 字符）的排障列表。
  3. **第三层（把散文自律规则转化为可执行代码与钩子，预计减 `5,000` 至 `7,000` 字符）**：`run-codex.mjs` 对携带 `resume_session_id` 的契约校验前序回执 `lane_finished_at` 续用窗口与 `resumed_from` 链返工上限；`route-gate.py` 校验 `SendMessage` 时顺带核对子代理最后一条记录时间戳；`run-codex.mjs` 的 `normalizeSpec` 校验 `title` 长度与标点约束（替代 `runners.md:37`）；`PreToolUse` 钩子拦截用轮询循环包装运行器的 `Bash` 命令与已弃用的 `TaskOutput`（替代 `runners.md:82-83`）；利用 `SubagentStart` 钩子自动注入角色前言，免去派发时手写第 2 行路径并消除 6 份代理文件的 `<plugin-root>` 占位符。
  4. **第四层（实证淘汰与上下文预算门禁）**：仅保留无法写成代码的五块核心判断（委派默认与立源判据、五部交付契约与同类搜索、首轮选档、三层验收与阻断定义、升级梯归因，合计约 `12,000` 至 `15,000` 字符）；恢复按主会话实际加载路径计数的字符预算测试，并依托 `telemetry.jsonl`、`flags.jsonl` 与 `scripts/audit-telemetry.py` 观测低频段落移出或删除后的违规率变化。

### 4. 按会话残留与归属层规范的逐项审计表（补充第七节未覆盖条目）

下表涵盖本轮按 [会话残留审计与清理](../../../docs/会话残留审计与清理.md) 逐项检出的全部 15 项（其中与第七节 A1–A9 重合的项已注明，其余为新检出或细化条目；`plugin/**/*.md` 项均含 `docs/zh/` 同相对路径中文镜像）。

| 编号 | 位置 | 原文摘录 | 真实性轴 | 归属层轴 | 建议处置 | 类别 |
|---|---|---|---|---|---|---|
| R1 | `SKILL.md:163`、`7.0.0.html:500` | `two fills from families other than the main agent's buy a *third* perspective` | 过期：移除 `grok` 后插件只剩 `Claude` 与 `GPT` 两个家族，主代理之外只有一个家族 | 部署给主代理，指引了不存在的三家族组合 | 改写为正向描述：配对 `claude` 与 `codex` 两种填充可获得跨家族第二视角 | 类别 5 |
| R2 | `runners.md:135`、`README.md:60` | `Report mode dispatches the read-only roles — an explorer or an advisor — to the GPT family` | 过期：路由档案 `explorer` 行已无 `GPT` 候选，派 `explorer` 必报 `spec_invalid` | 部署给主代理与人类用户，会诱发必败调用 | 改写为报告模式在当前路由档案下服务 `advisor`（另核对 `run-codex.mjs:156`） | 类别 5 |
| R3 | `runners.md:73, 117, 144` | `### Waiting through Bash (Claude Code only)`、`### The receipt gate (Claude Code only)`、`In Claude Code, the receipt gate applies` | 过期：当年因 `Cursor` 共读本文件而设；移除 `Cursor` 后其他宿主禁用运行器，仅 `Claude Code` 读者使用 | 标题括号限定词与句首条件已无区分对象 | 删除括号限定词与句首条件 | 类别 5、7 |
| R4 | `SKILL.md:74`、`runners.md:1, 27, 49` | `Runners prepend`、`# The runners — ...`、`the runners reject same-model`、`the runners live two levels up`（对应第七节 A2） | 过期：删除 `run-grok.mjs` 后只剩单数 `codex` 运行器与批次调度器 | 部署给主代理，残留双运行器复数说法 | 改写为单数（批次调度器在 `runners.md:1` 另行命名） | 类别 2、5 |
| R5 | `SKILL.md:169`、`advisor-h.md:27` | `never by step count`、`not by how many steps the deliverable took`（对应第七节 A9） | 历史真实（`ADR 0015` 退役旧门禁「多步交付完成前」），但对现行读者无独立成立理由 | 孤立历史否定；`advisor-h.md` 更不负责决定自己何时被咨询 | 删除该否定半句 | 类别 2、7 |
| R6 | `runners.md:45, 98`、`README.md:59`、`run-codex.mjs:735, 771` | `**No model switch.** The runner never switches models.`、`fallback_reason (always null)`（对应第七节 A4） | 历史真实（`ADR 0021` 删除 v5 自动回退逻辑），当前代码无任何回退分支 | 散文向新读者否定已删旧特性；回执恒空字段属接口兼容性待确认项 | 散文改写为正向描述（会话建立前失败试一次并报告，由主代理改道）；`fallback_reason` 暂保留并待确认 | 类别 2 |
| R7 | `explorer-{md,h,xh}.md:10`、`worker-{md,h,xh}.md:9` | `` `<plugin-root>/skills/orchestration/lane-preamble-report.md` ``（及 `lane-preamble.md`） | 真实意图，但宿主加载代理文件时不替换 `<plugin-root>` 占位符 | 部署给子代理，派发漏传绝对路径时字面路径无法解析 | 改写为提示子代理读取派发提示中提供的绝对路径，或由 `SubagentStart` 钩子注入 | 类别 6 |
| R8 | `receipt-gate.py:11, 78` | `it is not the primary check.`；`` (`node <plugin-root>/scripts/run-codex.mjs`) --spec `` | 真实，但第 11 行与未点名对象比较；第 78 行反引号与括号提前闭合在脚本路径末尾且含未解析的 `<plugin-root>` | 第 78 行直接输出给主代理，复制执行报语法错且路径不可解析 | 删除第 11 行后半句；第 78 行由脚本算出真实插件根目录并把完整命令放进代码块 | 类别 2、6 |
| R9 | `runners.md:121-126, 199` | `### The telemetry record` 及批次调度器 `**Telemetry.**` 全段 | 真实（`ADR 0041`） | 放错层：台账仅供事后复盘脚本使用，`README.md`、`ADR 0041` 与说明书已承载，主代理无需加载 | 直接删除（若需确认写入时机，归仓库文档） | 类别 6 |
| R10 | `SKILL.md:10, 31, 76, 143, 145`、`handoff-lane.md:1`、`lanes-other-hosts.md:1`、`runners.md:203`、`agents/*.md`、`docs/zh/skills/orchestration/handoff-lane.md:3` | 标题含限定副标题；`SKILL.md:143` 与 `:145` 重复 `fresh session is not a raise, and failure counts stay unchanged`；10 份代理文件标题下重述 `**Effort ...**`；中文 `handoff-lane.md:3` 缺空格 `harness并`（含第七节 A5） | 规则真实 | 标题夹带口号或过期限定，相邻段落原样重述同一句规则 | 标题仅留章节名；删除重复句；补全中文空格 | 类别 7 |
| R11 | `7.0.0.html:281-288, 567, 596, 648, 694, 705-723, 802-804` | 第一部分出现 `最后一条是 7.0.0 新增的`、`这条规则由实现车道在工单 05 里加上`（第七节 P2）、`7.0.0 新增一条`、`（7.0.0 新增）`、第 16 节罗列 `D1` 至 `D15` 删减编号、探针过程与实施期测试波动 | 真实开发记录 | 放错层：说明书第一部分面向当前版本行为读者，版本变更对照与工单溯源归第二部分或工单文件 | 重写说明书时将版本差异与删减溯源移入第二部分，删除工单过程注记 | 类别 2、6 |
| R12 | `advisor-{l,md,h,xh}.md:7` | `readonly: true`（对应第七节 A1） | 过期：`ADR 0010` 专为 `Cursor` 引入且当年实测无效，`ADR 0042` 已移除 `Cursor` 支持 | `Claude Code` 忽略未知键，由 `tools` 白名单保证只读 | 删除该键（同步在 `ADR 0042` 补充说明） | 类别 5 |
| R13 | `plugin/.claude-plugin/plugin.json:17` | `"architect"`（位于 `keywords`） | 过期：4.x 架构师模式遗留词，`CONTEXT.md` 规定主代理不等同于架构师 | 插件市场检索元数据 | 待确认后删除 | 类别 2、5 |
| R14 | `routing-profile.md:3` | `This user routing profile was declared on 2026-12-06.` | 真实，`AGENTS.md` 明确要求声明日期随改格更新 | 项目规范显式要求的声明元数据 | 保留 | 合规保留 |
| R15 | `tests/test_runner_contract.py:419, 589, 1426, 1427` | `:419, 589, 1426` 断言已退役提示句、旧型号与 `[fable-advisor]` 不出现；`:1427` 断言 `# Scout` 不在首行 | 前三处对应真实契约演进；`:1427` 紧跟 `:1424` 精确全等断言之后完全冗余 | 仓库测试层 | 前三处保留；`:1427` 可顺手删除 | `:1427` 属类别 3、7 |

---

## 九、合并定案与实施总清单（2026-12-06 椰椰确认，供主会话开工）

本节综合第七节（Claude 草案）与第八节（Gemini 4 Carbon High 复核）中已验证成立的条目，替代第七节中与本节冲突的局部草案，作为主会话启动实施与后续跨厂商验收的唯一对账基准。

### 1. 效力边界与授权沿用

- **覆盖范围**：本节整体覆盖第七节第 6 项第 2 条（全员同模派发）、第 6 条（第三层机制待拍板）以及第七节第 7–8 节中与之冲突的描述；主会话直接按本节第 2–4 小节执行。
- **沿用椰椰在第七节第 6 项中已确认的其余授权**：
  - 发布时机：上述清理与精简全部在 `7.0.0` 正式发版前完成。
  - 首屏目录示例：`README.md:126` 占位路径示例暂保留不动，待确认后处理或连同发布前校验一并收口。
  - 版本说明书：`docs/manuals/7.0.0.html` 本轮先不动，待全部修改、测试与跨厂商验收完成后，另起小工单在主工作树重写发布。
  - 本地提交授权：已授权直接在本地 `main` 分支按「立源先提交，再从新基线派发任务」推进新工单、协调文档及实施提交；推送至远端仍须在全部通过且发版前由椰椰单独确认。

### 2. 已拍板的技术决策（写入 ADR 0043）

#### （1）文本派发分工（按 ADR 0040 执行，替代全员同模）

- 主代理拥有本会话全局设计与裁决，负责亲自撰写所有无磁盘独立参照源的英文权威原文（立源型文字，包括 `SKILL.md`、`delegation-card.md`、`lanes-claude-code.md`、`lane-preamble*.md`、代理定义文档及相关测试对齐，本次分工为 `who=self`），不得按第七节第 6 项第 2 条反向硬派同模工单。
- 上述英文正文提交落盘形成磁盘参照源后，对应的 `docs/zh/**` 中文镜像与 `README.md` 同步属于一比一有源衍生改写，按 `AGENTS.md` 规范从最新提交基线以同模派发方式交给 `worker` 完成。

#### （2）「姿态」概念降级与边界重命名

- 从面向主代理的插件运行时用语与规则体系中整体退役「姿态」（`posture`、`orchestrating posture`、`implementing posture`）以及 4.x 遗留词 `architect`；在 [CONTEXT.md](../../../CONTEXT.md) 的禁用词表（`_Avoid_`）中正式登记退役，[plugin/.claude-plugin/plugin.json](../../../plugin/.claude-plugin/plugin.json) 第 17 行同步移除 `"architect"` 关键词。
- 保留用户会话级显式声明语 `"orchestrate throughout"` 与 `"do it yourself this time"`，但在 [SKILL.md](../../../plugin/skills/orchestration/SKILL.md) 中把原 `## Posture` 节降级为「用户显式声明边界」（`Declarations`），仅界定两条声明各自触发何种委托约束，不再把默认逐单元判断描述为“无姿态”。
- 将 `lane-preamble.md:1` 与 `lane-preamble-report.md:1` 的首行段落头由 `**Posture.**`（中文镜像 `**姿态。**`）改为 `**Authority.**`（中文镜像 `**授权边界。**`），并同步更新 `tests/test_runner_contract.py:1472-1474` 的契约断言。

#### （3）第三层机制化边界（C1-1 至 C1-6 采纳，其余 5 项否决并记入 ADR 0043）

1. **C1-1 可执行拒绝原因增强**：补强 [route-gate.py](../../../plugin/hooks/route-gate.py)、[run-codex.mjs](../../../plugin/scripts/run-codex.mjs)、[routing-profile.mjs](../../../plugin/scripts/routing-profile.mjs) 与 [run-batch.mjs](../../../plugin/scripts/run-batch.mjs) 的拒绝或校验失败提示，使失败返回直接携带可执行的下一步修正方案，覆盖并机制化工单 03 原定保留在 `lanes-claude-code.md:7-17` 与 `:31-47` 中的 11 条静态规则，为 D2 阶段继续压缩该文档提供实证前提。
2. **C1-2 调度回执增加诊断与下一步字段**：在 [run-codex.mjs](../../../plugin/scripts/run-codex.mjs) 的 `buildReceipt` 中为调度回执（`receipt`）统一增加 `reason` 与 `next_action` 字段；当运行状态为 `complete` 时，`next_action` 置为 `null`；当出现 `spec_invalid`、执行失败、超时或部分完成时，给出对应原因与明确处置动作。
3. **C1-3 会话复用时间窗机制校验**：[routing-profile.mjs](../../../plugin/scripts/routing-profile.mjs) 新增对路由档案中 `## Session reuse windows` 节（`- codex lane:` 条目，现值为 `20` 分钟）的解析；当 [run-codex.mjs](../../../plugin/scripts/run-codex.mjs) 收到 `codex_session_id` 时，扫描 `<cwd>/.fable-advisor/receipts/*.json` 中对应会话最新一条回执的 `lane_finished_at`，若未找到对应回执或距今超过配置窗口，且任务规格未提供非空的 `allow_stale_reuse_reason`，则按 `spec_invalid` 拒绝并同时提示「改用 `fork` 或新开会话」以及「补填 `allow_stale_reuse_reason`」两种处理方式；`allow_stale_reuse_reason` 同步加入 `SPEC_KEYS` 并写入生成回执。
4. **C1-4 路由档案分节标题锚点对齐**：将 `routing-profile.mjs:50` 的分节匹配锚点从模糊前缀对齐为精确标题 `"## Claude Code candidates"`，与 [route-gate.py](../../../plugin/hooks/route-gate.py) 第 107 行及 `tests/test_session_start.py:199` 保持一致，避免单边改写引发隐性错配。
5. **C1-5 报告模式允许角色收紧**：将 `run-codex.mjs:156` 中报告模式（`report`）允许的角色列表从 `["explorer", "advisor"]` 收紧为 `["advisor"]`，使探索任务无法借报告模式绕开正常派发约束。
6. **C1-6 回执检查钩子文本与路径修正**：修正 `receipt-gate.py:78-79` 的反引号与右括号错位并展开 `<plugin-root>` 为实际可执行路径；同时删除 `:11` 模块注释中的 `"; it is not the primary check"` 等历史对比措辞。
7. **明确否决的 5 项设计（写入 `ADR 0043` 备查，避免后续反复试探）**：
   - 不在 `run-codex.mjs` 内按 `codex_session_id` 计数强制拦截“第 2 次返工必须切换型号或车道”：因为前置校验失败生成的 `spec_invalid` 回执在 CLI 启动前已携带 `codex_session_id`（见 `run-codex.mjs:954`），且同一新工单合法复用温热会话时也会共用同一会话编号，单纯计数会导致误杀。
   - 不新增针对 `Bash` 轮询模式的 `PreToolUse` 拦截钩子。
   - 不把任务规格外置为独立 JSON 结构模式校验文件。
   - 不在内置 `SendMessage` 通道上重复实现时间窗校验。
   - 不从调度回执中移除 `fallback_reason: null` 固定键（测试明确要求 `null` 键常驻以便结构对齐）。

### 3. 合并后的全部清理与删减清单（供 D1 与协调件逐项勾选对账）

#### （1）插件交付物与测试层清理（D1 批次，须完成英文定稿后再同步镜像）

| 序号 | 来源编号 | 目标位置 | 处置内容 | 核对要点 |
|---|---|---|---|---|
| 1 | A1 / R12 | `plugin/agents/advisor-{l,md,h,xh}.md:7` | 删除 `readonly: true` 前置元数据键 | `Claude Code` 忽略该未知键，只读由 `tools` 白名单保障；同步在 `ADR 0042` 补记 |
| 2 | A2 / R4 | `plugin/agents/advisor-{l,md,h,xh}.md:17` | 删除末尾「`No prose outside those headings.`」重复尾句 | 第 13 行已硬性限定四个固定标题格式 |
| 3 | A3 | `plugin/hooks/receipt-gate.py:11` | 删除 `"; it is not the primary check"` | 同步纳入 C1-6 修复路径与格式问题 |
| 4 | A4 / R11 | `plugin/hooks/route-gate.py:553, 560` | 调整并简化两条拒绝消息表述 | 按运行态规范改为直接说明原因与可执行替代路径 |
| 5 | A5 / R8 | `plugin/skills/orchestration/SKILL.md:4, 98, 129, 130` | 清理冗余与历史残留描述（含第 4 行与第 129–130 行「`never edit files…`」等） | 合并进「姿态降级为声明边界」一次性重写 |
| 6 | A6 / R7 | `plugin/skills/orchestration/delegation-card.md:45` | 删减重复及含「`posture`」的句子 | 与姿态退役同步定稿，重新核验 3,000 字符上限 |
| 7 | A7 / R9 | `plugin/skills/orchestration/references/lane-preamble.md:10` 及 `lane-preamble-report.md:1, 10` | 删除第 10 行重复的独立报告约束与过长提示；首行改为 `**Authority.**` | 第 4 行与结构约束已覆盖；同步更新中文镜像与契约测试 |
| 8 | A8 | `plugin/skills/orchestration/references/lanes-claude-code.md:31-35` | 精简与钩子提示重复的四项核对文字 | 保留钩子未机械拦截前的必要补充说明，其余在 D2 按 C1-1 实证再裁 |
| 9 | A9 | `plugin/skills/orchestration/references/lanes-codex-handoff.md:64-65, 114-119` | 删除两处与正文中段规则完全重复的摘要段落 | 不改变任何协议字段或调度顺序 |
| 10 | P1 | `plugin/skills/orchestration/SKILL.md` 及 `delegation-card.md` 等 | 全面执行姿态退役与声明边界重写 | 涵盖 `posture` / `orchestrating posture` / `implementing posture` 全量清除 |
| 11 | R1 | `plugin/.claude-plugin/plugin.json:5` | 核对并改写描述中易引发“无姿态”歧义的 `"posture-free"` 用词 | 同步更新 `README.md` 若有对应表述 |
| 12 | R2 | `plugin/skills/orchestration/routing-profile.md:7` | 删除首句中“按默认方案覆盖了旧表”式过渡性自注 | 中文镜像 `docs/zh/skills/orchestration/routing-profile.md` 同步删除 |
| 13 | R3 | `plugin/skills/orchestration/routing-profile.md:62` | 删除 `"Two rules come from the 2026-12-03 review:"` 历史日期引语，改为规则正文直述 | 仅保留当前读者需执行的规则内容，历史出处保留在 ADR 中 |
| 14 | R5 / R6 | `plugin/skills/orchestration/SKILL.md:79, 98` 等 | 将两处“从第 1 行重述前文”的交叉指代句改为独立直述或删除 | 防止读者跳转或依赖行号提示 |
| 15 | R10 | `plugin/scripts/run-codex.mjs:238` 等处 | 排查并删除实现注释中仅解释「旧版本为什么这么写」或对照退役路径的多余说明 | 仅保留当前代码为什么成立的必要注释 |
| 16 | R13 | `plugin/.claude-plugin/plugin.json:17` | 从 `keywords` 数组中删除 `"architect"` | 已核对确认为 4.x 架构师模式残留词 |
| 17 | R15 | `tests/test_runner_contract.py:419, 589, 1426, 1427, 1472-1474` | 删除 `:1427` 冗余断言；更新 `:1472-1474` 为 `**Authority.**` | `:419, 589, 1426` 三处真实契约演化断言予以保留 |
| 18 | 第八节 第一层去重 | 参照第八节第一层盘点范围 | 在不削弱约束的前提下，清理与 [delegation-card.md](../../../plugin/skills/orchestration/delegation-card.md) 或钩子错误提示完全重合的重复段落（如多处重复罗列的门禁列表与调度参数说明） | 目标在 D1 阶段先安全腾出可读带宽，避免 D1 与 D2 重复改同一份文件 |

#### （2）协调文档与规范对齐清单（第 1 步与协调同步阶段由主代理直改）

| 序号 | 来源编号 | 目标位置 | 处置内容 | 核对要点 |
|---|---|---|---|---|
| 1 | G1 | [ADR 0042](../../../docs/adr/0042-drop-grok-cursor-prune-codex-window.md)、[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md)、[ADR 0014](../../../docs/adr/0014-role-pool-posture.md)、[ADR 0013](../../../docs/adr/0013-delivery-contract-not-build-instructions.md)、[ADR 0033](../../../docs/adr/0033-host-classes-and-runners-split.md)、[ADR 0030](../../../docs/adr/0030-global-plan-route-gate-reuse-window.md) | 补全已被取代决策或已退役条目的双向回指链 | 重点补齐 `ADR 0033` 与 `ADR 0030` 对 `ADR 0042` 的回指 |
| 2 | G2 | [docs/agents/domain.md](../../../docs/agents/domain.md) 第 20 行 | 将失配文件名 `0021-routing-profile-in-plugin.md` 修正为 `../adr/0023-routing-profile-in-plugin.md` | 验证磁盘相对路径可解析 |
| 3 | G3 | [docs/agents/issue-tracker.md](../../../docs/agents/issue-tracker.md) 第 16 行 | 对齐 `Status:` 与状态名表述，消除 `done` / `resolved` 在规范说明中的混用歧义 | 不改动现有历史工单文件格式，仅校准规范说明 |
| 4 | G4 | [CONTEXT.md](../../../CONTEXT.md) 与 [AGENTS.md](../../../AGENTS.md) | 在 `CONTEXT.md` 补齐「姿态 / `posture` / `architect`」退役条款及「授权边界（`Authority`）」定名；核对 `AGENTS.md` 中引用的 `test_shipped_wording.py` / `test_zh_mirror.py` 规则一致性 | 保持仓库规范与运行时卡片单源一致 |
| 5 | G5 | [issues/08-global-entry.md](issues/08-global-entry.md) 第 13 行 | 补充说明 `mainstay` 档 `explorer` 例外分流规则，并区分内置 `advisor`（不可调度外部文件）与插件自带 `advisor-{l,md,h,xh}` 的路由边界 | 保留已完成工单事实，仅补齐与当前规则不一致的边界描述 |
| 6 | G6 | `docs/manuals/7.0.0.html`（留至第 6 步） | 暂不修改，待全部代码、文档、实证裁减与跨厂商验收完成后整体重写定稿 | 重写时同步核对工单 01–07 最终口径与实测命令证据 |

### 4. 实施顺序、门禁测试与跨厂商验收约定

1. **第 1 步（立源定基与协调件修正）**：由主代理写入 `ADR 0043`（锁定上述第 2 小节决策与 5 项否决理由），并完成协调文档清单全部 6 项中除 `7.0.0.html` 外的 5 项；更新 [CONTEXT.md](../../../CONTEXT.md) 与 [AGENTS.md](../../../AGENTS.md) 后立即提交一次基线提交，作为后续镜像与代码工单的盘面基线。
2. **第 2 步（D1 文本统一改写、去重与契约对齐）**：由主代理亲自定稿全部英文权威交付物（完成第 3 小节清单全部 18 项清理、`posture` 退役重写及第一层重复删减），并更新 `tests/test_runner_contract.py`；随后立即由同模 `worker` 从最新基线同步更新对应 `docs/zh/**` 中文镜像与 `README.md`，跑通全量检查后提交。
3. **第 3 步（C1 第三层机制化改造与 E1 实证基线并行推进）**：
   - `C1` 在独立工作树中通过 `codex` 车道实施 C1-1 至 C1-6 全部代码改造与新增单测（覆盖 `allow_stale_reuse_reason`、时间窗边界、`reason` / `next_action`、精确标题锚点及报告角色白名单），通过后合并回 `main`。
   - `E1` 并行统计 6.x 已留存遥测、日志与历史会话证据中各静态规则的实际触发频次与纠偏贡献，形成量化证据表写入 `.scratch/audit/261205-review-6-x-postures/`，作为 D2 二次裁减唯一依据。
4. **第 4 步（D2 实证后置文本裁减与预算锁定）**：结合 C1 上线后的可执行报错与 E1 实证频次数据，裁减已被代码拦截或实证零触发的冗长说明，并重新校验 `delegation-card.md` 的 3,000 字符基线（更新 `spec.md` 中旧的 `2,995` 字符记录）；在 `tests/test_context_budget.py` 中为 `SKILL.md` 及关键参考文件建立总字节数与字符数上限锁（建议控制在 8,000 汉字或等效上下文预算内），同模同步中文镜像。
5. **第 5 步（门禁测试与插件内部 3 级跨模型复核）**：
   - 运行 WSL 全套 `python3 tests/test_*.py`、`python3 tests/test_shipped_wording.py`、`python3 tests/test_zh_mirror.py`。
   - 运行 Windows 原生 Node 下的 `tests/test_runner_lifecycle_windows.cjs` 与 `tests/test_batch_lifecycle_windows.cjs`。
   - 按 `7.0.0` 工单既有发布门禁，在插件内部触发一次 `Tier 3` 跨模型复核，确认所有修改无回退。
6. **第 6 步（独立跨厂商终验、手册重写与发版收口）**：
   - 将完整变更与实测输出交由本独立跨厂商对话（Gemini 4 Carbon High）按本节第 1–4 小节逐项验收。
   - 验收通过后，另开小工单重写 `docs/manuals/7.0.0.html` 并按 `docs/agents/plugin-release.md` 走完版本号更新、推送 `origin` 与双侧 `claude plugin` 更新。

---

## 十、跨厂商独立终验结论（2026-12-06，Gemini 4 Carbon High，范围 `43dd313..a8724d1`）

### 1. 验收裁决与交接事项核定

- **总体结论**：`ACCEPT-WITH-REWORK`（2 项 `blocking`，5 项 `suggestion`）。本轮交付完成了第九节定案中的姿态与架构师退役、18 项清理、`E1` 实证频次表（119 个历史会话）以及上下文字符预算锁。
- **交接复核裁定**（对应 [issues/10-posture-retirement-and-text-diet.md](issues/10-posture-retirement-and-text-diet.md) 第 85–88 行）：
  - 插件内部第 3 轮未覆盖的后续三处改写中，[runners.md](../../../plugin/skills/orchestration/runners.md) 的「续用窗口」段（`:121`）与批次调度器「回执门」段（`:185`）均与当前实现逐句一致，无需再开第 3 轮插件内部复核；[lanes-claude-code.md](../../../plugin/skills/orchestration/lanes-claude-code.md) 的「路由门」引言段（`:25`）受下方 `B1` 影响，随代码修补一并校准。
  - 全部 20 对 `plugin/**/*.md` 与对应 `docs/zh/**/*.md` 中文镜像文件经全文核对，行数一致、结构对齐、语义一比一对应；全仓发布文件及中文镜像中 `posture`、`姿态`、`architect` 与 `架构师` 已清零，仅 `README.md:141` 历史升级说明与普通形容词 `architectural` 合法保留。

### 2. 阻断项（`blocking`，须修补后结项）

- **B1（`SendMessage` 路由门拒绝模板自相矛盾且指令不可执行，说明引言漏掉续发分支；违反第九节 `C1-1` 与 `ADR 0043` 决策 4）**：
  - **触发路径**：当角色池子代理运行在 `crux`、`rescue` 或 `same-model` 档位且目标拨盘（例如 `fable-5-2[high]` 或 `opus-5-5[medium]`）不在 `mainstay` 单元格内，主代理调用 `SendMessage` 时漏写首行路由行、路由行格式错误或误写 `tier=mainstay`。
  - **问题机制与位置**：[route-gate.py](../../../plugin/hooks/route-gate.py)（`:427-450`、`:521-532`、`:692-709`）中 `check_send` 将 `suggested_tier` 回退的 `mainstay` 与 `known_dial` 传给 `route_fix`；因目标拨盘不在 `mainstay` 单元格内，`route_fix` 将模板里的 `dial` 替换为 `mainstay` 首个候选，导致同一条拒绝消息在末尾给出 `target dial is fable-5-2[high]` 的同时，给出会再次被 `match_route` 与 `tier_error` 拒绝的 `use` 模板与「选择能产生合法拨盘的型号与代理文件」提示。[lanes-claude-code.md](../../../plugin/skills/orchestration/lanes-claude-code.md) 第 25 行及其中文镜像 [lanes-claude-code.md（中文镜像）](../../../docs/zh/skills/orchestration/lanes-claude-code.md) 第 25 行也只描述了首次派发。
  - **验收要求**：`SendMessage` 拒绝模板须按目标实际拨盘 `known_dial` 所在合法档位或 `same-model` 生成可粘贴通过的路由行，且不提示在 `SendMessage` 上修改 `model` 或代理文件；同步校准中英文引言，并在 [test_route_gate.py](../../../tests/test_route_gate.py) `:551-563` 补齐对返回模板的往返校验。

- **B2（报告模式传入 `explorer` 角色及无 GPT 候选格路由失败时，回执 `reason` 与 `next_action` 正面冲突；违反第九节 `C1-2`、`C1-5` 与 `ADR 0043` 决策 5、8）**：
  - **触发路径**：在待处理目录写入 `{"mode": "report", "role": "explorer", ...}` 规格并运行 `codex` 调度脚本，或当路由格无 `gpt-` 候选触发 [routing-profile.mjs](../../../plugin/scripts/routing-profile.mjs) `:101-105` 校验失败。
  - **问题机制与位置**：[run-codex.mjs](../../../plugin/scripts/run-codex.mjs)（`:157-159`、`:776-777`、`:957-963`、`:1073-1090`）抛出指向改道 `claude` 车道的 `reason`，却因未向 `rejectSpec` 传入专用 `nextAction` 而落入默认文案（要求修改规格后重跑调度脚本并保留待处理文件）。[runners.md](../../../plugin/skills/orchestration/runners.md) 第 96 行要求按 `next_action` 行事，此时保留待处理文件会导致停止钩子阻断会话结束。
  - **验收要求**：必须离开当前调度脚本的改道型 `spec_invalid` 分支，其 `next_action` 须明确指示删除待处理规格文件、向用户说明并改由 `claude` 车道派发；在 [test_runner_contract.py](../../../tests/test_runner_contract.py) `:309-315` 的 `case_mode_validation` 补充 `next_action` 断言。

### 3. 建议项（`suggestion`，不阻断验收，主代理可按自写小单元顺手收口）

- **S1**：修正 [ADR 0030](../../../docs/adr/0030-global-plan-route-gate-reuse-window.md) 第 3 行将「决策 8 的 `codex` 续用窗口」错标为第 8 项的问题（实际在决策 7，见 `:109-115`），并按需补齐 `ADR 0030`（决策 6、7）、[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md)（决策 14）、[ADR 0014](../../../docs/adr/0014-role-pool-posture.md)（决策 4、11、12）与 [ADR 0013](../../../docs/adr/0013-delivery-contract-not-build-instructions.md)（决策 7）对 `ADR 0042` 与 `ADR 0043` 的反向指针。
- **S2**：将 [README.md](../../../README.md) 第 60 行报告模式描述中的 `an unchanged tree is complete` 对齐为 [runners.md](../../../plugin/skills/orchestration/runners.md) `:129` 口径（无变更属于正常结果且不触发 `no_diff`，其后仍依次判定 `verification_failed` 与 `empty_report`）。
- **S3**：理顺 [SKILL.md](../../../plugin/skills/orchestration/SKILL.md) 第 103 行（超时候选原样改道）与 [run-codex.mjs](../../../plugin/scripts/run-codex.mjs)（`:772`、`:789-792` 时钟切断后在窗口内排返工票续跑核验）之间的字面张力，并区分只读报告模式、无会话编号超时以及重排新票时清理旧待处理规格文件的提示。
- **S4**：在 [test_shipped_wording.py](../../../tests/test_shipped_wording.py) `:21-58` 补锁 `\bposture\b`、`\barchitect\b`、`姿态` 与 `架构师` 防止回潮，并将 [issues/10-posture-retirement-and-text-diet.md](issues/10-posture-retirement-and-text-diet.md) 第 76 行字符数实测更新为 `a8724d1` 口径（`runners.md` `28,951`，`lanes-claude-code.md` `7,044`）。
- **S5**：记录并酌情放宽 [test_runner_contract.py](../../../tests/test_runner_contract.py) 两处既有时钟边界引发的偶发噪音：第 265 行墙上时钟毫秒截断与第 1072 行子进程启动叠加 `0.5` 秒休眠的 `< 800` 毫秒紧上限（均与本次生产改动无关，单独重跑已验证 `25/25` 通过）。

### 4. 收尾门禁约定

- 修补 `B1`、`B2`（以及选修的 `S1`–`S5`）并完成对应中文镜像同步后，在 WSL 重跑全量 `tests/test_*.py`；若涉及 `run-codex.mjs` 或 `tests/test_runner_lifecycle_windows.cjs` 改动，须在 Windows 原生 Node 下重跑两份 `.cjs` 生命周期测试。
- 上述复验全部通过且阻断项闭环后，工单 10 即可标为 `resolved`，随后按第九节第 4 小节第 6 步另起小工单重写 `docs/manuals/7.0.0.html` 并执行发版与推送。

---

## 十一、二次代码替代文本与面向代理精简补充方案（2026-12-06 椰椰确认，供主会话实施）

### 1. 工单 10 体量复盘与三条纠偏准则

- **实测账本**：工单 10 结项提交 `512e427` 后，`plugin/**/*.md` 共 20 份、`103,587` 字符，较 `43dd313` 基线（`113,239` 字符）仅净减 `9,652` 字符（`-8.5%`）；双车道主会话最高加载路径（判断卡 + [SKILL.md](../../../plugin/skills/orchestration/SKILL.md) + [routing-profile.md](../../../plugin/skills/orchestration/routing-profile.md) + [lanes-claude-code.md](../../../plugin/skills/orchestration/lanes-claude-code.md) + [runners.md](../../../plugin/skills/orchestration/runners.md)）共 `73,886` 字符，较基线 `81,866` 字符仅净减 `7,980` 字符（`-9.7%`），其中 `SKILL.md` 仅减 `851` 字符（`-2.8%`）。
- **三条纠偏准则（写入修订后的 [ADR 0043](../../../docs/adr/0043-posture-retirement-and-code-over-prose.md) 或新建 `ADR 0044`）**：
  1. **确定性意图与低频异常指引一律沉入代码**：凡参数边界、运行标记移交时序、工具误用及低频故障处置能由运行器或钩子直接校验、闭环处理，或在事件发生时动态写入拒绝消息与回执 `reason` / `next_action` 的，一律由代码表达，静态文档不再预载。
  2. **按代理读者裁剪文本并按需拆分低频模块**：运行时文档面向模型执行者而非人类读者；全面删除面向人类的认识论铺垫、无操作后果的原理解释（冗余 `because` 从句）、同文前后复述、已被代码报错覆盖的静态示例及字面自明的 JSON 字段解说；将仅在多契约并发批次才用到的批次调度器独立为按需读取文件。
  3. **散文验收豁免条款（阻断审查反向增肥）**：工单 10 的 `D2` 提交后，插件内部两轮散文复核因要求静态文档穷举代码分支，迫使主代理补回约 `1,380` 字符并按回涨后字数加 `3%` 设定预算锁。本轮明确规定：凡已由钩子或运行器确定性执行，且在拒绝原因、回执 `reason` / `next_action` 或自动注入上下文中给出可执行指引的分支（含路由门细则、参数校验、进程终止平台差异与未退出告警、运行标记交接、报告模式内部错误优先级），静态散文故意省略；内部与跨厂商 `Tier 3` 散文验收只核查「未入代码的判断规则是否准确、已写出的引用是否与代码一致」，不得以「静态散文未穷举代码分支」判为 `blocking`。

### 2. 第二批代码替代文本改造清单（C2-1 至 C2-5）

1. **`C2-1` — 运行器机械校验 `title` 格式边界（落地 [ADR 0034](../../../docs/adr/0034-lane-session-title-marker.md) 决策 3、4）**：
   - **代码位置与改动**：在 [run-codex.mjs](../../../plugin/scripts/run-codex.mjs)（`:214-218`）的 `normalizeSpec` 中，对传入的非空字符串 `title` 增加确定性校验：禁止换行符、阿拉伯数字与标点符号；含中日韩表意文字时非空白字符数不超过 `12`，纯西文时按空白切分词数不超过 `6`；不合规时判 `spec_invalid`，在 `reason` 中直接给出合法写法与示例（如 `"Token renewal API"`）或提示省略该键使用 `slug`。
   - **测试与决策记录同步**：[test_runner_contract.py](../../../tests/test_runner_contract.py)（`:1585-1594`）中沿自 `ADR 0018`、早于 `ADR 0034` 禁标点规则的用例 `title="# not a heading"` 移入 `invalid_titles`，并新增含数字、含标点、超长中英文标题的拒绝断言；为 `ADR 0034` 补反向指针。
   - **可删散文**：[runners.md](../../../plugin/skills/orchestration/runners.md) 第 37 行（`645` 字符）缩为单行简述（净减约 `560` 字符）。
2. **`C2-2` — 运行器在回执中动态输出未观察到退出的子进程告警与空闲余量诊断**：
   - **代码位置与改动**：[run-codex.mjs](../../../plugin/scripts/run-codex.mjs)（`:541-636`、`:778-835`、`:1156-1165`）将 `executeCodex` 已采集的 `processStopped`（`:632`）与子进程 `pid` 写入 `state`；仅当 `state.processStopped === false` 时，由 `receiptGuidance` 在对应 `next_action` 首句动态拼入 `"Exit of Codex CLI process (pid <pid>) was not observed; confirm and stop any surviving process before resuming or dispatching another writer. "`；当 `errorClass === "idle_timeout"` 且 `maxIdleMs !== null` 时，在 `reason` 中附带实测 `max_idle_ms` 数值供判断阈值松紧。在 [test_runner_contract.py](../../../tests/test_runner_contract.py) 新增对应断言。
   - **可删散文**：整段删除 `runners.md:64`（POSIX 与 Windows 终止信号宽限及存活进程人工排查，`511` 字符），删除 `runners.md:98` 中 `end_to_close_ms`、`max_idle_ms`、`fallback_reason` 的静态原理解说，仅保留回执模型与力度属于已提交值而非实测值的引用声明（合计净减约 `1,150` 字符）。
3. **`C2-3` — 消除批次调度器非隔离契约的运行标记移交空档**：
   - **代码位置与改动**：[run-batch.mjs](../../../plugin/scripts/run-batch.mjs)（`:311-320`）启动子运行器前不再调 `releaseMarker` 预删标记，改为保持标记并向子进程环境变量注入 `FABLE_BATCH_PID=String(process.pid)`；[run-codex.mjs](../../../plugin/scripts/run-codex.mjs)（`:999-1010`）的 `claimMarker` 检测到新鲜标记时读取其 JSON，若 `runner === "batch"` 且 `String(pid) === process.env.FABLE_BATCH_PID` 则原地覆写接管（若子运行器因 `spec_invalid` 提前退出，仍由调度器 `finishContract` 第 347 行统一释放标记）。同步更新 [test_batch_scheduler.py](../../../tests/test_batch_scheduler.py)（`:34-39`）桩脚本的接管逻辑并验证运行期回执门全程放行。
   - **可删散文**：彻底消除批次运行期回执门误拦空档，删除原 `runners.md:185`（`1,046` 字符）关于删标记、接管标记与误拦后再结束回合的时序说明，缩为 1 句（净减约 `850` 字符）。
4. **`C2-4` — `PreToolUse` 钩子零额外延迟拦截包裹运行器的轮询等待循环**：
   - **代码位置与改动**：将 [hooks.json](../../../plugin/hooks/hooks.json)（`:30-35`）中 `PreToolUse` 的 `matcher` 扩为 `"Agent|SendMessage|Bash"`；在壳层入口对 `Bash` 事件做纯壳层内建匹配快速放行（负载不含 `run-codex.mjs` 与 `run-batch.mjs` 时直接输出 `{}` 退出，零 Python 启动开销）；命中时交由 [route-gate.py](../../../plugin/hooks/route-gate.py) 校验：仅当命令实际以 `node` 调用 `run-codex.mjs` 或 `run-batch.mjs`（放行 `grep` 等检索管道）且同一命令含 `sleep`、`while`、`until` 或 `pgrep` 轮询结构时拒绝，拒绝原因直接给出前台直跑或 `run_in_background: true` 标准写法（根治 [rule-frequency.md](rule-frequency.md) 第 26 行统计的 11 个会话 20 次违规）。在 [test_route_gate.py](../../../tests/test_route_gate.py) 新增拦截轮询包装与放行 `grep ... run-codex.mjs | while read` 的断言。
   - **可删散文**：压缩 `runners.md:81`（`448` 字符）的轮询反模式说教为单句禁令（净减约 `360` 字符）。
5. **`C2-5` — 探针先行：`SubagentStart` 钩子自动为角色池子代理注入执行侧前言**：
   - **探针判定**：先在 Claude Code 实测 `SubagentStart` 钩子返回 `hookSpecificOutput`（`hookEventName: "SubagentStart"`，携带 `additionalContext`）时，`fable-advisor:(explorer|worker|advisor)-*` 子代理请求体是否收到对应前言（`worker-*` 注入 [lane-preamble.md](../../../plugin/skills/orchestration/lane-preamble.md)，`explorer-*` 与 `advisor-*` 注入 [lane-preamble-report.md](../../../plugin/skills/orchestration/lane-preamble-report.md)，其他子代理输出 `{}`）。
   - **主路径（探针通过）**：新增 `plugin/hooks/subagent-start.py` 并注册至 `hooks.json`；既省去每个角色池子代理启动后额外消耗一轮 `Read` 工具调用读前言，又可同步删除 [delegation-card.md](../../../plugin/skills/orchestration/delegation-card.md) 第 29 行第 2 句、[lanes-claude-code.md](../../../plugin/skills/orchestration/lanes-claude-code.md) 第 21 行第 2 句以及 6 份 `plugin/agents/{explorer,worker}-*.md` 第 9 或第 10 行的前言寻路说明；同步更新 [test_session_start.py](../../../tests/test_session_start.py)（`:189-195` `case_report_preamble_path`）并新增 `tests/test_subagent_start.py`。
   - **兜底路径（若探针不支持注入）**：在 `route-gate.py` 的 `check_agent` 中机械校验派发提示词包含对应前言文件名，漏写时在拒绝原因中直接输出展开插件根目录后的完整绝对路径指令。

### 3. 按需拆分与去人类化文本裁剪清单（逐文件预设硬上限）

| 文件 | 当前字符 | 预设硬上限 | 裁剪与拆分内容（不删任何独立判断规则） |
|---|---:|---:|---|
| `SKILL.md` | 29,686 | **26,000** | 删 `:8` 重复开篇摘要；删 `:36` 前两句解释「车道为何只能猜」的认识论铺垫；删 `:48, 50` 与后文及路由档案重复的形状和档位说明；删 `:58-60` 车道表内与专文重复的展开；删 `:99` 路由行示例；删 `:101, 103, 105, 111` 四处重复指向 `lanes-other-hosts.md` 的尾句（归口至 `:68`）；删 `:111` 重复拨盘记法；合并 `:105, 135, 173` 三处重复的 `blocking`/`suggestion` 分流句；删 `:163` 宿主工具对比的 `because` 从句；删 `:169` 与 `:147` 重复的未跟踪文件说明及 `:177` 双跑成本推导 |
| `runners.md` | 29,086 | **15,000** | 将 `:138-190`（`8,179` 字符）移入独立按需文件 `batch-scheduler.md` 并留 1 行触发指针；配合 `C2-1`、`C2-2`、`C2-4` 删对应段落；删 `:24-31` 路由键校验复述、`:35` 旧型号内部折算说明、`:62` 标记内部 7 字段与心跳日志示例（仅留 `pid` 与 `session_id`）、`:85-89` 三钟长篇复述（缩为前台 60 分钟上限无回执、长任务走后台一句）、`:95-105` 枚举重抄与双跑原因解释、`:119` 重抄返工票与升级梯、`:125-136` 报告模式内部脏基线与无 Git 判定树复述 |
| `batch-scheduler.md`（新拆按需文件） | （原占 8,179） | **5,200** | 仅在单批次编排 2 份及以上运行器契约时读取；删除已被 `run-batch.mjs` 报错接管的 `:169` `Validation` 细则、已被 `C2-3` 消除的 `:185` 标记空档说明，以及 `:171, 175` 与 `SKILL.md` 重复的共用工作目录与宽检查归因段落；同步创建中文镜像 `docs/zh/skills/orchestration/batch-scheduler.md` |
| `lanes-claude-code.md` | 7,141 | **4,000** | 首节删「为何拆 10 份文件、环境变量回退推导、内置 `Explore` 计费解释、模型解析四层顺序重述」；`The route gate` 节删 `:27-39` 的 8 条代码翻译细则与无 Python 说明，仅保留选型前必知项（同家族别名解析为当前会话模型，非锚点会话会被拒；首轮回复前无记录不可同模派发）及按拒绝模板修正一句；配合 `C2-5` 删第 2 行前言指令 |
| `plugin/agents/*.md`（10 份合计） | 19,936 | **16,200** | 4 份 `advisor-*.md` 删 `:28` 中间与报告前言逐字重复的 `331` 字符裁决映射句及 `:32` 禁写句（保留 `file:line`、不代写修法、禁止橡皮图章、禁止扩范围）；3 份 `worker-*.md` 删 `:13-15` 重抄的 `WORKER REPORT` 格式（保留 `CHANGES` 每文件一行）；3 份 `explorer-*.md` 删 `:12` 重复只读句；6 份 `explorer-*`/`worker-*` 配合 `C2-5` 删前言寻路段落 |
| 其余文件（`routing-profile.md`、`delegation-card.md`、`lanes-other-hosts.md`、`handoff-lane.md`、`lane-preamble*.md`、`race.md`） | 17,738 | — | `routing-profile.md` 保持 `5,200` 上限；`delegation-card.md` 保持 `3,000` 上限（若 `C2-5` 主路径通过可降至约 `2,885` 字符并重记 [spec.md](spec.md) 第 89 行）；[lane-preamble.md](../../../plugin/skills/orchestration/lane-preamble.md) 第 5 行删重复宽检查括号举例；[handoff-lane.md](../../../plugin/skills/orchestration/handoff-lane.md) 与 [lanes-other-hosts.md](../../../plugin/skills/orchestration/lanes-other-hosts.md) 删首尾重复强调句 |

- **硬预算锁与整体减幅**：在 [test_context_budget.py](../../../tests/test_context_budget.py)（`:14-19`）预设上表硬上限（`SKILL.md: 26000`、`runners.md: 15000`、`batch-scheduler.md: 5200`、`lanes-claude-code.md: 4000`、`routing-profile.md: 5200`），禁止完工后按实测值反推放宽。落地后全包运行时 `.md` 预计降至约 `79,500–83,000` 字符（较 `43dd313` 累计净减 `27%–30%`）；常规单契约双车道主会话最高加载量从 `73,886` 字符降至约 `50,000–52,500` 字符（较 `43dd313` 的 `81,866` 字符累计净减 **`36%–39%`**）。

### 4. 实施顺序与验收门禁（供主会话按工单 12 执行）

1. **保护工作区在途工单 11 稿件并建立工单 12 基线**：工单 10 已于 `512e427` 提交；当前主工作区存在未提交的 [issues/11-manual-rewrite.md](issues/11-manual-rewrite.md)、[07-release-7-0-0.md](issues/07-release-7-0-0.md) 与已重写的图示版 [7.0.0.html](../../../docs/manuals/7.0.0.html)，实施工单 12 期间保留该批未提交文件不动（不覆盖、不混交）；主代理修订 `ADR 0043`（或新建 `ADR 0044`）写入散文验收豁免条款、`C2-1` 至 `C2-5` 决策与硬预算表，补 `ADR 0034` 反向指针，新建 `.scratch/audit/261205-review-6-x-postures/issues/12-*.md` 并仅暂存工单 12 立源协调件提交基线。
2. **探针与代码单元（`codex` 车道独立工作树）**：主代理先完成 `C2-5` 的 `SubagentStart` 注入探针并把结果写入工单 12；随后从工单 12 基线提交建独立工作树，派 `codex` 车道 `worker` 完成 `C2-1` 至 `C2-5` 及对应测试（含预设 `test_context_budget.py` 新上限），合回主工作区。
3. **英文散文裁剪与中文镜像同步（`D3`）**：主代理（`who=self`）按硬上限完成英文运行时 `.md` 裁剪并拆出 `batch-scheduler.md`；随后由同模 `worker` 一比一同步全部 `docs/zh/**` 中文镜像（含新增 `docs/zh/skills/orchestration/batch-scheduler.md`）与 `README.md`。
4. **全量门禁与增量同步版本说明书**：跑通 WSL 下全部 `tests/test_*.py`（确认 `test_context_budget.py` 5/5、`test_zh_mirror.py` 21/21、`test_shipped_wording.py` 全部通过）及 Windows 原生 Node 下两份 `.cjs` 生命周期测试；按散文验收豁免条款完成插件内部复核后提交工单 12；随后将工单 12 的新增机制、拆分文件、最新实测字符数与测试文件数增量更新至主工作区的图示版 `docs/manuals/7.0.0.html`，交本跨厂商会话一并完成工单 12 终验与工单 11 说明书 `Tier 3` 事实核验，通过后再执行发版推送。

---

## 十二、工单 12 与版本说明书跨厂商联合终验结论（2026-12-06，Gemini 4 Carbon High，范围 `512e427..29e90bb` 及工作区 `7.0.0.html`）

### 1. 总体裁决、体量实绩与交接项裁定

- **总体裁决**：`ACCEPT-WITH-REWORK`（4 项单句级 `blocking`，其中工单 12 占 1 项、工单 11 版本说明书占 3 项；另有 5 项 `suggestion`）。
- **体量实绩**：五项代码替代文本改造（`C2-1` 至 `C2-5`）与预设硬上限全部兑现且无一放宽。[test_context_budget.py](../../../tests/test_context_budget.py)（5/5）与 [test_session_start.py](../../../tests/test_session_start.py)（11/11）全部通过；全包 21 份 `plugin/**/*.md` 降至 `77,731` 字符（较 `43dd313` 基线 `113,239` 字符净减 `35,508` 字符，`-31.4%`）；常规单契约双车道主会话最高加载路径（判断卡 + `SKILL.md` + `routing-profile.md` + `lanes-claude-code.md` + `runners.md`）降至 `48,285` 字符（较 `81,866` 字符净减 `33,581` 字符，`-41.0%`）；10 份代理定义合计 `15,319` 字符（低于 `16,200` 目标）。
- **测试、镜像与结构核验**：本地 WSL 下全部 15 个 `tests/test_*.py` 退出码均为 `0`（其中 `test_runner_contract.py` 初次随大循环并发运行曾出现一次既有时钟边界 `route validation` 波动，单独重跑及正常串行通过 `27/27`；含 `test_route_gate.py` `48/48`、`test_subagent_start.py` `4/4`、`test_zh_mirror.py` `21/21`、`test_shipped_wording.py` `59/59`）；21 对中英文镜像行数、标题数与语义逐句对齐；全仓 325 处相对路径链接零断链；图示版 [7.0.0.html](../../../docs/manuals/7.0.0.html)（2,123 行）通过标签闭合校验，29 处内部锚点与 13 张流程图全部节点连线零缺失，零外部资源引用，第一部分零退役词与零版本过程注记。两份 `.cjs` 原生 Windows 测试以工单 12 第 48 至 49 行通过记录为准。
- **交接复核项裁定**：对照源码逐句核实工单 12 第二轮内部复核后修订的四处（[runners.md](../../../plugin/skills/orchestration/runners.md) 第 50 行按命令行子进程是否仍在运行区分中断结果、[batch-scheduler.md](../../../plugin/skills/orchestration/batch-scheduler.md) 第 3 行与第 43 行限定调度器仅立即删除自身持有的标记、以及 [ADR 0044](../../../docs/adr/0044-code-over-prose-round-two.md) 第 89 行补记前言文件读取失败降级缺口），全部准确成立，无需重开插件内部复核。

### 2. 阻断项（`blocking`，须修补后结项）

- **B1（工单 12 — 中英文 `SKILL.md` 第 38 行同模派发字面路由行缺前缀与 `dial` 字段；违反 `ADR 0044` 决策 1 第 3 条「已写出的引用与代码一致」）**：
  - **触发路径**：主代理执行同模派发时，按 [SKILL.md](../../../plugin/skills/orchestration/SKILL.md) 第 86 行指引跳转阅读第 38 行（``its route line is `role=worker tier=same-model basis=same-model` with `ref` naming that artifact class``），照字面代码片段写出首行，漏掉 `Route: ` 前缀与必填的 `dial=<model>[<effort>]`；在启用 Python 的宿主里首次派发必被 [route-gate.py](../../../plugin/hooks/route-gate.py) 第 43 行正则拒绝而浪费一轮往返，在无 Python 放行或其他宿主里则发出残缺路由行。
  - **验收要求**：将中英文 [SKILL.md](../../../plugin/skills/orchestration/SKILL.md)（`:38`）与 [SKILL.md（中文镜像）](../../../docs/zh/skills/orchestration/SKILL.md)（`:38`）改为完整路由行格式（如 `` `Route: role=worker tier=same-model dial=<dial> basis=same-model ref=<artifact class>` ``）或改回路由键值表述（如 ``its route takes `tier=same-model` and `basis=same-model`, with `ref` naming that artifact class``），保持 `SKILL.md` 不超过 `26,000` 字符上限；修改后若 `SKILL.md` 字符数变化，须同步校准 [7.0.0.html](../../../docs/manuals/7.0.0.html)（`:1686, 1691, 1720`）的实测字符数与总字符数。
- **B2（工单 11 说明书 — 第 09 节出现裸简称 `astra` 与 `sol`；违反 `AGENTS.md` 规范记法约束与工单 11 标准 1）**：
  - **触发路径**：读者或规范审查读取 [7.0.0.html](../../../docs/manuals/7.0.0.html) 第 971 行（`省略时 astra 系取 medium，sol 与 terra 取 high`），裸简称 `astra` 与 `sol` 直接命中 [test_shipped_wording.py](../../../tests/test_shipped_wording.py) 第 75 行禁止的松散型号正则表达式。
  - **验收要求**：对照 [runners.md](../../../plugin/skills/orchestration/runners.md) 第 27 行，将第 971 行改写为完整型号标识（`` `gpt-6.2-astra` 与 `gpt-6-astra` 取 `medium`，其余取 `high` ``）。
- **B3（工单 11 说明书 — 第 12 节路由门拒绝模板示例删漏 GPT 拨盘且字典序颠倒；违反工单 11 标准 1）**：
  - **触发路径**：核对 [7.0.0.html](../../../docs/manuals/7.0.0.html) 第 1280 行的 `worker` 在 `crux` 档拒绝模板示例（`legal dials: opus-5-5[medium], opus-5-5[high]`）；[route-gate.py](../../../plugin/hooks/route-gate.py) 的 `expand_cell`（`:90`）与 `route_fix`（`:436, 448`）实际按字典序输出该格全部六个拨盘（`legal dials: gpt-6.2-astra[low], gpt-6.2-astra[medium], gpt-6.2-sol[max], gpt-6.2-sol[xhigh], opus-5-5[high], opus-5-5[medium]`）。
  - **验收要求**：将第 1280 行示例中的 `legal dials` 更新为 `route-gate.py` 实测输出的完整有序列表，或改用单家族格示例使其与脚本输出逐字一致。
- **B4（工单 11 说明书 — 第 21 节全局入口改写建议漏掉两项收窄条件；违反工单 11 标准 3）**：
  - **触发路径**：用户发版后按第 22 节第 7 步（[7.0.0.html](../../../docs/manuals/7.0.0.html) 第 1969 行）照第 21 节第 1902 行（`建议压成一行：判断卡由插件在开场注入，即将派发、验收或咨询 advisor 时加载技能`）改写仓外全局入口，该表述漏掉了同页第 388 行与 [issues/08-global-entry.md](issues/08-global-entry.md) 第 13、23 行的「`mainstay` 档 `explorer` 除外」及「决策类型咨询优先使用宿主自带 `advisor` 工具而仅派插件 `advisor` 时加载技能」，照改会造成技能空载回潮。
  - **验收要求**：将第 1902 行的全局入口建议改写口径与第 388 行及工单 08 第 13 行完全对齐。

### 3. 建议项（`suggestion`，可顺手微调）

- **S1**：[7.0.0.html](../../../docs/manuals/7.0.0.html) 第 264 行摘要可由「五个运行时文件设字符上限」改为「六个核心运行时文件设字符上限」（与第 1690 至 1702 行及第 19 节条形图包含判断卡一致）。
- **S2**：[7.0.0.html](../../../docs/manuals/7.0.0.html) 第 317 行总览节点与第 1516 行可改为「路由校验只覆盖角色池 `Agent` 与 `SendMessage`（路由门另有 `Bash` 轮询检查）」，消除与第 12 节的字面落差。
- **S3**：[7.0.0.html](../../../docs/manuals/7.0.0.html) 第 1019 行与第 1028 行可分别补充「存在会话 id 时」与「观测到事件使 `max_idle_ms` 非空时」两个前提条件，对齐 [run-codex.mjs](../../../plugin/scripts/run-codex.mjs)（`:797, 822`）。
- **S4**：[7.0.0.html](../../../docs/manuals/7.0.0.html) 第 18 节「工单」网格（`:1658-1670`）可补入工单 `11` 卡片并更新工单 `12` 状态签，与页脚 `:1990`（`工单 01–12`）对齐；另按 [issues/12-code-over-prose-round-two.md](issues/12-code-over-prose-round-two.md) 第 121 行记录，390 像素窄屏下第 04 节型号排名表与第 08 节的横向溢出可在本次一并检查（按需包入 `.tw`）。
- **S5**：[README.md](../../../README.md) 第 59 行可补上 `non-whitespace`（`12 non-whitespace characters`），[hooks.json](../../../plugin/hooks/hooks.json) 第 2 行可注明写入台账的为除 `SubagentStart` 外的其余三个钩子。

### 4. 收尾门禁约定

- 修补 `B1` 至 `B4`（以及选修的 `S1` 至 `S5`），若修改了 [SKILL.md](../../../plugin/skills/orchestration/SKILL.md) 则同步更新中文孪生及 `7.0.0.html` 实测字符数；完成后重跑 `test_context_budget.py`、`test_zh_mirror.py`、`test_shipped_wording.py`、`test_route_gate.py`，并在 `7.0.0.html` 复跑 `html.parser`、内部 `#id` 锚点及图连线节点校验（均无代码逻辑变更，无须重跑 Windows `.cjs`）。
- 全部检查通过后，将 [issues/11-manual-rewrite.md](issues/11-manual-rewrite.md) 与 [issues/12-code-over-prose-round-two.md](issues/12-code-over-prose-round-two.md) 标为 `resolved` 并在本地 `main` 提交（工单 12 残余修补连同中文孪生一次提交，说明书 `7.0.0.html` 与工单 11 一次提交；继续保留无关未跟踪文件不动）；`git push` 及双侧 `claude plugin` 更新按工单 07 等待椰椰当次授权后再执行。

---

## 十三、工单 12 与版本说明书返工复验结案（2026-12-06，Gemini 4 Carbon High，范围 `29e90bb..1805c5c`）

### 1. 复验裁决与最终体量定格

- **总体裁决**：`ACCEPT`（第十二节列出的 4 项 `blocking` `B1` 至 `B4` 与 5 项 `suggestion` `S1` 至 `S5` 已由提交 `e179e6d` 与 `1805c5c` 全部闭环；零残余阻断项，零新增建议项，`7.0.0` 具备发版条件）。
- **最终体量定格**：因 `B1` 补全路由行前缀与拨盘占位符，[SKILL.md](../../../plugin/skills/orchestration/SKILL.md) 由 `25,923` 字符增至 `25,949` 字符（上限 `26,000`）；全包 21 份 `plugin/**/*.md` 最终定格为 `77,757` 字符（较 `43dd313` 基线 `113,239` 字符净减 `35,482` 字符，`-31.3%`）；常规单契约双车道主会话 5 份核心加载路径最终定格为 `48,311` 字符（较 `81,866` 字符净减 `33,555` 字符，`-41.0%`）；其余受检文件字符数不变。

### 2. 逐项闭环核验

- **`B1`（同模派发路由行与字符数联动）**：[SKILL.md](../../../plugin/skills/orchestration/SKILL.md)（`:38`）与 [SKILL.md（中文镜像）](../../../docs/zh/skills/orchestration/SKILL.md)（`:38`）均已改为完整路由行 `` `Route: role=worker tier=same-model dial=<session model>[<effort>] basis=same-model ref=<that artifact class>` ``，匹配 [route-gate.py](../../../plugin/hooks/route-gate.py)（`:42-44`）的 `ROUTE_RE`；[7.0.0.html](../../../docs/manuals/7.0.0.html) 第 19 节（`:1692, 1697, 1726`）的实测字符数（`25,949` 与 `77,757`）、条形图宽度百分比（`78.63%` 与 `64.80%`）及提交号（`e179e6d`）均已逐字同步。
- **`B2`（说明书第 09 节规范型号标识）**：[7.0.0.html](../../../docs/manuals/7.0.0.html)（`:975`）已改用完整锚定型号 `` `gpt-6.2-astra` 与 `gpt-6-astra` 取 `medium`，其余取 `high` ``，对齐 [runners.md](../../../plugin/skills/orchestration/runners.md)（`:27`）；以 [test_shipped_wording.py](../../../tests/test_shipped_wording.py) 的 `LOOSE_RES` 与 `check_dial` 扫描说明书全文，零违规命中。
- **`B3`（说明书第 12 节路由门拒绝模板）**：[7.0.0.html](../../../docs/manuals/7.0.0.html)（`:1284`）的 `legal dials` 已更新为 `crux` 档 `worker` 全部六个有序拨盘，与直接调用 [route-gate.py](../../../plugin/hooks/route-gate.py) 中 `route_fix` 的实测输出逐字一致。
- **`B4`（说明书第 21 节仓外全局入口建议）**：[7.0.0.html](../../../docs/manuals/7.0.0.html)（`:1908`）已补齐 `mainstay` 档 `explorer` 豁免加载及宿主自带 `advisor` 工具做决策咨询时不加载技能两项收窄条件，与同页第 02 节（`:388`）及 [issues/08-global-entry.md](issues/08-global-entry.md)（`:13, 23`）完全一致。
- **`S1` 至 `S5`（五项建议项）**：[7.0.0.html](../../../docs/manuals/7.0.0.html) 页首摘要（`:264`）、路由门 `Bash` 轮询覆盖说明（`:317, 1520`）、`resume_session_id` 与 `max_idle_ms` 生效前提（`:1023, 1032`）、第 04 节与第 08 节窄屏 `.tw` 包裹（`:554-562, 856-869`）、第 18 节工单 `11` 与 `12` 卡片及验证记录（`:1670-1671, 1683`），连同 [README.md](../../../README.md)（`:59`）的 `12 non-whitespace characters` 与 [hooks.json](../../../plugin/hooks/hooks.json)（`:2`）的台账写入边界说明均已准确落地。

### 3. 全量门禁与发版前状态

- **测试与结构校验**：WSL 下全部 15 个 `tests/test_*.py` 退出码均为 `0`（含 [test_context_budget.py](../../../tests/test_context_budget.py) `5/5`、[test_zh_mirror.py](../../../tests/test_zh_mirror.py) `21/21`、[test_shipped_wording.py](../../../tests/test_shipped_wording.py) `59/59`、[test_route_gate.py](../../../tests/test_route_gate.py) `48/48` 及单独串行运行的 [test_runner_contract.py](../../../tests/test_runner_contract.py) `27/27`）；[7.0.0.html](../../../docs/manuals/7.0.0.html) 通过 `html.parser` 严格标签闭合解析，23 个唯一标识、29 处内部锚点及 13 张流程图连线端点全部有效，除 SVG 命名空间外零外部链接，第一部分零退役词，第 20 节相对于 `76e64b5` 不含 `.scratch/` 的变更文件数仍为 `113`（新增 `33`、修改 `68`、删除 `12`）。
- **工单与版本字段状态**：[plugin.json](../../../plugin/.claude-plugin/plugin.json)（`:3`）与 [marketplace.json](../../../.claude-plugin/marketplace.json)（`:13`）版本字段均为 `7.0.0`；[issues/11-manual-rewrite.md](issues/11-manual-rewrite.md) 与 [issues/12-code-over-prose-round-two.md](issues/12-code-over-prose-round-two.md) 已标为 `resolved`；下一步转入 [issues/07-release-7-0-0.md](issues/07-release-7-0-0.md) 第 3 至第 5 步（经椰椰当次授权后推送 `origin`、两侧更新插件并执行实机加载行为对照）与仓外 [issues/08-global-entry.md](issues/08-global-entry.md)。

## Comments

- 2026-12-13 文档整理清账：状态由 `ready-for-human` 改为 `resolved`。已随版本发布，依据见 `.scratch/refactor/261213-reorganize-process-docs/issues/01-converge-statuses.md` A 组。
