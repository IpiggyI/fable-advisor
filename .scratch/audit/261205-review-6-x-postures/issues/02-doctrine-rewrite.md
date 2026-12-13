# 02 — 准则散文改写

Status: resolved

上游：[spec](../spec.md)；[ADR 0038](../../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 1、6–9、11–14、19、20 有约束力；[ADR 0039](../../../../docs/adr/0039-review-severity-and-mechanical-checks.md) 决策 1–3、6 有约束力。依赖工单 01 契约 A（判断卡）验收通过。执行者：同模派发（`AGENTS.md`「Delegation boundary by artifact class」）。

## 契约

**Objective**：改写编排技能的准则散文。三类清单（委派默认、`explorer` 判据、决策门清单）以判断卡为唯一规则源。验收标准：

1. **`SKILL.md` 第 3 行描述**按 ADR 0038 决策 6 收窄：
   - 保留三项触发：要求编排或委派；即将派发、续派或验收子代理或车道（`mainstay` 档 `explorer` 除外）；派插件 `advisor`。
   - 删除「without a posture instruction」那项与「before wide reading」那项。
   - 保留决策门五项的触发抄本，供不执行钩子的宿主使用。
   - 新建 `tests/test_gate_list_parity.py`：判断卡与技能描述两边都必须出现门清单五项各自的关键词（architecture、migration、API、refactor；overturning 或 reversal；public interface 或 cross-module dependency；relaxing acceptance 或 relaxed acceptance；failing twice）。任一边缺失时测试失败。
2. **开头段与「Cost discipline」：**
   - 第一原则第三句改为 ADR 0038 决策 8 的写法。
   - `explorer` 判据那句改为指向判断卡。
3. **「Posture」：**
   - 选择器按决策 7 改写：声明的三种来源；工作流技能与任务件不声明姿态；没有声明时按判断卡逐单元判断。
   - 声明「全程编排」时适用现行编排规则；声明「这次自己做」时，该声明压过冲突的默认。
   - 「Posture is relative to a dispatch」一段保留。
4. **「The delegation boundary — by artifact class」**只在声明的编排姿态下生效。
5. **升级梯 R1 与「Rework tickets」：**
   - 加入决策 9 的收尾修补与改道步骤。
   - 返工票只承载 `blocking` 发现（ADR 0039 决策 2）。
6. **「Upstream task artifacts」**扩展为所有磁盘材料按路径和章节锚点引用（决策 12）。
7. **「Plan before the first dispatch」：**
   - 条件改为两份以上相互依赖或并发的契约（决策 11）。
   - 单份契约不需要任务件。
   - 没有任务件时，批次检查结果登记在给用户的回复里。
8. **并发隔离按决策 13 改写。** 范围包括 `SKILL.md` 计划的隔离项，以及 `runners.md`、`lanes-claude-code.md` 的并发句。内容是：
   - 共用工作区的四个条件；
   - 共用期间主代理不在该工作区做 git 提交、暂存、切分支；
   - 验收读车道 Files 的限定路径差异，不信回执的 `changed_files` 与 `no_diff`。
9. **「Decision-type gate」**一节改为指向判断卡里的清单，保留决策形状、验收形状、「Act on the verdict」等规则，不复写清单与排除项；写明决策咨询在宿主有自带 `advisor` 工具时用它，验收形状与跨厂商意见派插件 `advisor`（ADR 0038 决策 20）。
10. **「Verification」：**
    - Tier 3 加上正确性关键的自写差异（决策 8）。
    - 审查发现分 `blocking` 与 `suggestion`，含触发路径要求与后果清单（ADR 0039 决策 1）。
    - 同一份改动最多审两轮，之后交用户（ADR 0039 决策 3）。
    - 验收拨盘由路由档案「Advisor mapping」决定（工单 04 加高风险行）。
11. **「The delivery contract」一节**加入「要一起改的同类」（ADR 0039 决策 6）：搜齐并列同类；要改的写进 Objective 与 Files；不改的写进 Constraints 并附理由。
12. **`lane-preamble.md` 第 1 行**改为：判断卡与委派默认不约束车道自己的契约，车道实现自己的契约。委派深度规则不变。
13. **`lane-preamble-report.md` 第 5 行**改为：`advisor` 的每条发现标 `blocking` 或 `suggestion`，`blocking` 写出触发路径。
14. **`plugin/agents/advisor-l.md`、`advisor-md.md`、`advisor-h.md`、`advisor-xh.md` 的裁决格式**改为：每条发现标级别；只有 `suggestion` 时裁决为 `ACCEPT`。
15. **`lanes-cursor.md` 与 `lanes-other-hosts.md`：**
    - `lanes-cursor.md` 第 10 行的「in the orchestrating posture」改为声明的编排姿态。
    - `lanes-other-hosts.md` 写明：宿主不执行插件的 `SessionStart` 时，加载技能后先读 `delegation-card.md`。
16. **以上每个文件的 `docs/zh/` 孪生同步。**
17. **遵守 `AGENTS.md`「Wording of shipped text」与「Canonical notation」。**

**Files**：
- `plugin/skills/orchestration/` 下：`SKILL.md`、`runners.md`、`lanes-claude-code.md`、`lanes-cursor.md`、`lanes-other-hosts.md`、`lane-preamble.md`、`lane-preamble-report.md`。
- `plugin/agents/` 下：`advisor-l.md`、`advisor-md.md`、`advisor-h.md`、`advisor-xh.md`。
- 以上文件的 `docs/zh/` 孪生。
- 新建 `tests/test_gate_list_parity.py`。

**Interfaces**：
- 路由行格式与 `route-gate.py` 的解析不变。
- `delegation-card.md` 不改；发现它缺条目时，作为契约缺口上报。
- 路由档案不改（工单 04）。

**Constraints**：
- 不删减机械检查守住的规则，删减属于工单 03。
- 不改 `README.md`、`plugin.json`（工单 06）。

**Verification**：
- `python3 tests/test_zh_mirror.py`；`python3 tests/test_shipped_wording.py`；`python3 tests/test_route_gate.py`；`python3 tests/test_gate_list_parity.py`。
- `grep -rn "existing upstream task artifact" plugin/ docs/zh/` 无命中。
- `grep -rn -i "posture" plugin/` 与 `grep -rn "姿态" docs/zh/` 的每个命中都与决策 7 一致：它们说的是声明的姿态或「Posture is relative to a dispatch」，没有一处在讲按任务件选择。

## Comments

- 2026-12-05 第一轮验收：插件 `advisor`（codex 车道报告模式，`gpt-6.2-sol[medium]`）结论 `ACCEPT-WITH-REWORK`。第 1–4、6–7、11–13、15–17 项通过；第 5、8–10、14 项有阻断，已发返工票（同一会话第 2 次）。主代理据此做了两项调整：
  - Files 扩展：加上 `plugin/agents/explorer-md.md`、`explorer-h.md`、`explorer-xh.md` 及其 `docs/zh/agents/` 孪生。理由是它们的描述复写了 `explorer` 判据，违背判断卡唯一规则源（ADR 0038 决策 5），而本工单要的结果就是判断卡唯一。
  - 定了一条规则：高风险验收的 `crux` 路由用 `basis=user-declaration`，`ref` 引用路由档案的高风险验收行。理由是这一行是椰椰声明的取值；路由行格式、依据种类和 `route-gate.py` 都不改。
- 2026-12-05 验收通过。返工一轮后四组阻断都已修好，由主代理逐项读行核对：
  - R1 和 `suggestion` 的自修限于没有声明编排姿态时（`SKILL.md:107`、`:139`）；
  - `runners.md:11` 和 `lanes-cursor.md:16` 与共用工作区的四个条件一致；
  - 验收时连同 `git status --porcelain -- <Files>` 列出的新文件一起读（`SKILL.md:151`、`:171`）；
  - `advisor-{h,md,xh}` 和 `explorer-*` 改为指向判断卡；
  - 高风险验收的依据写进 `SKILL.md:89`；
  - 自写差异以主代理的验证输出代替回执；
  - 有 `blocking` 发现时裁决不能是 `ACCEPT`。

  检查结果：`test_zh_mirror` 20/20、`test_shipped_wording` 53/53、`test_route_gate` 45/45、`test_gate_list_parity` 10/10（车道已确认任一边删掉关键词时会失败）、`test_session_start` 8/8。`test_runner_contract` 的 `idle diagnostic` 又间歇失败一次，同工单 04 的记录。留给工单 03 和 06：`plugin.json:4` 的姿态描述（工单 06）。
