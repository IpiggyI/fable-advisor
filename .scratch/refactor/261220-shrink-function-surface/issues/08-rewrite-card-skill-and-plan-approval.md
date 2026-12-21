# 08 — 判断卡、技能正文与方案拍板文档

Status: resolved

Blocked by: 03, 04, 05, 06, 07, 11

依据：[规格](../spec.md)实现决定第 22 至 28、30、32 条；决策记录 0050。

## 要做什么

把新规则写进判断卡、技能正文和方案拍板文档，并删掉描述已删除部件的句子。这三份是新规则的文字，没有落盘参照，由主代理自己写并先落盘，工单 09 以它们为参照。

- **判断卡。** 判断行改成写给椰椰看的一句话，派发时带角色、档位、型号和强度；写明两种提醒的读法（提醒只出现一次；看到之后改派或处理，或用一句话说明原因后继续；不需要为它补写或重写判断行）；去掉路由行；方案拍板写明批准走选择题和打字回答的读法；声明增加分工声明；自写改动的验收改成规格第 25 条；`mainstay` 档 `explorer` 的派发写法按工单 07 的代理文件改写；默认值的载体是判断卡时，写上六个默认拨盘。字符数不超过 3,000。
- **技能正文。** 删除路由行、依据种类表、超窗例外说明、竞速、交接车道、其他宿主和批次调度器的内容；编辑关口和收尾关口的句子按工单 11 的两个提醒改写；运行器规格的说明按工单 04 改写（`role`、`tier` 是标签，实现类可以不带验证命令，留下的三类拒绝）；改写评审触发、交回三项、声明、决策类型门的去向；并行规则里留下「并发写入要隔离」「合并之后再验证」。技能描述与判断卡的决策类型门清单保持一致。
- **方案拍板文档。** 删除方案关口的格式检查、界面文案评审场景、`check` 场景、轮次上限、批次调度器的内容；盲双轨改成可选做法；派发命令的说明按工单 04、06 的实际参数改写。
- 三份文档的中文孪生同步。

## 验收标准

- [x] 规格第 22 至 28 条的每条规则都能在这三份文档里找到对应的句子，没有互相矛盾的地方。
- [x] 三份文档里检索不到已删除或已改名部件的名字：`Route:`、`route gate`、`edit gate`、`receipt gate`、`plan-gate.py`、`max_rounds`、`--scene check`、`ui-copy`、`run-batch`、`race.md`、`handoff`、`lanes-other-hosts`。
- [x] 三份文档里没有一句话把判断行、路由或回执写成某个动作的前提；两个提醒都写成「提醒一次，之后由主代理判断」。
- [x] 判断卡不超过 3,000 字符；技能正文和方案拍板文档不超过现有上限，上限没有上调。
- [x] `python3 tests/test_session_start.py`、`test_context_budget.py`、`test_gate_list_parity.py`、`test_shipped_wording.py`、`test_zh_mirror.py` 通过。

## 备注

规则文字没有可执行的校验器，第一条验收靠逐条对照。

## Comments

- 2026-12-21：主代理自己写（规则文字没有落盘参照）。判断卡 2,996 字符；`SKILL.md` 25,724 字符（上限 26,000，含工单 09 和 10 期间的改动）；`plan-gate.md` 4,962 字符（上限 5,000）；上限都没有上调。探针甲、乙都通过，默认拨盘写在代理文件里，判断卡不列六个拨盘。为压进 3,000 字符，判断卡删掉了「Units may mix」半句、取值修改的例子「max output 16k to 128k」和默认第 1 条的「first GPT candidate」（`--scene work` 的场景文件已带默认拨盘）。`tests/test_session_start.py` 的路由断言改为：判断卡点名 `fable-advisor:explorer-mainstay`、该代理文件存在、判断卡里没有 `Route:`；把判断卡改回 `explorer-md` 时这条测试失败，已还原。「合并之后再验证」写进并行规则的隔离一条（覆盖工作树契约的宽检查在合并之后跑）；「并发写入要隔离」原文保留。五项检查：`test_session_start` 12/12、`test_context_budget` 6/6、`test_gate_list_parity` 10/10、`test_shipped_wording` 57/57、`test_zh_mirror` 21/21。检索词在六份文件里都没有命中。
- 2026-12-21：验收标准第 1 条逐条对照（规格第 22 至 28 条，外加第 30、32 条）：
  - 22 判断行：判断卡「Judgment line」「Reminders」；`SKILL.md`「Harness mechanics」的「Reminders」段、「Routing」的「The dispatch line」段；首轮准入规则在「Stage 1」，原文不变，依据种类表已删。
  - 23 方案拍板：判断卡「Plan approval」；`plan-gate.md`「Approval」。
  - 24 盲双轨：`plan-gate.md`「Classes」的「Decision plan」和「Blind dual track」第 4 步；`SKILL.md`「Decision-type gate」。
  - 25 评审触发：判断卡「Review」；`SKILL.md`「Verification」第 3 层、「Cost discipline」第三段、「Escalation」R1 的自己收尾一句；`plan-gate.md`「Gate items during execution」第四项。对照时发现「Re-routing」仍允许把用户点名的跨厂商车道换掉，与第 25 条冲突，已在英文和中文孪生里补一句「用户点名的车道或厂商从不替换：停下来告诉用户」。
  - 26 交回：判断卡「Review」末句；`SKILL.md`「Verification」的「Hand-back」段；`plan-gate.md`「Dispatch command」摘要一项。
  - 27 声明：判断卡「Declarations」；`SKILL.md`「Declarations」。
  - 28 决策类型门：判断卡清单不变；`SKILL.md`「Decision-type gate」第二段；`plan-gate.md`「Gate items during execution」。
  - 30 删除的文档：`SKILL.md` 车道表和「Harness mechanics」；`plan-gate.md` 末项（界面文案评审和诊断复核没有专用场景）。
  - 32 中文孪生：三份孪生同步。
- 2026-12-21（工单 10 验收说明书时）：`SKILL.md`「Runner specs」段把三种拒绝写成 `dispatch.mjs` 和各运行器都做。按代码改为：车道内再起车道由 `dispatch.mjs` 和 agy 运行器检查，codex 运行器不检查（7.3.0 已是如此）；中文孪生同步。
