# 7.0.0 开发产出评审验收记录

Status: ready-for-human

- 评审日期：`2026-12-06`
- 评审范围：`76e64b5..ca1ff32`（本地 `main` 的 `HEAD`）
- 评审模型：跨厂商只读评审（Gemini 4 Carbon High）
- 上游依据：[spec.md](spec.md)、[ADR 0038](../../docs/adr/0038-per-unit-delegation-judgment.md)、[ADR 0039](../../docs/adr/0039-review-severity-and-mechanical-checks.md) 及 `issues/01` 至 `08`。
- 总体裁决：**`ACCEPT-WITH-REWORK`**（检出 **3 项 `blocking`**、**5 组 `suggestion`**；本文件仅记录问题清单供椰椰统一安排修复，本轮未修改任何交付物、未暂存、未提交）。

---

## 一、阻断项（`blocking`，共 3 项）

### B1 — 报告模式执行侧前言遗漏「仅含建议项时裁决必须为 `ACCEPT`」的规则

- **位置**：`plugin/skills/orchestration/lane-preamble-report.md:5`、`docs/zh/skills/orchestration/lane-preamble-report.md:5`。
- **现状与原文引用**：
  - `plugin/skills/orchestration/routing-profile.md:36-37` 默认将常规验收派给 `gpt-6.2-sol[medium]`、高风险验收派给 `gpt-6.2-sol[xhigh]`，经 `run-codex.mjs`（或 `run-grok.mjs`）以 `mode: "report"` 运行；运行器前置 `lane-preamble-report.md`，不读取 `claude` 车道的 `plugin/agents/advisor-*.md`。
  - 当前 `plugin/skills/orchestration/lane-preamble-report.md:5` 只写了 `blocking` 与 `suggestion` 的划分条件（`"Each advisor finding is marked blocking or suggestion."` 及其触发路径与后果清单），没有写出 `ACCEPT`、`ACCEPT-WITH-REWORK`、`REJECT` 三档裁决的映射规则。
  - 对比 `plugin/agents/advisor-l.md:31`、`advisor-md.md:31`、`advisor-h.md:31`、`advisor-xh.md:31` 均已写明：`"With only suggestion findings the verdict is ACCEPT, the suggestions appended; any blocking finding rules out ACCEPT, and the verdict is then ACCEPT-WITH-REWORK or REJECT."`。
- **触发路径与违反的依据**：当 `codex` 车道或 `grok` 车道的 `advisor` 执行第 3 层验收，且检出 0 条 `blocking` 发现与若干条 `suggestion` 发现时，执行侧契约没有禁止它返回 `ACCEPT-WITH-REWORK`。这违反了 [ADR 0039](../../docs/adr/0039-review-severity-and-mechanical-checks.md) 决策 1（「有 `blocking` 时裁决为 `ACCEPT-WITH-REWORK` 或 `REJECT`；只有 `suggestion` 时裁决为 `ACCEPT`，建议附在后面」）。
- **建议最小修改**：在 `plugin/skills/orchestration/lane-preamble-report.md:5` 与 `docs/zh/skills/orchestration/lane-preamble-report.md:5` 同步补入与 `advisor-*.md:31` 一致的验收形状裁决映射句。

### B2 — `.claude-plugin/marketplace.json` 遗漏同类描述更新，残留 6.x 双姿态与松散型号名

- **位置**：`.claude-plugin/marketplace.json:4, 15`（关联检查：`tests/test_shipped_wording.py:10, 171`）。
- **现状与原文引用**：
  - 工单 06 更新了 `plugin/.claude-plugin/plugin.json:4` 的 `description`，工单 07 将 `.claude-plugin/marketplace.json:13` 的 `version` 升至 `"7.0.0"`，但漏改同文件两处描述：
  - `.claude-plugin/marketplace.json:4`（`metadata.description`）：`"Role pool for Claude Code and Cursor: any model as the main agent, orchestrating or implementing posture, explorer / worker / advisor at mainstay / crux / rescue, grok / codex / claude / handoff lanes, and a bundled routing profile."`
  - `.claude-plugin/marketplace.json:15`（`plugins[0].description`）：`"Role pool: any model can be the main agent; two postures (orchestrating: deliverables only through a worker; implementing: the main agent may edit directly); explorer, worker, and advisor at mainstay, crux, and rescue; grok, codex, claude, and handoff lanes. A bundled routing profile maps (role, tier) to models; GPT family via the codex runner (currently GPT-6 Astra default); escalation climbs a ladder (rework ticket, then the next tier)."`
- **触发路径与违反的依据**：宿主插件市场展示插件简介时，仍会向用户呈现过时的 6.x 双姿态规则与停留在两代之前的型号名 `"currently GPT-6 Astra default"`。这违反了 [ADR 0039](../../docs/adr/0039-review-severity-and-mechanical-checks.md) 决策 6（同类入口一并修改）、工单 06 目标以及仓库 `AGENTS.md`「Canonical notation for the user's declarations」（`"GPT-6 Astra"` 命中 `tests/test_shipped_wording.py:68` 的松散型号名正则，仅因 `test_shipped_wording.py:10, 171` 只扫描 `plugin/**`、`docs/zh/**` 和 `README.md` 而漏过）。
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
- `plugin/skills/orchestration/lanes-cursor.md:12`（及 `docs/zh/` 孪生）记录 `Task` 结果返回时刻仍只写 `"in the task artifact"` 与 `记进任务件`，建议比照 `SKILL.md:147, 179` 补充无任务件时记在给用户的回复里（[ADR 0038](../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 11）。

### S2 — `SessionStart` 钩子说明与文档字符串中的 `"interactive sessions"` 表述

- `plugin/hooks/hooks.json:2` 与 `plugin/hooks/session-start.py:1` 仍写 `"for interactive sessions"` 与 `"into interactive sessions"`，而 `plugin/hooks/session-start.py:11` 实际只检查 `CLAUDE_CODE_ENTRYPOINT` 是否以 `sdk-` 开头。建议与工单 06 第 3 层验收后修订的 `README.md:7, 130` 对齐，改为说明跳过 `CLAUDE_CODE_ENTRYPOINT` 以 `sdk-` 开头的会话。

### S3 — 中文孪生与领域词表细节对齐

- `docs/zh/skills/orchestration/SKILL.md:3` 将英文被动句 `"Use when orchestration or delegation is requested;"` 译为 `在以下情况使用：用户要求编排或委派；`，窄化了上层契约与仓库指令文件两种来源（对比 [ADR 0038](../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 6「用户或上层要求编排或委派时」）。
- `docs/zh/skills/orchestration/SKILL.md:89, 173` 引用中文档案小节名时保留了英文 `「Advisor mapping」`，而 `docs/zh/skills/orchestration/routing-profile.md:34` 标题为 `## advisor 映射`（同文件 `:141` 引用的是中文标题 `「会话续用窗口」`）。
- `CONTEXT.md:155, 159` 定义了「阻断项」「建议项」，但 `docs/zh/**`（`SKILL.md:139, 175, 177`、`lane-preamble-report.md:5`、`advisor-*.md:31`）正文只写 `` `blocking` `` 与 `` `suggestion` `` 而未括注中文词条；另有 `docs/zh/skills/orchestration/runners.md:184, 192, 204` 中英文之间缺少空格（`批次 receipt的`、`批次 receipt是`、`批次 receipt与`）。

### S4 — `docs/manuals/7.0.0.html` 其余文字与排版微瑕

- `:388` 将 `"Pick another when the task falls on a specialty the profile declares for it"` 直译成「选另一个」，指代反转，建议改为「选它」。
- `:649` 将型号能力 `segment` 写成「段」（`按段排列`、`段更低`、`同一段`），建议改为 `CONTEXT.md:59` 正典词条「定位」。
- `:737` 表格首列写「文字与代码的两处出入」，同格实际列了三处，建议改为「文字与代码的三处出入」。
- `:214`、`:786` 将技能加载条件简写为「咨询时」与「咨询 `advisor` 时」，建议写明「派插件 `advisor` 时」以匹配 [ADR 0038](../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 6、20。
- 细微排版：`:556, 585, 586` 可补一句 `<批次名>` 取清单文件名去掉扩展名（对应 `runners.md:192`）；`:602` 的 `<td>advisor</td>` 补上 `<code>`；`:673` 的 `<h3>Advisor 映射</h3>` 与中文孪生 `## advisor 映射` 对齐大小写或加 `<code>`；`:807` 把整句报错 `"stdin is not valid JSON"` 放进 `<code>`；`:847` 页脚 `工单 01 到 07` 改为 `01 到 08`。

### S5 — 批次调度器防呆、测试覆盖、常见问题段与判断卡字符余量

- `plugin/scripts/run-batch.mjs:103-110`（`validateManifest`）当前未拦截 `wide_checks` 的 `covers` 引用 `isolate: true` 契约；因宽检查在主工作区运行、看不到 `.fable-advisor/worktrees/<id>` 内尚未合并的改动，误配时会针对 `HEAD` 跑出通过结果，可考虑在 `validateManifest` 直接报 `batch_invalid`。
- `issues/05-batch-scheduler.md:66` 已记的建议级测试缺口仍在（运行器退出后不再刷新标记、隔离契约在运行器退出至回执复制期间保留标记、隔离契约不参与 `Files` 相交检查、Windows 控制台真实 `Ctrl+C` 路径）。
- `README.md:124` `"Is this Anthropic's 'advisor tool'?"` 一问可补半句说明 7.0.0 在决策类型门默认调用宿主自带 `advisor` 工具，与 `:107` 呼应。
- `plugin/skills/orchestration/delegation-card.md` 当前 `2,991` 字符（上限 `3,000` 字符，仅余 `9` 字符；展开 `{plugin_root}` 后 `3,032` 字符），后续增补内容前须先删减（[ADR 0038](../../docs/adr/0038-per-unit-delegation-judgment.md) 复盘条件第 6 条）。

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
