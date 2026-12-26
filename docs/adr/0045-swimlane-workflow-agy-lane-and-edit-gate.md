# 0045 — 7.1.0 四阶段泳道协同、只读 `agy` 车道与首次写入关口

- **Status**: accepted（2026-12-12 椰椰审定本文与 `.scratch/feature/261212-add-swimlane-workflow-7-1-0/` 工单 01–06；未发布，随 7.1.0 发布。同日完成 Gemini 方案与 Claude 独立方案盲双轨合并，并由椰椰确认四项分歧裁决 A1–A4 与 `agent-cast` 工程内核吸收路线；同日 Claude 会话逐条核对合并稿后，椰椰确认 A1 的三项补充（决策 2）并指定由 Claude 会话独自改写本文与工单；拍板规则单列 `plan-gate.md`（决策 8）由改写方按「一个概念一个名字」定；同日椰椰确认插件规则与宿主自带 `advisor` 解绑（决策 13）；同日工单 01 探针完成，椰椰按结果定三项：`plan-gate.py` 只保留 `PreToolUse` 检查、接受同一条消息里的判断行导致的多拒一次、机密变量只在 `agy` 车道按名字剥离（决策 2、6）；已向 [ADR 0038](./0038-per-unit-delegation-judgment.md)、[ADR 0039](./0039-review-severity-and-mechanical-checks.md)、[ADR 0041](./0041-telemetry-and-audit.md)、[ADR 0042](./0042-drop-grok-cursor-prune-codex-window.md) 与 [ADR 0044](./0044-code-over-prose-round-two.md) 追加回指；同日椰椰把 `agy` 运行器改为精简方案，去掉副本隔离、降级备份、内容哈希快照与机密变量黑名单（决策 2，工单 07）；决策 12 中 `review.md` 沿用的两级划分与 Round 2 条款由其决策 7、9 修订；决策 6 的 `edit_gate` 台账事件与决策 9 中的台账与复盘脚本部分已被 [ADR 0047](./0047-remove-telemetry-on-demand-review.md) 删除，复盘条件 8 改从会话记录判断；决策 6 的「每条用户消息只拒绝一次」、豁免清单与判断范围已被 [ADR 0048](./0048-gate-scope-and-non-git-runners.md) 修订，见「2026-12-19 追记」；决策 3、4、7、12 已被 [ADR 0050](./0050-shrink-function-surface-reminders-not-refusals.md) 修订，决策 5 中机械校验扩展到 `agy` 车道的部分与决策 6 的方案关口已被 ADR 0050 撤回，决策 6 的编辑关口已被 ADR 0050 修订为判断行提醒，见「2026-12-21 追记」；决策 2 的「不用于代码验收」与 advisor 行的次序已由 [ADR 0052](./0052-gemini-first-reviewer.md) 决策 1、2 修订；决策 1、7 的判断行与 GPT 车道审批已被 [ADR 0054](./0054-widen-worker-default-review-slim-docs.md) 决策 5、6 撤回，决策 3 的触发由其决策 3 修订，决策 6 留下的判断行提醒由其决策 8 换成输出量提醒，决策 8 的 `plan-gate.md` 与 `agy-lane.md` 已随其决策 7 删除）
- **Date**: 2026-12-12
- **影响范围**:
  - 运行器与共用内核：新增 `plugin/scripts/run-agy.mjs`、`plugin/scripts/runner-common.mjs` 与 `plugin/scripts/dispatch.mjs`，把 `plugin/scripts/run-codex.mjs` 的共用基础能力原样搬入共用内核（`run-codex.mjs` 行为不变，报告模式脏基线跳过逻辑保留）并修复中文分组计数。
  - 路由与钩子：`plugin/scripts/routing-profile.mjs`、`plugin/hooks/route-gate.py`、`plugin/hooks/receipt-gate.py`、`plugin/hooks/hooks.json`；新增 `plugin/hooks/edit-gate.py`（必选）与 `plugin/hooks/plan-gate.py`（只用 `PreToolUse`）。
  - 随包文档与档案：`plugin/skills/orchestration/delegation-card.md`、`routing-profile.md`、`SKILL.md`、`runners.md`，新增按需文档 `plugin/skills/orchestration/plan-gate.md`、`plugin/skills/orchestration/agy-lane.md` 与场景模板 `plugin/skills/orchestration/scenes/{plan,check,ui-copy,review,work}.md`；`plugin/.claude-plugin/plugin.json`、`.claude-plugin/marketplace.json`；以及上述运行时 Markdown 的 `docs/zh/**` 孪生（含 `docs/zh/skills/orchestration/scenes/*.md`）与 `README.md`。
  - 复盘与测试：`scripts/audit-telemetry.py`；新增 `tests/test_agy_runner.py`、`tests/test_dispatch.py`、`tests/test_edit_gate.py` 与 `tests/test_plan_gate.py`，扩展 `tests/test_routing_profile_parity.py`、`tests/test_route_gate.py`、`tests/test_receipt_gate.py`、`tests/test_context_budget.py`、`tests/test_telemetry.py`、`tests/test_audit_telemetry.py`、`tests/test_runner_contract.py`、`tests/test_runner_lifecycle_windows.cjs`；`tests/test_session_start.py`、`tests/test_shipped_wording.py`、`tests/test_gate_list_parity.py`、`tests/test_zh_mirror.py` 不改，原样覆盖新文件。
  - 协调件与发布文档：`CONTEXT.md`、`docs/manuals/7.1.0.html`；仓外双侧 `8` 份全局 `CLAUDE.md` 更新指引（由椰椰确认或执行）。
- **关联**: 扩展并局部修订 [ADR 0038](./0038-per-unit-delegation-judgment.md)（将决策 16 编辑前提醒升级为首次写入关口 `edit-gate.py`、落实决策 18 全局入口更新、收紧决策 2 自做出口、以本 ADR 决策 13 取代决策 20（插件规则与宿主自带 `advisor` 解绑））；吸收 [ADR 0039](./0039-review-severity-and-mechanical-checks.md)「未采纳」第 1 条中的「大方案盲双轨」并保留该 ADR 的严重度二分、两轮封顶及「未采纳」第 4 条（车道交回后主代理不重跑测试）；扩展 [ADR 0041](./0041-telemetry-and-audit.md) 的台账事件（新增 `edit_gate`、`runner_receipt.lane` 增加 `"agy"`）；更新 [ADR 0042](./0042-drop-grok-cursor-prune-codex-window.md) 的路由档案结构（只读 `agy` 车道纳入 `advisor`）；延续 [ADR 0044](./0044-code-over-prose-round-two.md) 决策 7 与决策 8（`plan-gate.md` 与 `agy-lane.md` 拆为按需文件并预设硬上限）。任务件：[`.scratch/feature/261212-add-swimlane-workflow-7-1-0/spec.md`](../../.scratch/feature/261212-add-swimlane-workflow-7-1-0/spec.md)；7.0.0 实证证据：[`.scratch/feedback/261212-review-usage-after-7-0-0/problem-report.md`](../../.scratch/feedback/261212-review-usage-after-7-0-0/problem-report.md) 及其工单 01–03；外部参考：[《毫无保留地分享一下，我是如何让Claude、GPT和Gemini完美协同的》](https://x.com/Khazix0918/status/2124680457623425334)、[《分享一个我自己的Agent调度Skill》](https://x.com/Khazix0918/status/2130869392066126206) 及本地 MIT 开源参考 `agent-cast`（仅借鉴工程设计与场景模板，不引入跨仓依赖）。

## 背景

### 1. 7.0.0 实证复盘（截至 `2026-12-12T08:04Z`）

7.0.0 发布五天内消除了 `fable-advisor:orchestration` 技能空载，但核心分工与第 3 层验收链路未跑通（已核实，排除元分析会话 `7e5fa321`）：

- **委派实现归零：** `34` 个活跃交互会话（`24` 个产生交付物编辑）中，经 `codex` 与 `claude` 车道派发的 `worker` 为 **`0` 次**，`run-batch.mjs` 调用为 **`0` 次**；全期 `26` 条 `Unit:` 判断行 **`100%` 全为 `who=self`**（`0` 条委派判断行）；插件角色派发仅出现在 `3/34` 个会话（`8.8%`：`1` 例 `explorer`、`2` 例自改后补派的 `codex advisor`）。
- **两项复盘条件已触发阈值：** `0038-1`（编辑交付物却无判断行）达 **`11/24`（`45.8%`）**，远超 `≥ 3`；`0038-2`（命中后端默认却自写且未写原因）随 `4f8b3868` 增至 **`3` 例**，触发「重议默认措辞或加机械提醒」。此外出现 `8` 例在开场写出只读/排查/澄清 `Unit:` 行后，同回合直接滑入编码却未重判的会话。
- **六项叠加原因（推断，见反馈工单 01）：** 双侧全部 `8` 份全局 `CLAUDE.md` 仍停留在 6.x 旧规则（写有 `"otherwise do not load it"` 与旧的任务件条件，尚未按 ADR 0038 决策 18 更新）；`.claude-b` 对应请求快照的 `Agent` 工具说明带套餐禁派文本，与「非阻塞直接行动」共振；澄清或定稿转编码缺乏执行期断点；判断卡默认 1 的 `edits` 与第 11 行出口过宽，跨前后端需求常被打包自写，默认 3 的「无磁盘参照源」缺少「先立源落盘、再派衍生实现」；派发 `codex worker` 的步骤阻力远高于原地 `Edit`；宿主内置 `advisor`（`advisor_20260301`，在 `23/34` 个会话生效）在完工节点顺手替代了上下文干净的跨厂商插件 `advisor`。
- **两项已定位工具缺陷：** `plugin/scripts/run-codex.mjs:935` 漏计中文分组标题下的 `blocking` / `suggestion` 条数；`scripts/audit-telemetry.py:354-360` 忽略 `--since` 预过滤导致在 WSL 跨盘扫描超时。

### 2. 7.1.0 目标泳道、字符预算与本机 CLI 技术基线

椰椰明确 7.1.0 目标为参考实践稿的**四阶段泳道协同**：用户提需求 → Claude 主控查码、澄清与规划 → 常规小修直出，新功能与跨模块需求带分工表交人拍板，复杂方案先让 Gemini 独立盲出方案经代码核验合并后再交人拍板 → 按拍板分工执行（界面与小改归 Claude，独立后端交 GPT `codex` 车道）→ 完成后跨厂商验收交付（不涵盖合并请求到上线流程）。

`2026-12-12` 在本机验证的字符预算基线（`tests/test_context_budget.py` 与 `tests/test_session_start.py` 实测）：

- `SKILL.md`：`25,949 / 26,000`（余 `51` 字符）
- `routing-profile.md`：`4,992 / 5,200`（余 `208` 字符）
- `runners.md`：`11,047 / 15,000`
- `delegation-card.md`：`2,886 / 3,000`（余 `114` 字符）

`2026-12-12` 综合双轨前置实测 `agy` 命令行基线（已核实）：

- **双侧安装与模型可用：** WSL 与 Windows 两侧均已安装 `claude`、`codex`、`agy`（Windows 侧可执行文件为 `agy.exe`，非 `.cmd` 包装脚本）；`agy models` 可用 `gemini-4-neon`（`low` / `medium` / `high` / `xhigh`）、`gemini-4-carbon`（`low` / `medium` / `high`）与 `gemini-4-hydrogen`（`low` / `medium` / `high` / `xhigh`）。不存在的型号会以退出码 `1` 报错 `invalid model selection`，而 `--model gemini-4-neon --effort high` 已实测被接受。
- **参数陷阱：** `-p` 若写在 `--model` 之前会把 `--model` 当成提示词报错（exit 2），必须把 `-p` 放最后或使用 `-p=<text>`；同时传 `--mode plan` 与 `--disable-slash-commands` 会触发 `warning: --mode plan has no effect while slash command expansion is disabled`。
- **实测确认 `agy` 自身无可靠命令行只读模式：** 在 WSL 实测下，`--mode plan` 按提示要求执行 `touch` 时照样在工作目录写入文件；`--sandbox`（无论是否带 `--dangerously-skip-permissions`）照样写入文件；用户级 `~/.gemini/antigravity-cli/settings.json` 设有 `"toolPermission": "always-proceed"`；会话级 `--settings '{"toolPermission":"strict"}'` 在无界面模式下连 `read_file` 一并拒绝（按 `permissions.allow` 测试三种放行写法均未放行读工具），而 `request-review` 在无界面模式下全部放行。因此，只读隔离绝不能依赖 `agy` 命令行标志，必须由运行器本身保证。
- **流式进度与跨目录续用：** `--output-format stream-json` 在运行开始即输出 `init` 事件（含 `conversation_id`），执行过程持续输出 `step_update` 事件，结束时输出 `result` 事件；原临时目录删除后，在另一工作目录传入 `--conversation <id>` 仍可保留上一轮上下文继续对话。
- **合规边界：** 2026-12-05 已核实 Google Antigravity 服务条款允许在 `Claude Code` 等宿主的正常任务中直接调用未修改的官方 `agy -p` 执行一次性子任务，前提是不提取 OAuth 凭据、不改造成裸模型转发代理、不建号池。

## 决策

1. **四阶段泳道协同、需求分级与两档拍板分流（2026-12-12 椰椰确认）。**
   主会话按四个清晰阶段运转，将「方案定稿 → 拆解分工 → 拍板」变为显式流程断点：
   - **阶段 1 — Claude 主控（理解、查码、澄清）：** 读取代码、收集背景、用 `AskUserQuestion` 收敛歧义；宽读取直接派发 `mainstay` 档 `explorer`。此阶段不修改任何交付物。
   - **阶段 2 — 需求分级、出方案与两档拍板分流：**
     - **小改（免拍板快车道）：** 几十行内、单一模块、结果唯一且无歧义、不命中决策类型门的小修，按全局规则与判断卡写出 `Unit:` 行后直接执行。
     - **普通方案（须拍板）：** 所有新功能、横跨两个以上模块或需要派发 GPT 车道的任务，主代理出方案并附带**分工表**，经椰椰拍板后再进入阶段 3。
     - **复杂方案（盲双轨 + 拍板）：** 命中决策类型门方案级三项或用户显式点名时（决策 3），先与 `agy` 车道盲出双份方案、对照代码核验并分四栏合并，连同**分工表**一并交椰椰拍板。
     - **分工表复用 `Unit:` 行语法：** 每个单元占一行，统一沿用 `Unit: <名称> who=<self|explorer|worker|advisor> basis=<依据>`，`who` 非 `self` 时加 `dial=<拨盘>`；跳过委派默认的单元在 `basis` 写明原因。这样椰椰在方案里审定的分工与执行阶段钩子核查的判断行完全同构。
   - **阶段 3 — 按拍板分工执行：** 主代理负责前端与页面耦合功能、几十行内修改及契约「立源」落盘；接口定死、与界面解耦的独立后端/脚本/算法模块派发 `codex` 车道 `worker`；涉及非琐碎界面文案或交互流程时在初稿后调用 `agy` 文案顾问（决策 4）。范围扩张导致分工变化时须重判或重新拍板。
   - **阶段 4 — 完成后验收与收尾：** 车道交回后主代理核验回执与限定路径差异，**继续维持 ADR 0039「未采纳」第 4 条，主代理不重跑已由运行器执行通过的测试**；凡属正确性关键改动（含主代理自写改动）均须通过 `codex` 车道 `advisor`（报告模式）完成第 3 层跨厂商验收，第 3 层验收以插件 `advisor` 的回执为准（决策 13）；提交、建分支与发布继续严格遵守当次授权规则（合并请求到上线流程不在插件范围）。

2. **新增只读 `agy` 车道、确定性运行器 `plugin/scripts/run-agy.mjs` 与共用内核 `plugin/scripts/runner-common.mjs`（原目录只读运行 + 吸收 `agent-cast` 工程内核）。**
   - **定位与范围：** 7.1.0 新增 `agy` 车道，**仅服务两类只读 `advisor` 报告场景**（`mode: "report"`，`role: "advisor"`）：**复杂方案盲双轨**与**界面文案与交互顾问**。不开放可写 `worker` 模式，不用于代码验收（代码验收仍由 `codex` 车道 `advisor` 承担），`run-batch.mjs` 在 7.1.0 保持仅接受 `codex`（A4）。
   - **只读策略（A1；2026-12-12 椰椰修订为精简方案，见工单 07）：** `run-agy.mjs` 在原工作区目录运行 `agy`，只读靠两层：
     1. **只读前言：** 提示词带 `access_policy` 只读约束，并写明只读、不创建修改删除文件、不运行写盘命令。依据：工单 01 的只读探针与 02b1 两侧 6 次真实运行中，提示词要求只评估时 `agy` 零写入；`--mode plan`、`--sandbox` 挡不住写入，是在提示词明确要求 `touch` 时测的。
     2. **工具事件检测：** 工单 01 探针 3 证实 `stream-json` 的 `step_update` 事件带 `tool_name` 与 `tool_info.parameters`。`run-agy.mjs` 按事件里的工具名分类，不按 `init` 事件列出的工具名，因为二者不一致（`init` 列 `write_to_file`，事件里是 `write_file`）：
        - 写入工具（实测 `write_file`、`edit_file`）：不论目标路径，判 `error_class: "unexpected_diff"`，`reason` 写工具名与目标。只做分类，不中止 `agy`。
        - `run_command` 只带 `CommandLine`，无法从事件判断是否写入：回执 `commands` 记下命令行，不判失败。
        - 读工具以外的其他工具：回执 `unknown_tools` 记下工具名。
     - 运行器不取工作区快照，`agy` 回执的 `changed_files` 恒为空。经 `run_command` 间接改的文件与不发事件的写入，由主代理事后用 `git status` / `git diff` 发现（「已知缺口」第 5 项）。
     - `run-codex.mjs:1243-1246` 报告模式的脏基线跳过逻辑保持不变，因为 `codex` 报告模式有只读沙盒，该处 `shortcut` 的替换条件没有出现。
   - **运行器契约与共用内核：** 规格 JSON 仍置于 `.fable-advisor/pending/<slug>.json`，由 `lane: "agy"`（缺省时由 `model` 前缀 `gemini-` 配合 `role: "advisor"` + `mode: "report"` 校验，显式写 `lane: "agy"` 为规范写法）路由到 `run-agy.mjs`。将 `run-codex.mjs` 与 `run-agy.mjs` 共用的规格校验、哈希、运行中标记（60 秒心跳、`MARKER_STALE_MS = 180_000`、`FABLE_BATCH_PID` 兼容边界）、`--cwd` 工作区管理、失败冷却、diff 自动收集及 `~/.fable-advisor/telemetry.jsonl` 追加逻辑抽入共用模块 `plugin/scripts/runner-common.mjs`（先原样搬移，除 `tests/test_runner_contract.py` 的 `copy_runner` 与 `tests/test_runner_lifecycle_windows.cjs` 搭临时插件目录处各加一行复制 `runner-common.mjs` 外，`run-codex.mjs` 现有测试不改一行全部通过，再写 `run-agy.mjs`；这两处测试只复制 `run-codex.mjs` 与 `routing-profile.mjs`，不加这一行，搬移后的运行器在测试目录里加载失败；2026-12-12 椰椰确认），保持 `run-codex.mjs` 既有接口、行为、错误类与回执字段不变，同时让外部车道共享以下 6 项（第 3 项只用于 `agy` 车道）来自 `agent-cast`（MIT，借用代码与提示词在文件头注明出处与 MIT 许可）的实战能力：
     1. **长提示词与 Windows `.cmd`/`.bat` 截断防线：** Windows 上提示词超过 `20,000` 字节（POSIX `100,000` 字节），或经 `.cmd`/`.bat` 启动且含 `[\r\n&|<>^%"]` 时，自动写入临时 UTF-8 文件并传短引导句让 CLI 读文件，结束后自动清理；`agy` 的 `--model` 已带 `-(low|medium|high|xhigh|max)` 后缀时不重复传 `--effort`。工单 01 探针 1 在两侧实测：`16,681` 字符、`39,789` 字节的中文提示词经临时文件和直接传参都零乱码；带后缀的型号不传 `--effort` 可用。阈值不变：Windows 命令行上限按 UTF-16 单元计，字节数总不少于单元数，按字节判断总是安全。中止沿用 `run-codex.mjs` 的 `killProcessTree`，两侧实测无残留子进程。
     2. **账号风控与未登录硬停：** 检测 `agy` 错误文本含 `"violation of Terms"` 或 `"PERMISSION_DENIED"` 时直接硬停并写明「不要重试、不换候选循环，立即告知用户」，回执标记不可重试错误类；检测到未登录提示时直接回报椰椰自行登录。
     3. **子进程环境与防递归（只用于 `agy` 车道；2026-12-12 椰椰修订，见工单 07）：** 启动 `agy` 前去掉名字以 `CLAUDE`、`CODEX_`、`ANTIGRAVITY_` 开头的宿主会话变量（不分大小写），其余变量照常继承；然后注入防递归标记 `FABLE_LANE_ACTIVE=1`（入口检测到该变量时拒绝嵌套再派发），并在 Windows 下默认补齐 `PYTHONUTF8=1` 与 `PYTHONIOENCODING=utf-8`。
        - 依据：原先的 7 个变量清单漏掉多个 `CLAUDE_CODE_*` 会话变量；去掉宿主前缀后 `agy` 两侧照常登录运行（工单 01 探针 1）。
        - 机密变量不按名字剥离：`codex` 车道继承完整环境、同样能执行 shell 命令，这一暴露早已接受，`agy` 车道与它一致（「未采纳」、「已知缺口」第 5 项）。
        - `agy` 会给自己的 shell 子进程重新注入 `ANTIGRAVITY_*` 变量，值属于 `agy` 本次会话，属预期。
     4. **内容哈希快照（2026-12-12 椰椰修订时删去）：** 不实现，见上文「只读策略」；`agy` 车道对非 Git 目录与未提交改动不做特殊处理。
     5. **失败冷却防风控：** 家目录 `~/.fable-advisor/cooldown/` 记录各外部车道的失败时间，默认 `300` 秒冷却期内阻止自动连续重试（可由 `--force` 显式覆盖）。每次失败原子写入一个独立记录文件，读取时取该车道最新的一条，不用锁（2026-12-12 椰椰确认）。依据：工单 02 的 02b1 两轮验收中，单文件加锁的方案在进程持锁崩溃后要清理残留锁，清理与新锁之间有竞争，较早的失败记录会盖掉较新的，冷却提前结束；独立记录取最新时间没有这个竞争。`agy` 车道由 `run-agy.mjs` 自己检查与记录；`run-codex.mjs` 行为不变，`codex` 车道的冷却由 `dispatch.mjs` 在调用前检查、按回执记录，直接调用 `run-codex.mjs` 不受冷却约束（见「已知缺口」第 5 项）。
     6. **审查场景自动附 diff（含新建未跟踪文件）：** 当审查契约未自带 diff 时，自动导出 `git diff HEAD` 与未跟踪新建文件 diff（`≤ 60KB` 内联，超出写临时 `.diff` 文件并在结束后清理）。
   - **CLI 参数与回执：** 既然已实测 `--mode plan` 与 `--sandbox` 均不能提供只读保证，`run-agy.mjs` 参数不依赖 `--mode plan`/`--sandbox` 做只读承诺，固定使用 `--model <id> [--effort <effort>] --output-format stream-json --print-timeout <sec>`（不传 `--dangerously-skip-permissions` 与 `--disable-slash-commands`，`-p` 置末或用 `-p=<text>`）。解析 `stream-json` 的 `init`（捕获 `conversation_id`）、`step_update` 与 `result`；报告为空判为 `empty_report`；通过 `resume_session_id` 在 `1 hour` 续用窗口内映射 `agy --conversation <id>`，并向 `~/.fable-advisor/telemetry.jsonl` 写入 `runner_receipt`（`lane: "agy"`、`producer: "agy"`、`lane_session_id` 等）。

3. **复杂方案盲双轨触发、决策类型门职责二分与四栏合并（修订 ADR 0039「未采纳」）。**
   - **决策类型门 3/2 职责二分（2026-12-12 椰椰确认）：** 保持判断卡决策类型门 5 项触发词表与 `tests/test_gate_list_parity.py` 一致，但明确按发生时点二分：
     - **规划阶段 3 项**（架构选型、数据迁移、API 形状或重构策略；推翻既定方案；修改公共接口或跨模块依赖）以及用户显式要求 Gemini 出方案 → **由 Claude + Gemini 盲双轨出稿 + 代码核验 + 四栏合并 + 拍板完成决策门**；
     - **执行中途 2 项**（决策 13）：**放宽验收标准 → 交椰椰定；同一问题两次失败 → 派插件 `advisor`（`dispatch.mjs --scene check`）**。
   - **盲出稿隔离硬规则：** 主代理在起草自己方案的同时后台调起 `run-agy.mjs`。给 `agy` 契约的 `objective` 与 `files` **只允许传入用户原话、需求目标、硬性约束和客观代码读取范围，严禁传入主代理自己的方案草稿、技术倾向或预设结论**；`scenes/plan.md` 与 `agy-lane.md` 要求 Gemini 输出包含：结论、建议（每条标注依据属于「查过」还是「推测」）、风险、要用户拍板的、没查到的。
   - **代码核验与四栏合并：** 两份方案齐备后，主代理对照真实代码与运行环境逐条核验 Gemini 的「推测」与关键断言，随后按四栏结构合并后连同 `Unit:` 分工表一并呈交椰椰拍板：
     1. 两份一致的结论；
     2. 采纳自 Gemini 的增量与理由；
     3. 经真实代码或环境核验排除的项与证伪证据；
     4. 各有道理的分歧与可选方案（交椰椰定夺）。

4. **界面文案与交互顾问保守触发规则（2026-12-12 椰椰确认）。**
   - 前端页面结构、视觉与代码实现由 Claude 完成。
   - 当变更属于**新建页面、调整核心交互流程、或编写成段空状态/引导/报错文案**时，主代理先做出一版设计/文案初稿，随后通过 `run-agy.mjs`（只读报告模式，`scenes/ui-copy.md`）派发一次 Gemini 顾问评审，输入只包含：页面面向的用户、该页要帮助用户完成什么操作、以及当前文案与交互流程；主代理对照真实代码与功能行为核实后取舍。琐碎状态词微调或纯样式调整默认不触发（除非用户点名）。

5. **路由档案与机械门禁同步扩展至 `agy` 车道（2026-12-12 椰椰确认默认拨盘与价格顺序）。**
   - **`plugin/skills/orchestration/routing-profile.md`（及 `docs/zh/` 孪生）：**
     - 锚点列表新增 `gemini-4-neon`（声明日期更新为 7.1.0 落地日期，与 `tests/test_shipped_wording.py` 兼容）。
     - 模型定位表新增 `Google` / `Gemini` 行：`flagship` 列为 `gemini-4-neon`，擅长点为 `planning divergence, UI copy & interaction`。
     - **GPT 只登记 `gpt-6.3-astra`（2026-12-12 椰椰修订）：** 删去 `gpt-6.2-sol` 与 `gpt-6.2-astra`。`worker` 与 `advisor` 两行的 GPT 候选按列固定一档：`mainstay` `gpt-6.3-astra[medium]`、`crux` `gpt-6.3-astra[high]`、`rescue` `gpt-6.3-astra[xhigh]`，位置取原先第一个 GPT 候选的位置。验收形状与决策形状都用 `mainstay` 的 `gpt-6.3-astra[medium]`；高危文件的验收用 `crux` 的 `gpt-6.3-astra[high]`。`run-codex.mjs` 默认型号改为 `gpt-6.3-astra`，`gpt-6.2-*` 与更早的 GPT 型号仍可请求，路由检查把它们读作 `gpt-6.3-astra`。
     - **价格顺序（`Price` 行）：`gemini-4-neon` 最低，其后是 `gpt-6.3-astra`（椰椰 2026-12-12 定为原 `gpt-6.2-sol` 的位置），再后是 `sonnet-5-5`、`opus-5-5`、`fable-5-2`。**
     - **`advisor` 行格排布与映射：** 将 `gemini-4-neon[high]` 放入 `advisor/mainstay` **末位**、将 `gemini-4-neon[xhigh]` 放入 `advisor/crux` **末位**，并在 `Advisor mapping` 写明：**盲双轨方案与界面文案顾问走 `agy` 车道（默认 `gemini-4-neon[high]`，极复杂架构用 `crux` `gemini-4-neon[xhigh]`）；代码验收与跨厂商交付物审阅仍走 `codex` 车道（常规 `gpt-6.3-astra[medium]`，高危文件 `gpt-6.3-astra[high]`）**，防止代码验收与多顾问时错误同时命中两家。`explorer` 与 `worker` 行不加入 `gemini-4-neon`。
     - `Session reuse windows` 新增 `- agy lane: 1 hour`。
     - **预算守则：** 当前档案实测 `4,992 / 5,200`（余 `208` 字符），优先精简冗余措辞守住 `5,200`；若无法在不删独立信息的前提下压缩进上限，工单 02 实施前按 ADR 0044 决策 8 走决策门申请调整。
   - **代码与钩子联动：**
     - `plugin/scripts/routing-profile.mjs`：补充 `parseAgyReuseWindow`（保留 `parseCodexReuseWindow` 导出）；升级 `validateRoute` 按车道校验家族合法性（`codex` 仅收 `gpt-*`，`agy` 仅收 `gemini-*` 且限定 `advisor` 报告模式）。
     - `plugin/hooks/route-gate.py`：第 441 行候选过滤改用正向匹配 Claude 家族（`haiku-`、`sonnet-`、`opus-`、`fable-`）或排除 `("gpt-", "gemini-")`，防止错推 `gemini-4-neon`；`RUNNER_SCRIPTS` 加入 `"run-agy.mjs"` 与 `"dispatch.mjs"`。
     - `plugin/hooks/hooks.json`：`Bash` `PreToolUse` 快速 `case` 匹配加入 `*run-agy.mjs*` 与 `*dispatch.mjs*`。
     - `plugin/hooks/receipt-gate.py`：`runner_command` 按 pending spec 的 `lane` / `model` 识别目标运行器（`agy` 提示 `run-agy.mjs`，其余提示 `run-codex.mjs`），保持两条车道均受停顿防漏验保护。
     - `tests/test_routing_profile_parity.py`：同步期望表与双端解析测试。

6. **首次写入硬拒绝一次关口 `edit-gate.py` 与 `ExitPlanMode` 方案格式检查 `plan-gate.py`（激活并升级 ADR 0038 决策 16；A2、A3，2026-12-12 椰椰确认；同日椰椰按工单 01 探针 2、3 定：`plan-gate.py` 只保留 `PreToolUse` 检查，接受同消息多拒一次）。**
   - **触发依据：** 7.0.0 实证 `0038-1` 达 `11/24`、转码未重判 `8` 例，判断卡本身的软提醒已被证明无效。
   - **`plugin/hooks/edit-gate.py`（`PreToolUse`，matcher: `Edit|Write|MultiEdit|NotebookEdit`，必选）：**
     - **精确豁免清单：** 跳过 `CLAUDE_CODE_ENTRYPOINT` 以 `sdk-` 开头或无交互会话记录的运行；跳过子代理写入，判定字段是负载里的 `agent_id` 键（工单 01 探针 3：子代理的负载多出 `agent_id` 与 `agent_type`，`transcript_path` 仍指向主会话）；跳过工作区外路径、仓库协调/插件状态目录（`.scratch/`、`.memory/`、`.fable-advisor/`、`.trellis/`）、用户配置目录（`*/.claude*/projects/*/memory/*`、`*/.claude*/plans/*`）与系统临时目录（`*/Temp/*`、`/tmp/*`、`*/scratchpad/*`）；缺少 `transcript_path` 或读取解析失败时严格 fail-open。
     - **判断范围：** 只有判断范围内的 `Unit:` 行和批准才算数。判断范围的起点是 transcript 里最晚的一条：真实用户消息、`AskUserQuestion` 的回答、`ExitPlanMode` 的结果。清上下文批准后的新会话里，起点是带 `planContent` 的第一条用户记录。
     - **放行条件：** 判断范围内满足以下任一即静默放行：
       1. 有已批准的方案：原会话里 `ExitPlanMode` 的非错误 `tool_result`，且该记录的 `toolUseResult` 含 `plan`（方案全文）；内容以 `User has approved your plan` 开头只作后备判据，因为宿主文本的措辞不受本插件控制。清上下文的新会话里，第一条带 `planContent` 的用户记录也算批准。`plan-gate.py` 保证获批方案含 `Unit:` 分工行，所以获批即视同已有判断行；或
       2. 存在至少一条合法编程阶段 `Unit:` 判断行，`basis=` 不属于「只读 / 不改动 / 排查 / 诊断 / 澄清 / 探查」意图。
     - **同一条消息里的判断行：** 交互式会话里，钩子触发时宿主还没把当前助手消息写进 transcript，负载里也没有消息文本，所以钩子读不到同一条消息里先写的 `Unit:` 行，轮询也读不到（工单 01 探针 3）。判断行和第一次写入在同一条消息里时，这次合规写入会被拒一次；模型重试时上一条消息已写入，放行。椰椰接受这一代价，台账把它记为误拒（见下）。
     - **每条用户消息硬拒绝一次（deny-once，A2）：** 不满足上述放行条件时，返回 `permissionDecision: "deny"`（`reason_code` 区分 `missing_unit`、`readonly_unit`、`unrejudged_after_gate`），并在拒绝理由中写明改法（局部小改请先输出合法编程阶段 `Unit:` 行；新功能、跨模块或需派 GPT 车道的任务请先发带 `Unit:` 分工表的方案待椰椰拍板）。每条用户消息至多拒绝第一次，同一条用户消息内之后的写入放行，防止死循环；`AskUserQuestion` 回答和 `ExitPlanMode` 结果只重设判断范围，不重设拒绝计数。
       - 状态载体：家目录 `~/.fable-advisor/edit-gate/` 下以 `session_id` 与最近一条真实用户消息的 `uuid`（清上下文的新会话里用带 `planContent` 的那条记录）命名的标记文件，用排他创建；创建成功就拒绝，文件已存在就放行。文件里记被拒调用的 `tool_use_id`。放家目录是因为编号全局唯一，且不在每个客户项目里新建 `.fable-advisor/`（2026-12-12 工单 03 定稿）；钩子顺带删除超过 7 天的标记。
       - 依据：不依赖 `prompt_id`，因为清上下文的新会话里它是空字符串；不依赖宿主错误文本的格式；同一条消息里并行的两次写入也只拒一次。
     - **台账事件 `edit_gate`：** 记入 `~/.fable-advisor/telemetry.jsonl`，包含 `decision`（`deny` / `allow_after_deny` 等）、`reason_code`、`tool_name`（按 ADR 0041 脱敏，不泄露未脱敏业务路径）。放行重试时，若被拒调用所在的那条助手消息里已有合法 `Unit:` 行，同一事件记 `false_positive: true`，使拒绝计数能区分合规与不合规的写入。
   - **`plugin/hooks/plan-gate.py`（`PreToolUse`，matcher `ExitPlanMode`）：**
     - 检查 `tool_input.plan` 至少含一行合法 `Unit:` 分工行；若方案含 `Plan: complex` 标记，还须包含四栏合并标题与 `Gemini: <spec_hash>`（且该哈希在 `.fable-advisor/receipts/` 对应 `lane: "agy"`、`error_class: "complete"` 回执），不合格则 `deny` 并写明改法。
     - 工单 01 探针 2 实测：`tool_input` 带方案全文 `plan` 与 `planFilePath`；`deny` 后批准框不弹出，模型按理由改完再调用；`bypassPermissions` 下计划模式照常进入、批准框照常等待用户、钩子照常生效。
     - 不注册 `PostToolUse`：批准框默认项「清上下文并批准」不触发 `PostToolUse`，它不能作批准标记。`edit-gate.py` 改从 transcript 识别批准（见上）。

7. **收紧判断卡自做出口、写入显式拍板流程关口与第 3 层验收归属（严守 `3,000` 字符上限）。**
   修订 `plugin/skills/orchestration/delegation-card.md`（先精简冗余句再增补，确保总量 `≤ 3,000` 字符，通过 `tests/test_session_start.py`）：
   - **收紧默认 1：** 将宽泛的 `edits ... and page-coupled features` 收窄为「局部几十行对已有逻辑的小改、修评审发现与页面及耦合界面」自己做；明确写明**横跨后端与界面的需求须按层拆单元**，独立后端单元仍派 `codex` 车道 `worker`。
   - **收紧默认 3：** 补明「无磁盘参照源的工作先由主代理立源落盘，再将衍生实现派发出去」。
   - **显式拍板流程关口（判断卡只加一行触发句）：** 判断卡余 `114` 字符，删去宿主 `advisor` 一句（决策 13）后余 `256`，仍放不下全部细则。判断卡只写一行面向全局 `CLAUDE.md`（`Stop and wait only for ... an explicit workflow gate`）的流程关口：新功能、跨两模块及以上改动或需派 GPT 车道的任务，先发带 `Unit:` 分工表的方案待用户拍板，细则读 `plan-gate.md`。盲双轨触发（决策类型门规划三项或用户点名）、文案审阅触发、执行中途两项的去向（放宽验收交用户定、两次失败派插件 `advisor`）、以及 `dispatch.mjs` 一行快捷派发命令（利用 `session-start.py` 的 `{plugin_root}` 替换），都写在 `plan-gate.md`；派 GPT 车道本就先经拍板，拍板时已加载该文件。工单 05 先写判断卡并过 `tests/test_session_start.py`，再写其他文档。
   - **第 3 层验收归属：** 删去判断卡第 25 行「Consults use the host's built-in `advisor` tool; …」一句，写明正确性关键的自写改动以插件 `advisor` 的回执为第 3 层验收；判断卡全文不提宿主自带 `advisor`（决策 13）。

8. **拆分按需文档 `plan-gate.md`、`agy-lane.md` 与场景模板目录 `scenes/`，并预设字符硬上限（延续 ADR 0044 决策 7/8）。**
   - 新增 `plugin/skills/orchestration/plan-gate.md`（及中文孪生），承载主代理的拍板流程：三档需求分级与 `Unit:` 分工表格式（含 `Plan: complex` / `Gemini: <spec_hash>` 约定）、盲双轨触发与去锚定规范、四栏合并模板、文案审阅触发、执行中途咨询分工、`dispatch.mjs` 与 `codex worker` 直派最简写法。普通方案不经过 `agy`，拍板规则因此不放在车道文件里。
   - 新增 `plugin/skills/orchestration/agy-lane.md`（及 `docs/zh/skills/orchestration/agy-lane.md`），只承载 `agy` 车道契约：`run-agy.mjs` 规格与回执字段、隔离与写入检测、界面文案顾问请求模板、续用写法。
   - 新增 `plugin/skills/orchestration/scenes/{plan,check,ui-copy,review,work}.md`（及 `docs/zh/skills/orchestration/scenes/*.md` 孪生），作为 `dispatch.mjs` 按需读取的场景模板，不常驻主会话上下文；同时通过 `test_zh_mirror.py` 与 `test_shipped_wording.py` 校验。
   - 预设 `tests/test_context_budget.py` 硬上限：`agy-lane.md` 上限 **`6,000` 字符**，`plan-gate.md` 的上限在工单 05 动笔前写进测试；`SKILL.md`（`25,949 / 26,000`）与 `runners.md`（`11,047 / 15,000`）仅添加 1 行指针（`SKILL.md` 同步局部精简冗余），守住既有硬上限。

9. **打包修复 7.0.0 复盘两项工具缺陷并扩展 `audit-telemetry.py`。**
   - 修复 `plugin/scripts/run-codex.mjs:935` 仅匹配英文行首标记导致中文分组标题计数归零的缺陷（反馈工单 02）：兼容英文行首标记、中文前置标签与中文/英文分组小标题下属列表条目计数，不翻倍重复计数，并补充 `tests/test_telemetry.py` 测试。
   - 修复 `scripts/audit-telemetry.py:354-360` 忽略 `--since` 预过滤的问题（反馈工单 03）：结合文件修改时间缓冲与台账/打点中 `since` 之后出现的会话白名单跳过旧记录，将 WSL 跨盘扫描从超时降至秒级；扩展输出统计 `edit_gate` 拦截、被拒后转化率与误拒（`false_positive`）次数、`lane: "agy"` 派发、`unexpected_diff` 次数、以及经 `Bash` 内联修改交付物的抽检计数，补全 `tests/test_audit_telemetry.py`。

10. **仓外双侧 `8` 份全局 `CLAUDE.md` 更新指引（落实 ADR 0038 决策 18）。**
    - 在工单 06 产出可直接应用的 `Platform Adapter` 替换文本，删去 6.x 遗留的 `"otherwise do not load it"` 及「受任务件约束时加载」旧规则，改为指向开场注入判断卡与按需加载 `fable-advisor:orchestration`。
    - 因全局 `CLAUDE.md` 在仓库之外且受平台边界保护，本版本不通过插件或自动钩子私自修改用户家目录文件，而是提供完整对照与可选增强句（针对 `.claude-b` 套餐 `Agent` 禁派说明的常设授权句），由椰椰确认后在两侧 8 个账号目录同步应用。

11. **版本号 `7.1.0`（minor）与研发分工规则。**
    - 按 `docs/agents/plugin-release.md` 升级为 `7.1.0`（minor：新增只读 `agy` 运行器、统一派发入口 `dispatch.mjs`、场景模板、首次写入关口钩子与泳道规则变化）。
    - 实施阶段按 `AGENTS.md` 分工：工单 01 探针由主代理实跑（要在本机 Claude Code 会话与 Windows `agy` 上实测，结果决定工单 02、03 的接口）；工单 02/03/04 的脚本与钩子代码及单元测试、以及 `routing-profile.md`（及孪生）经普通 `worker`（后端脚本/Python 优先 `codex` 车道）完成；工单 05 的英文准则散文由主代理编写，`docs/zh/**` 孪生、`README.md` 与 `docs/manuals/7.1.0.html` 经同模派发同步。所有代码与散文改动均过独立第 3 层跨厂商验收。

12. **场景模板、二轮防发散条款与单命令快捷派发入口 `plugin/scripts/dispatch.mjs`（2026-12-12 椰椰确认吸收）。**
    - **5 份随包场景模板（`plugin/skills/orchestration/scenes/*.md`）：** 借鉴 `agent-cast` 提示结构处文件头注明出处与 MIT 许可：
      - `plan.md`（盲双轨方案，`agy`，`gemini-4-neon[high]`，极复杂升 `xhigh`）：强制每条建议写明依据属于「查过」还是「推测」，单列「要用户拍板的」与「没查到的」。
      - `check.md`（方案事实核查顾问，`codex` 报告模式，`gpt-6.3-astra[medium]`）：逐条回查文件与行号核验事实出入与风险，带 `=== Round 2 ===` 轻量复核。同一问题两次失败时也用它做上下文干净的诊断（决策 13）。
      - `ui-copy.md`（界面文案与交互顾问，`agy`，`gemini-4-neon[high]`）：本插件原创提示词，面向目标用户与操作目标审定页面文案与交互。
      - `review.md`（第 3 层跨厂商代码审查，`codex` 报告模式，`gpt-6.3-astra[medium]`，高危升 `crux` `gpt-6.3-astra[high]`）：沿用阻断/建议两级与两轮封顶；自动附 diff；`=== Round 2 ===` 明文约束「写明不改和理由的已结案不再重提、不翻上一轮未报旧代码、不报低风险」。
      - `work.md`（独立后端 `codex` 实现，`gpt-6.3-astra[medium]`）：保留本仓核心底线——**由 `run-codex.mjs` 执行 `verification` 命令并写入回执，主代理验收只读回执与抽检差异，不重跑已通过测试**。
    - **统一单命令派发入口（`plugin/scripts/dispatch.mjs`）：**
      - 入口形式：`node "<plugin-root>/scripts/dispatch.mjs" --scene <plan|check|ui-copy|work|review> --cwd <repo> --objective <text|--objective-file path> [--files ...] [--interfaces ...] [--constraints ...] [--verification ...] [--diff <base|HEAD>] [--resume <session_id>] [--tier <tier>] [--model <id>] [--effort <effort>] [--basis-kind <kind>] [--basis-ref <ref>] [--force]`。
      - 内部职责：读取 `scenes/*.md` 模板与路由档案默认拨盘 → 校验路由与参数 → 生成 `.fable-advisor/pending/<slug>.json` 并落盘 → 调起 `run-agy.mjs` 或 `run-codex.mjs` → 末尾输出 `[Next] <scene.after>` 后置核验指引。100% 兼容直接手写 pending JSON 调 `run-codex.mjs`、`run-agy.mjs` 与 `run-batch.mjs`。
      - 门禁同步：`plugin/hooks/route-gate.py` 的 `RUNNER_SCRIPTS` 与 `plugin/hooks/hooks.json` 的 `Bash` 快速匹配器同步纳入 `dispatch.mjs`。
      - **场景文件格式（2026-12-12 定，`dispatch.mjs` 按此解析，工单 05 按此撰写）：**
        - 文件头是 `---` 包围的 frontmatter，每行一个 `key: value` 标量，不用列表与嵌套，所以几行代码就能解析，不引入 YAML 依赖。
        - 键：`scene`（与文件名同名）、`lane`（`agy` 或 `codex`）、`role`（`advisor` 或 `worker`）、`mode`（`report` 或 `implement`）、`default_tier`、`default_dial`（`model[effort]`，必须在路由档案该 `role`、`default_tier` 格内）、`max_rounds`（正整数）、`auto_diff`（`true` 或 `false`）、`after`（单行文本，即 `[Next]` 指引）。
        - 设 `default_dial` 是因为场景的默认拨盘可以不是格内默认，只有 `default_tier` 推不出来。2026-12-12 换成 `gpt-6.3-astra` 后，`check` 的默认 `gpt-6.3-astra[medium]` 与格内默认一致。
        - 正文是给执行侧的说明。`dispatch.mjs` 把正文接在用户的 objective 之后写进 spec 的 `objective`，运行器不感知场景，spec 哈希覆盖正文。
        - 续用轮次：`--resume <id>` 时，数 `.fable-advisor/receipts/` 里会话键或 `resumed_from` 等于该编号、且带 `lane_finished_at`、结果不是 `interrupted` 的回执（冷却、启动失败与中断的回执不算一轮；2026-12-12 按 7.1.0 评审 B4 补明，见 `.scratch/refactor/261212-simplify-for-7-2-0/issues/08-swimlane-7-1-review-fixes.md`）；已达 `max_rounds` 时拒跑并提示交椰椰裁决，未达时在 objective 前加 `=== Round N ===`。按两个键计数，是因为工单 01 没有记录续用时 `init` 返回的编号是否不变。

13. **插件规则与宿主自带 `advisor` 解绑（取代 ADR 0038 决策 20；2026-12-12 椰椰确认）。**
    - 随包文字（判断卡、`SKILL.md`、`plan-gate.md`、`agy-lane.md`、场景模板、`README.md` 及中文孪生）不再提宿主自带 `advisor`：不规定何时调用，也不把它的调用算作满足任何插件关口。主代理调不调用它，由宿主工具自己的说明决定。
    - 插件的关口只认插件自己的产物：
      - 规划阶段三项与用户点名：盲双轨回执加拍板（决策 3）；
      - 放宽验收标准：交椰椰定，因为验收标准是椰椰拍板批准过的；
      - 同一问题两次失败：派插件 `advisor`，`dispatch.mjs --scene check`，默认 `gpt-6.3-astra[medium]`，上下文干净；
      - 第 3 层验收：以插件 `advisor` 的回执为准。
    - 依据：
      - `4f8b3868` 中主代理两次调用宿主 `advisor`：`[379]` 审方案按决策 20 合规，`[1259]` 审成品却占掉第 3 层验收。同一动作一次合规、一次违规，界线说不清。
      - 决策 20 自己写明宿主工具读整段会话、会受主代理思路影响；同一问题两次失败时需要的正是上下文干净的读者。
      - 宿主有没有这个工具因宿主而异；解绑后所有宿主走同一条规则。
      - 判断卡删去第 25 行那句（`142` 字符），给拍板触发句腾出位置。
    - 判断卡决策类型门五项清单与 `tests/test_gate_list_parity.py` 不变，只改每项的去向。
    - `scripts/audit-telemetry.py` 删去「宿主 advisor 调用」一栏（第 145、250、578、616 行），因为不再有规则用到它；ADR 0041「会话记录的读法」中宿主 `advisor` 一条随之不再使用。`0038-3` 不把宿主 `advisor` 算作派发的判定保留。
    - 剩余风险：宿主工具的说明仍要求「认为任务完成时调用」，模型可能仍以为验收已经做过；没有机械保障，由复盘条件 7 统计。

## 未采纳

- **将 `edit-gate` 做成非阻塞轻提醒：** 判断卡本身已是软提醒，7.0.0 中 `0038-1` 仍达 `11/24`（`45.8%`），证明纯提醒无法阻断漏判滑入编码；按椰椰裁决（A2）采用每条用户消息仅拦第一次的硬拒绝关口，兼顾强制性与防死循环。
- **在 7.1.0 让 `run-batch.mjs` 支持 `agy` 车道：** 7.1.0 明确 `agy` 仅跑单票只读盲双轨与界面文案顾问，`run-batch.mjs` 保持 `codex`-only，避免批次调度器复杂度外溢（A4）。
- **依赖 `agy` `--mode plan`、`--sandbox` 或 `--settings strict` 作只读保证：** 实测 `--mode plan` 与 `--sandbox` 均会写入文件，`strict` 连读文件也拒绝；只读由只读前言与工具事件检测保证（决策 2）。
- **临时副本隔离、超阈值原目录降级并开跑前备份、真实工作区内容哈希快照（2026-12-12 早先由椰椰确认，同日修订时删去）：** 椰椰审视 02b1 后认为这些都是为极端情况加的：提示词要求只评估时 `agy` 零写入（工单 01 只读探针、02b1 两侧 6 次真实运行的 `copy_writes`、`commands` 都为空）；快照还会把主代理与椰椰的并发写入误记到 `agy` 名下。改为只读前言加工具事件检测，`run_command` 的间接写入由主代理事后核对（决策 2，工单 07）。
- **用内容哈希替换 `run-codex.mjs:1243-1246` 报告模式的脏基线跳过逻辑：** `codex` 报告模式有只读沙盒，该处 `shortcut` 写明的替换条件（报告模式车道在脏基线下写入）没有出现；替换后，脏工作区里每次后台 `codex` 验收都会因并发写入误判。
- **只靠 `ExitPlanMode` 钩子充当拍板关口：** `4f8b3868` 从未进入宿主计划模式，单靠计划模式钩子无法拦截直接滑入编辑；必须以 `edit-gate.py` 首次写入关口为必选主防线，`plan-gate.py` 只检查方案格式。
- **用 `PostToolUse`（matcher `ExitPlanMode`）写批准标记：** 批准框默认项「清上下文并批准」不触发 `PostToolUse`（工单 01 探针 2），标记会漏掉最常用的批准路径；改由 `edit-gate.py` 从 transcript 识别批准（决策 6）。
- **为避免同一条消息里的判断行被误拒，在判断卡规定判断行先单独发出，或把 `edit-gate.py` 降为只记录：** 前者占判断卡字符，模型不遵守时照样拒一次；后者推翻 A2。椰椰接受这一代价（每条用户消息至多因此多拒一次），由复盘条件 8 跟踪。
- **按名字剥离机密变量：** `codex` 车道不能剥：Windows 侧 `codex` 靠配置里 `env_key` 指定的环境变量认证，按名字剥离会断认证。`agy` 车道早先按名字黑名单剥离（`API_KEY`、`TOKEN`、`SECRET` 等），2026-12-12 椰椰修订时删去：黑名单漏掉 `CRS_OAI_KEY` 这类名字，而 `codex` 车道早已接受同样的暴露（决策 2 第 3 项，工单 07）。
- **用改码行数或文件数作为拍板数字门槛：** 延续 ADR 0038 结论，不设数字门槛，保留按模块边界与决策类型门分级，并留由椰椰复盘核查误拦率。
- **将 `agy` 开放为可写代码 `worker` 或代码验收 `advisor`：** 严格限定在只读方案盲双轨与界面文案交互顾问，代码实施与代码审阅仍归 `codex`。
- **在 7.1.0 引入 ACP 通用协议适配器或直接依赖 `agent-cast/cast.py`：** 保持 `fable-advisor` 独立自含、无外部依赖，避免绕过回执门/路由门/台账及与本仓底线冲突的机制。
- **全盘照搬外部实践稿的「免确认直接合并发布」「主代理重跑车道测试」与「固定顶配拨盘」：** 继续维持本仓当次授权、ADR 0039 不重跑已通过测试及三档阶梯性价比原则。

## 已知缺口与前置探针

前 4 项是工单 01 的前置探针，2026-12-12 已全部完成，命令、输出摘要与退出码见[工单 01](../../.scratch/feature/261212-add-swimlane-workflow-7-1-0/issues/01-agy-cli-and-pretooluse-probes.md) 的 Comments。

1. **`agy` 命令行（探针 1，已消解）：** 长提示词两侧零乱码，阈值不变；带后缀的型号可省 `--effort`；按名字剥离环境变量后两侧照常登录；`killProcessTree` 原样可用，两侧无残留子进程（决策 2）。
2. **`ExitPlanMode` 钩子（探针 2，已消解）：** `PreToolUse` 能读方案全文并拒绝，`bypassPermissions` 下照常生效；批准框默认项不触发 `PostToolUse`。结果不在 A3 的两个分支内，椰椰定为只保留 `PreToolUse` 检查（决策 6）。
3. **`edit-gate.py` 状态与 `agy` 事件（探针 3，已消解）：** 子代理以负载的 `agent_id` 键识别；交互式会话里钩子读不到同一条消息里的判断行；拒绝一次的状态用以用户消息命名的标记文件；`agy` 事件带工具名与参数（决策 2、6）。
4. **副本阈值（探针 4，已消解）：** `20,000` 个文件或 `200 MB`。2026-12-12 修订后不再复制工作区，这一阈值不再使用（决策 2）。
5. **保留已知缺口：**
   - `edit-gate.py` 不覆盖经 `Bash` 内联脚本（Python/PowerShell 等）写入交付物的路径（由 `audit-telemetry.py` 抽检统计）。
   - 判断行和第一次写入在同一条消息里时，合规写入会被拒一次（决策 6）；台账记为误拒，由复盘条件 8 跟踪。
   - 工单 01 未测两项，工单 03 实现时已实测核对（见工单 03 Comments 的实测记录第 1、2 项）：批准框选「Yes, and switch to BYPASS PERMISSIONS」时 `PostToolUse` 是否触发、原会话怎样记录；清上下文的新会话里第一次 `PreToolUse` 触发时，带 `planContent` 的用户记录是否已写入 transcript。
   - `agy` 经 `run_command` 改文件时，运行器只在回执 `commands` 记下命令行，不判失败；这类改动与不发事件的写入要靠主代理事后 `git status` / `git diff` 发现，写到工作区以外的路径则发现不了（决策 2）。
   - `agy` 覆盖未提交的文件时无法恢复。可选的近零成本恢复点是运行前 `git stash create`，7.1.0 不做。
   - `codex` 与 `agy` 两条车道都继承用户环境里的机密变量（`agy` 只去掉宿主前缀），车道执行的 shell 命令能读到；提示词若引导模型去读环境变量，它能看到变量的值（工单 01 探针 1 对照实测）。椰椰接受这一剩余风险，不做环境变量预检（2026-12-12）。
   - `codex` 车道没有防递归标记：环境净化只用于 `agy` 车道，`codex` 子进程拿不到 `FABLE_LANE_ACTIVE=1`，`codex` `worker` 仍可调用 `dispatch.mjs` 或 `run-agy.mjs` 嵌套派发。只给 `codex` 子进程加这个变量不影响认证，但改变 `run-codex.mjs` 的子进程环境。
   - 防递归检查只在 `run-agy.mjs` 与 `dispatch.mjs` 入口：`run-codex.mjs` 与 `run-batch.mjs` 行为不变，不检查 `FABLE_LANE_ACTIVE`，`agy` 的 shell 直接调用它们不受拦。
   - 冷却只覆盖经 `dispatch.mjs` 的 `codex` 派发：直接调用 `run-codex.mjs` 不受冷却约束，因为 `run-codex.mjs` 行为不变（决策 2 第 5 项）。
   - 无宿主计划模式的场景通过 `AskUserQuestion` 拍板，无 `plan-gate.py` 机械检查。
   - `routing-profile.md` 登记 Gemini 并把 GPT 换成 `gpt-6.3-astra` 后为 `4,961 / 5,200` 字符；再加内容要先紧缩，或由椰椰决定调整上限。

## 复盘条件

7.1.0 发布后两周或累计 `30` 个存在交付物编辑的交互会话（先到为准），用修复后的 `scripts/audit-telemetry.py` 复盘：

1. 包含独立后端模块的新功能在发出带分工表方案或拍板后，仍绕过 `codex` 车道 `worker` 由主代理直接写完 `≥ 2` 次 → 评估加强分工表与验收一致性联动检查或单票极简引导。
2. `edit_gate` 拒绝一次后，模型同一条用户消息内仍未补写 `Unit:` 行而直接触发第二次写入放行 `≥ 3` 次（不含记为误拒的） → 重议「每条用户消息只拒绝一次」放宽幅度。
3. 小改被 `edit_gate` 误拦并经椰椰标记为干扰 `≥ 3` 次 → 复核豁免路径清单与放行条件。
4. `run-agy.mjs` 在盲双轨或文案顾问期间触发 `unexpected_diff` `≥ 1` 次，或主代理事后在工作区发现 `agy` 经 `run_command` 写入 `≥ 1` 次 → 人工核查写入来源，并评估是否恢复运行前的恢复点或工作区隔离。
5. `agy` 出现 `"violation of Terms"` 或 `"PERMISSION_DENIED"` 账号风控报错 `≥ 1` 次 → 立即停用 `agy` 车道并交椰椰裁决。
6. `agy` 盲双轨因单次耗时过长被椰椰打断 `≥ 2` 次，或四栏合并中「采纳 Gemini」连续 `5` 次为空 → 复议盲双轨触发门槛、默认拨盘或性价比。
7. 主线程改了交付物、会话结束时却没有插件 `advisor` 回执的会话中，经抽查属正确性关键改动的 `≥ 3` 个 → 评估在回执门加机械检查（决策 13）。
8. `edit_gate` 记为误拒（`false_positive: true`）的次数 `≥ 10` → 评估在判断卡规定判断行先于写入单独发出（决策 6）。

## 决策门核对

本 ADR 引入四阶段泳道、`agy` 新车道、路由档案公共结构变更及新的首次写入 `PreToolUse` 关口，推翻 ADR 0039「大方案盲双轨未采纳」，属于决策类型门（架构 / 公共接口 / 推翻既定方案）。Claude 独立规格草案已先经一轮顾问核查（并吸纳其指出的首次写入强制点、账号停用交用户、补齐 `agy` 只读实测、Gemini 置 `advisor` 格末位四条意见）；当前统合定稿状态为 `proposed`，本 ADR 的方案级决策门由 Claude 与 Gemini 盲双轨、四栏合并和椰椰拍板完成。Claude 会话另按宿主工具自己的说明做过一次核查，所提四项已落实：工单 02 依赖补上探针 3 的 `agy` 事件一项；`real_tree_changed` 与 `isolation_mode` 纳入决策 9 的复盘统计与复盘条件 4（2026-12-12 精简时随隔离与快照一起删去）；规格「计划」补上 `Unit:` 分工表；同名与相对链接核对通过。2026-12-12 椰椰审定本文与配套工单，本 ADR 转为 `accepted`，进入工单 01 探针实施。同日探针完成：探针 2 的结果不在 A3 的两个分支内，同一条消息里的判断行无法在钩子里读到，与决策 6 原写的要求冲突；这两项改变既定方案，均由椰椰拍板（决策 6）。

2026-12-12 椰椰把 `agy` 运行器改为精简方案（决策 2，工单 07），属推翻既定方案：主代理两次咨询宿主 `advisor`，第一次在椰椰选「精简」时，第二次在新会话按椰椰的第二次指示删去内容哈希快照与机密变量黑名单之前；两次结论都是按椰椰的范围推进，控制在一份契约、一轮验收内。

## 2026-12-19 追记：编辑关口一直拒绝，以启动目录定根

[ADR 0048](./0048-gate-scope-and-non-git-runners.md) 修订决策 6，随 7.3.0 发布：
- 「每条用户消息硬拒绝一次」改为一直拒绝：删除首拒锁和 `~/.fable-advisor/edit-gate/` 标记文件，判断范围内没有合格判断行、也没有获批方案时，每次写入都拒绝（ADR 0048 决策 4）。
- 豁免以启动目录为根，协调路径补上 `.agent-discuss/`、`docs/adr/`、`docs/agents/` 和根目录下的 `CONTEXT.md`、`AGENTS.md`、`CLAUDE.md`（ADR 0048 决策 1、2）。
- 判断行解析放宽（ADR 0048 决策 3）；人工排队消息开始新的判断范围（ADR 0048 决策 5）。

「同一条消息里的判断行」一条不变。复盘条件 2 随首拒锁删除而失效。

## 2026-12-21 追记：方案关口删除，编辑关口改为提醒，盲双轨可选，场景只留三个

[ADR 0050](./0050-shrink-function-surface-reminders-not-refusals.md) 随 7.4.0 发布：
- 决策 3：盲双轨是可选做法，主代理判断值得做或椰椰点名时才做；合并时说明哪些一致、采纳了哪些、排除了哪些、还有哪些分歧，不要求四个标题和回执哈希。同一问题两次失败时，请一位上下文干净的 `advisor` 复核诊断，不设 `check` 场景（ADR 0050 决策 17、21）。
- 决策 4：界面文案评审不设 `ui-copy` 场景，需要时在只读契约里提出（ADR 0050 决策 9）。
- 决策 5：路由档案核对与机械校验整体删除，不扩展到 `agy` 车道（ADR 0050 决策 5）。
- 决策 6：`plan-gate.py` 删除；`edit-gate.py` 改为写入之后的判断行提醒 `judgment-reminder.py`，提醒一次，不拒绝写入（ADR 0050 决策 1、2）。
- 决策 7：方案拍板的触发条件不变，批准用宿主的选择题取得；第 3 层验收按风险触发（ADR 0050 决策 16、18）。
- 决策 12：场景只留 `plan`、`review`、`work`，场景文件带 `mainstay_dial`、`crux_dial` 两档默认拨盘，去掉 `max_rounds`；`work` 场景没有验证命令时照常运行并写明（ADR 0050 决策 6、7、8）。
