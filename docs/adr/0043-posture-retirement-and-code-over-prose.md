# 0043 — 「姿态」与「架构师」退役；意图能写成代码的不写散文；回执加 `reason` 与 `next_action`；runner 检查续用窗口

- **Status**: accepted（2026-12-06 椰椰确认 `.scratch/audit/261205-review-6-x-postures/review.md` 第九节；未发布，并入 7.0.0；决策 10 的上限定法与数值、「未采纳」第 2 条已被 [ADR 0044](./0044-code-over-prose-round-two.md) 修订）
- **Date**: 2026-12-06
- **影响范围**:
  - 运行时 md：`plugin/skills/orchestration/` 下 `SKILL.md`、`delegation-card.md`、`runners.md`、`lanes-claude-code.md`、`lanes-other-hosts.md`、`handoff-lane.md`、`lane-preamble.md`、`lane-preamble-report.md`；`plugin/agents/*.md`；以上的 `docs/zh/` 孪生。
  - 代码：`plugin/hooks/route-gate.py`、`plugin/hooks/receipt-gate.py`、`plugin/scripts/run-codex.mjs`、`plugin/scripts/routing-profile.mjs`、`plugin/scripts/run-batch.mjs`。
  - 清单与说明：`plugin/.claude-plugin/plugin.json`、`.claude-plugin/marketplace.json`、`README.md`。
  - 测试：`tests/test_runner_contract.py`、`tests/test_route_gate.py`、`tests/test_receipt_gate.py`、`tests/test_routing_profile_parity.py`、`tests/test_batch_scheduler.py`，新增 `tests/test_context_budget.py`。
  - 协调件：`CONTEXT.md`、`AGENTS.md`、`docs/agents/issue-tracker.md`。
- **关联**: 修订 [ADR 0038](./0038-per-unit-delegation-judgment.md) 决策 7 的用语（行为不变）；修订 [ADR 0014](./0014-role-pool-posture.md) 留下的「姿态」「架构师」两个词；修订 [ADR 0030](./0030-global-plan-route-gate-reuse-window.md) 决策 9（恢复按文件的字符上限，只覆盖主会话加载路径上的文件）；接续 [ADR 0039](./0039-review-severity-and-mechanical-checks.md) 决策 5（机械检查守住的规则从散文删掉）；按 [ADR 0040](./0040-prose-delegation-by-on-disk-reference.md) 分工；补记 [ADR 0042](./0042-drop-grok-cursor-prune-codex-window.md) 遗留的 `readonly: true`。任务件：[工单 10](../../.scratch/audit/261205-review-6-x-postures/issues/10-posture-retirement-and-text-diet.md)。

## 背景

7.0.0 发布前，椰椰提出三项问题：技能文本里仍有大量「姿态」描述；插件文字过多（随包 md 113,239 字符，6.7.0 为 102,738 字符；`SKILL.md` 与 `runners.md` 各涨约 31%）；发布前要按 [`docs/agents/session-residue-audit.md`](../agents/session-residue-audit.md) 审计开发内容。他给出精简思路：尽量用可执行代码、类型、linter 与测试替代面向代理的非结构化文本，再用实证证明哪些文本配得上上下文窗口；意图清楚的用代码表达。

主代理（Claude）与跨厂商评审（Gemini 4 Carbon High）分别审过，结论记在 `review.md` 第七、八节，合并定案在第九节。

## 决策

1. **文字的执行分工按 ADR 0040。** 本任务没有磁盘参照源的英文正文（运行时 md、agent 文件、清单描述、相关测试的对齐）由主代理亲写。英文正文落盘后，`docs/zh/` 孪生与 `README.md` 的同步是一对一的有源改写，经同模派发交给 `worker`。

2. **「姿态」与「架构师」退役，行为不变。** 7.0.0 没有声明时按工作单元判断，这个词只剩一条例外，却占着技能描述、标题和独立一节；「实现姿态」只是「这次自己做」这条用户指令；执行侧前言用 Posture 标注权限边界，`agents/*.md` 叫它 authority boundary，一个概念两个名字。
   - 运行时文字只保留两句声明原话：「orchestrate throughout」（交付物只经 `worker` 修改，产物类别边界生效）与「do it yourself this time」（主代理直接改交付物，压过与之冲突的委派默认）。`SKILL.md` 的 Posture 一节改为 Declarations，只写两句声明各自的效果、三个来源（本会话里的用户、派发方的契约、仓库指令文件），以及工作流技能与任务件不是声明。
   - 两份执行侧前言的首段标签由 `**Posture.**` 改为 `**Authority.**`，中文孪生为 `**授权边界。**`。
   - 主代理只用「主代理」一个名字；`plugin.json` 的关键词去掉 `architect`。
   - `CONTEXT.md` 把姿态、编排姿态、实现姿态、架构师改为 `_Avoid_`，新增「声明」与「授权边界」两个词条。

3. **意图能写成代码的不写散文。** 随包文字逐句按以下口径处理：
   1. 有检查守住、拒绝信息写明了改法的规则：删去散文，最多留一句指向守它的检查。
   2. 只在某个事件发生时才需要的确定性指引：由代码在那个事件发生时输出（回执的 `next_action`、拒绝信息），散文删去。
   3. 同一条规则在几个文件里重复：只留规则真正起作用的那一处，其余改为指针或删去。
   4. 部署读者不据以行动的事实（台账字段、内部时序、维护者约定）：移到 `README.md` 或 ADR；已有承载就直接删。
   5. 写不成代码的判断（委派默认、交付契约、首轮选档、三层验收与阻断定义、升级梯归因）保留。拿不准的段落按实证（决策 9）处理：很少被触发的移进按事件读取的文件，并在 `SKILL.md` 留一行指针，写明触发事件与文件名。

4. **拒绝信息写明改法（C1-1）。** `route-gate.py`、`run-codex.mjs`、`routing-profile.mjs` 与 `run-batch.mjs` 的拒绝或校验失败信息写明下一步怎么改：要抄的合法取值、要补的字段、要改成的写法。范围覆盖工单 03 因「拒绝信息不说明怎么改」而保留的规则。信息写到位之后，`lanes-claude-code.md` 的对应散文按决策 3 第 1 条删减。

5. **回执加 `reason` 与 `next_action`（C1-2）。** `run-codex.mjs` 的回执新增两个键，`receipt_version` 不变，因为现有读者只读已有键：
   - `reason`：失败原因的一句话，`spec_invalid` 的原因不再只写进 stderr；`complete` 时为 `null`。
   - `next_action`：按 `error_class` 给出的固定处置；`complete` 时为 `null`。
   `runners.md` 第 4 节的逐类说明按决策 3 第 2 条缩短。

6. **runner 检查续用窗口（C1-3）。** `routing-profile.mjs` 解析路由档案「Session reuse windows」一节的 `codex lane` 条目（现值 1 小时）。spec 带 `resume_session_id` 时，`run-codex.mjs` 在 `<cwd>/.fable-advisor/receipts/*.json` 里找 `codex_session_id` 等于它、`lane_finished_at` 非空的回执，取最新一条。找不到这样的回执，或距今超过窗口，而 spec 没有非空的 `allow_stale_reuse_reason`，就判 `spec_invalid`；`reason` 与 `next_action` 同时写出两种改法：去掉 `resume_session_id`，开新会话并携带缺陷、原契约、上一份报告与回执；或者在 `allow_stale_reuse_reason` 里写 `SKILL.md`「Session reuse」要求的超窗说明。`allow_stale_reuse_reason` 加入 spec 键表并写进回执。理由：时间来源（`lane_finished_at`）和窗口值都在磁盘上，判断是确定性的；找不到回执按「未知时间算超窗」处理，与 `SKILL.md` 一致。

7. **两个路由档案解析器锚定同一个标题（C1-4）。** `routing-profile.mjs` 改为从 `## Claude Code candidates` 开始找表，与 `route-gate.py` 和 `tests/test_session_start.py` 一致。

8. **报告模式只接受 `advisor`（C1-5）。** `run-codex.mjs` 报告模式的合法角色由 `explorer`、`advisor` 收紧为 `advisor`。路由档案的 `explorer` 行没有 GPT 候选，报告模式的 `explorer` 规格本来就会被 `validateRoute` 拒绝；收紧后拒绝信息直接说明原因。

9. **实证决定剩下的文字（E1）。** 用 6.x 现有的会话记录、回执与台账统计各段规则的触发次数，结果脱敏后写进任务件，作为 D2 删减与迁移的依据。阈值在统计之前定好并写明理由。7.0.0 发布后，ADR 0041 的台账与复盘脚本给出遵守率，作为以后各轮删减的依据。

10. **主会话加载路径上的文件设字符上限（D2）。** 新增 `tests/test_context_budget.py`，为 `SKILL.md`、`runners.md`、`lanes-claude-code.md` 与 `routing-profile.md` 设字符上限，取 D2 定稿后的实测值加少量余量；判断卡的 3,000 字符上限不变。上调任一上限要同时改测试并在 ADR 里写明理由。定稿上限：`SKILL.md` 30,500，`runners.md` 29,900，`lanes-claude-code.md` 7,200，`routing-profile.md` 5,200（各为实测值加约 3%）。326a25d 先按插件内部第 3 层复核之前的实测设过 `runners.md` 29,100 与 `lanes-claude-code.md` 6,900；复核找出的限定（Windows 停止路径、报告模式优先级、续用窗口的回执规则、批次标记交接、路由门引言与规则 3、7）补回后，按定稿实测重设。理由：ADR 0030 决策 9 取消词数预算之后，两版之间 `SKILL.md` 涨了约 31%，没有任何检查提示。

11. **回执门的提示语可直接执行（C1-6）。** `receipt-gate.py` 的阻断提示把完整的 runner 命令放进一个代码片段，`<plugin-root>` 由钩子按自身位置展开；模块文档字符串去掉「it is not the primary check」这句无对照对象的比较。

12. **`readonly: true` 从四个 `advisor-*.md` 删除。** 它是 ADR 0010 为 Cursor 加的，当年实测在 Cursor 的插件兼容路径上无效；ADR 0042 移除 Cursor 后，这个键没有读者。Claude Code 不读它，只读由 `tools` 白名单保证。

13. **版本仍为 7.0.0。** 说明书 `docs/manuals/7.0.0.html` 在本 ADR 的改动、测试与跨厂商终验完成后，由另起的小工单重写。

## 未采纳

- **在 runner 里按会话编号计数、强制返工上限**（第九节写作「第 2 次返工必须切换型号或车道」；现行规则是同一会话至多三次尝试，之后开新会话）：前置校验失败的 `spec_invalid` 回执在 CLI 启动前就带着 `codex_session_id`（`run-codex.mjs:954`），同一会话里合法的新工单也共用同一个编号，单纯计数会误杀。返工上限仍由 `SKILL.md` 的规则约束。
- **拦截 Bash 轮询循环的 `PreToolUse` 钩子**：本仓库的维护命令里就有 `grep … run-codex.mjs | while read` 这类写法，误拦风险高，收益只是一段散文。
- **把 spec 写成独立的 JSON Schema 文件**：runner 不按它校验，它会成为第二份事实来源。
- **在 `SendMessage` 上检查续用窗口**：要在消息里新设一种例外写法。
- **从回执里去掉恒为 `null` 的 `fallback_reason`**：测试要求它常驻，便于结构对齐。

## 已知缺口

- 续用窗口检查只看 `--cwd` 下的回执。隔离契约的回执由调度器复制回主工作目录，在主工作目录续用能找到；在工作树里续用而回执不在那里时，会被判超窗，需要填 `allow_stale_reuse_reason` 或开新会话。
- `next_action` 是固定文本，不读具体失败内容；具体原因在 `reason` 与验证日志里。

## 决策门核对

本 ADR 推翻原定的「7.0.0 按定稿发布」计划，并新增回执字段与 runner 校验（API 形状），属于决策类型门。2026-12-06 会话内的顾问工具审过两次：第一次在写评审报告之前，意见（先报告再成批改、执行关卡、审计覆盖缺口、姿态方案可核对）已并入 `review.md` 第七节；第二次在第三层定案之前，意见（第三层收窄、D1 按工单 03 口径重分、提交授权、说明书暂缓、实证的两道防护）记在第七节第 7 小节。跨厂商评审（Gemini 4 Carbon High）的意见记在第八节。椰椰在第九节确认最终范围，包括采纳 C1-1 至 C1-6 与五项否决。
