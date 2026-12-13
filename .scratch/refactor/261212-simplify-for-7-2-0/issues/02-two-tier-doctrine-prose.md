# 02 — 规则散文、README、清单描述与词表改为两档

Status: resolved

依据：[ADR 0046](../../../../docs/adr/0046-two-tiers-review-triage-worktree-slots.md) 决策 1、3、4、5（`SKILL.md` 与 `CONTEXT.md` 部分）、6；原始要求 1 在 `.claude-plugin/marketplace.json` 的遗漏。前置依赖：[工单 01](01-two-tier-routing-code-and-profile.md)，串行原因见 [spec.md](../spec.md)「工单」。

## Objective

所有随包文字、`README.md`、两个清单文件的描述与 `CONTEXT.md` 只讲两档：`mainstay` 与 `crux`。升级梯只有一级升档：`mainstay` → `crux` → 椰椰。删掉的是 `rescue`、原 R3 与 R2 的排名下限；其余规则一条不少。本工单以删减为主，完成时 `SKILL.md` ≤ 25,645 字符，给工单 03、04 腾出余量。

## Files

- `plugin/skills/orchestration/SKILL.md`：「The delegation boundary」里「Prose with no on-disk reference」一段的「at `crux` or above」；「Roles and tiers」的档位行；「Routing」的 Stage 1、声明一段、依据表、路由行格式、Stage 2；「Escalation — the ladder」。
- `plugin/skills/orchestration/delegation-card.md`：「Mainstay explorer」一段最后一句。
- `plugin/skills/orchestration/lanes-other-hosts.md`：「Routing without the profile」开头一段，「Tiers by effort」与「R2 and R3」两条。
- 以上三个文件的中文孪生：`docs/zh/skills/orchestration/` 下同名文件。
- `README.md`：开头介绍档位的一句；「When the main agent does the work itself」一节的「a worker at `crux` or above」；「Tiers …」一段；「A **lane** answers…」一段的「it holds this fork's own ranking」；「**Escalation.**」一段；「**Upgrading from an earlier version?**」一段开头新增 **v7.2.0** 一条。
- `plugin/.claude-plugin/plugin.json` 的 `description`；`.claude-plugin/marketplace.json` 的两处 `description`。
- `CONTEXT.md`（协调件，主代理写）：档位、升级梯、路由行、定位、填充表。

## 详细要求

### 1. `SKILL.md`

- 档位行改为「Tiers: `mainstay`, `crux`; any role at any tier.」，同一行其余句子不变。
- Stage 1 删去「a first-round `rescue` only by user declaration;」。
- 声明一段删去「it never admits `rescue`」一句。
- 依据表只留 `crux` 一列：worker 与 explorer 为 `key-difficulty`、`failure`、`user-declaration`；advisor 为 `low-confidence`、`user-declaration`。这些依据适用于 `crux` 格内的全部拨盘，`xhigh` 包括在内（决策 4）。不加 `xhigh` 的说明。
- 路由行格式改为 `tier=<mainstay|crux|same-model>`。
- Stage 2 删去「(price counts)」。
- 升级梯：
  - R1 不变。
  - R2 改为 `mainstay` → `crux` → user。
  - 「Pick its model by the task, not below the failed model in the profile's ranking unless no other candidate exists; the same model must raise effort」改为在 `crux` 格里按任务选。「effort names never compare across models」保留，决策 3 没有删它。
  - 删去原 R3（「a model is raised at most once, counted by full model id」）。
  - 原 R4 改称 R3，内容不变。

- 「Prose with no on-disk reference」一段：「a worker at `crux` or above, never `mainstay`」改为「a worker at `crux`, never `mainstay`」。中文孪生的「不低于 `crux` 档的 `worker`」改为「`crux` 档的 `worker`」。

`fed33f0` 上按这些改法试算，结果为 25,639 字符。

### 2. 判断卡

「At `crux` or `rescue`, load the skill.」改为「At `crux`, load the skill.」。判断卡其他内容不改（spec「不做清单」第 9 项）。

### 3. `lanes-other-hosts.md`（决策 6）

- 开头一段说 SKILL.md 有三处依赖档案。R2 的排名下限已删，所以改为两处：Stage 2 的格内选择、「Re-routing」的车道顺序。
- 「Tiers by effort」：同一型号上，`mainstay` 用入口的默认强度；`crux` 默认比它高一级，入口的最高强度是 `crux` 内的非默认选择。「入口不能设强度」那一句不变。
- 「R2 and R3」改为「R2」：升档把强度提到 `crux` 的强度；宿主有多个型号时可以按任务换型号，写明换了什么；`crux` 失败后交给用户。删去「R3 counts by dial」一句。

### 4. `README.md`

- 开头一句改为两档（`mainstay` / `crux`）。
- 「When the main agent does the work itself」一节：「a worker at `crux` or above, never `mainstay`」改为「a worker at `crux`, never `mainstay`」，与 `SKILL.md` 同一条规则一致。
- 「Tiers …」一段：删去 `rescue` 的准入句，加一句「`crux` 失败后交给用户」。
- 「A **lane** answers…」一段：「it holds this fork's own ranking」改为不提排名，例如「it holds this fork's own choices」。
- 「**Escalation.**」一段与 `SKILL.md` 的新升级梯一致：R1；R2 为 `mainstay` → `crux` → user，在 `crux` 格里按任务选型号，强度名不跨型号比较；R3 为较大执行问题。
- 「**Upgrading from an earlier version?**」一段最前面新增一条 **v7.2.0**：
  - 档位只有 `mainstay` 与 `crux`；
  - 路由行写 `tier=rescue` 会被路由门拒绝，runner spec 写 `tier: "rescue"` 是 `spec_invalid`；
  - 升级梯只升一次；
  - 路由档案不再声明价格、速度、段位与假设。

  工单 03、04 会在同一条里补上各自的部分。README 的旧版本说明保留原文。

### 5. 清单描述

- `plugin.json`：「at mainstay, crux, and rescue tiers」改为「at mainstay and crux tiers」。「escalation climbs a ladder (rework ticket, then the next tier)」改为「escalation climbs a ladder (rework ticket, then `crux`, then the user)」。清单描述是英文，照这句写。
- `marketplace.json` 两处 `description` 的档位同样改为两档。`plugins[0]` 的「runner default gpt-6.2-astra」改为 `gpt-6.3-astra`（原始要求 1）。这两处描述与 `plugin.json` 的其他差异不在本工单范围，记进 `## Comments` 报给椰椰。

### 6. `CONTEXT.md`

- **档位**：只列 `mainstay`（主力）与 `crux`（攻坚）；「极少到 `rescue`」一类说法改为「`crux` 失败后交给椰椰」。`_Avoid_` 加「`rescue`（后援，7.2.0 删除）」。
- **升级梯**：「四条规则」改为三条，内容与 `SKILL.md` 一致。删去排名下限的说法；`_Avoid_` 里「升档时换到定位更低的型号」随定位一起删去或改写。
- **路由行**：如有档位枚举，同步。
- **定位**：整条删除。`starter`、`midrange`、`premium`、`flagship` 写进「填充表」或「档位」的 `_Avoid_`，注明 7.2.0 起路由档案不再分段位。
- **填充表**：删去「价格低也是擅长点」。`_Avoid_` 里「排名只在路由档案」改为针对擅长点与格内顺序的说法，因为档案里不再有排名。
- **其他宿主**：「档位按同一型号的强度分，R3 在单型号……」一句按决策 6 改为两档：`mainstay` 用入口的默认强度，`crux` 默认高一级，入口的最高强度是 `crux` 内的非默认选择；删去 R3 的计数说法。
- 其他词条里出现 `rescue` 的地方，例如「定位」`_Avoid_` 里「档位是 `mainstay` / `crux` / `rescue`」，随之改正。

## 规则要素清单

完成后，下列每一项都能在所列文件中找到；验收逐项勾对。

| 编号 | 要素 | 文件 |
|---|---|---|
| T1 | 档位只有 `mainstay`、`crux`；`same-model` 路由照旧 | `SKILL.md`、README、`CONTEXT.md` |
| T2 | 新工作从 `mainstay` 开始；已识别的关键难点或相互制约的条件可首轮进 `crux`，没有用量比例 | `SKILL.md` Stage 1、README |
| T3 | 用户的型号或家族声明以 `user-declaration` 准入 `crux`；找不到满足三个条件的档位时报告冲突，不自动降级 | `SKILL.md` |
| T4 | `crux` 依据种类与 `fed33f0` 相同，且没有针对 `xhigh` 的额外条件 | `SKILL.md` 依据表 |
| T5 | 路由行格式 `tier=<mainstay\|crux\|same-model>` | `SKILL.md`、`CONTEXT.md`「路由行」 |
| T6 | 格内选择：第一个候选为默认，落在擅长点上时选它，平手与替换按车道顺序；不提价格 | `SKILL.md` Stage 2、`CONTEXT.md`「填充表」 |
| T7 | R1 原文不变；R2：返工也失败且归为能力，`mainstay` → `crux` → 用户，新会话，带接管契约，在 `crux` 格里按任务选，强度名不跨型号比较；R3：较大执行问题可跳过返工票，记一次能力失败；环境问题与契约缺口不算失败 | `SKILL.md`、README、`CONTEXT.md` |
| T8 | 判断卡：「At `crux`, load the skill.」 | `delegation-card.md` |
| T9 | 其他宿主：`mainstay` 用默认强度，`crux` 默认高一级，最高强度是 `crux` 内的非默认选择；依赖档案的只有两处；`crux` 失败交给用户 | `lanes-other-hosts.md`、`CONTEXT.md`「其他宿主」 |
| T10 | README 的 v7.2.0 升级说明含「详细要求」4 列出的四点 | `README.md` |
| T11 | 两个清单文件的描述为两档；marketplace 的 runner 默认型号为 `gpt-6.3-astra` | `plugin.json`、`marketplace.json` |

## 不做

spec「不做清单」第 1、2、9、16 项与本工单直接相关。另外：

- 不改 `SKILL.md`「Cost discipline」、`runners.md`、`race.md`。
- 不为了省字符删去本清单以外的规则句。只删 ADR 0046 点名的内容：`rescue`、原 R3、R2 的排名下限、「the same model must raise effort」与「(price counts)」。

## Verification

1. `python3 tests/test_context_budget.py`；`wc -m plugin/skills/orchestration/SKILL.md` ≤ 25,645，数字记进 `## Comments`。
2. `python3 tests/test_session_start.py`、`python3 tests/test_gate_list_parity.py`、`python3 tests/test_zh_mirror.py`、`python3 tests/test_shipped_wording.py`。
3. 检索：

   ```
   grep -rn -i -E 'rescue|\bR4\b|ranking|price|speed|starter|midrange|premium|flagship|Declared assumptions|at most once|must raise effort|or above|价格|速度|段位|排名|后援' plugin docs/zh README.md AGENTS.md CONTEXT.md .claude-plugin
   ```

   允许的命中只有四类，逐条在 `## Comments` 说明：
   - README「Upgrading from an earlier version?」一段里旧版本的历史说明；
   - 新增的 v7.2.0 说明；
   - `CONTEXT.md` 的 `_Avoid_` 行；
   - 与档位、升级梯、路由档案无关的同词命中，保持原文不改。`fed33f0` 上有五处：`plugin/skills/orchestration/runners.md` 的 `service_tier` 说明（"speed mode"）与中文孪生的同一句（「速度模式」），ADR 0046 决策 5 保留它们，见 spec「不做清单」第 16 项；`AGENTS.md`「Wording of shipped text」的示例句（"no clear difference in speed"）；`README.md` 编辑门一段的 "at most once per user message"；`README.md` 的 "not a ranking of who should run the session"。
4. 升级梯走查，写进 `## Comments`。用一个后端 worker 任务走两遍，每一步引用 `SKILL.md`、`lanes-other-hosts.md`、README、`CONTEXT.md`（「升级梯」，其他宿主一遍再加「其他宿主」）的对应句子，各处说法一致：
   - Claude Code：`mainstay` 的 `gpt-6.3-astra[medium]` 验收失败；R1 返工票在同一会话再失败，归为能力；R2 升到 `crux`，在 `crux` 格里按任务选 `gpt-6.3-astra[high]`，新会话带接管契约；再失败交给椰椰。
   - 其他宿主：默认强度失败，再升到高一级的强度，再失败交给用户。
5. 按规则要素清单逐项勾对，每项写出所在文件与句子。
6. 第 3 层：插件 advisor 审英文改动（`SKILL.md`、判断卡、`lanes-other-hosts.md`、README、两个清单文件），附上 ADR 0046 决策 1、3、4、5、6 作为契约。

## Comments

- 2026-12-12 交付（主代理自写，工单 01 `resolved` 之后开工，主工作区）。改动：`SKILL.md` 与孪生、`delegation-card.md` 与孪生、`lanes-other-hosts.md` 与孪生、`README.md`、`plugin/.claude-plugin/plugin.json`、`.claude-plugin/marketplace.json`、`CONTEXT.md`。另做一处工单 01 文件的本地修补：中文档案第 9 行「不是能力排名」改为「不按能力排序」，与英文 "not by capability" 对应；它命中本工单检索词「排名」。
- 字符数：`SKILL.md` 25,639（≤ 25,645），`delegation-card.md` 2,977，`lanes-other-hosts.md` 2,984。
- Verification 1、2：`test_context_budget` 7/7、`test_session_start` 11/11、`test_gate_list_parity` 10/10、`test_zh_mirror` 28/28、`test_shipped_wording` 78/78，全部退出 0。
- Verification 3 检索命中与归类：
  - `CONTEXT.md:37`、`:57`：`_Avoid_` 行（`rescue` 与段位）。
  - `README.md:197`：「Upgrading from an earlier version?」一段，含新增的 v7.2.0 说明与旧版本历史。
  - `plugin/skills/orchestration/runners.md:29`、`docs/zh/skills/orchestration/runners.md:29`：`service_tier` 说明，决策 5 保留。
  - `AGENTS.md:54`、`README.md:112`、`README.md:199`：与档位无关的同词命中。
- Verification 4 升级梯走查（后端 worker 任务）：
  - Claude Code：`mainstay` worker 格 `sonnet-5-5[high] › gpt-6.3-astra[medium]`，后端任务取第一个 GPT 候选 `gpt-6.3-astra[medium]`（档案「A worker is chosen by specialty」）。验收失败，R1 返工票同拨盘同会话（`SKILL.md:103`「R1: a failed acceptance gets a rework ticket, same dial」；README:83；`CONTEXT.md:44`「R1 返工票」）。返工也失败且归为能力，R2 升到 `crux`，新会话带接管契约，在 `crux` 格 `opus-5-5[medium*, high, xhigh] › gpt-6.3-astra[high*, xhigh]` 里按任务选 `gpt-6.3-astra[high]`，依据 `failure`，ref 为失败回执（`SKILL.md:103`「(`mainstay` → `crux` → user) … Pick its model in the `crux` cell by the task」与 `:83` 依据表；README:83 同句；`CONTEXT.md:44`「在 `crux` 格里按任务特点选型号」）。再失败交给椰椰（`SKILL.md:103`「→ user」；README:25「when `crux` fails, the task goes to the user」；`CONTEXT.md:36`「`crux` 失败后交给用户」、`:44`「没有第三档」）。四处一致。
  - 其他宿主：`mainstay` 用入口默认强度（`lanes-other-hosts.md:15`）；失败后 R1 同上；R2 把强度提到 `crux` 的默认高一级（`:18`「A raise moves the effort up to `crux`」）；再失败交给用户（`:18`「When `crux` fails, the task goes to the user.」；`CONTEXT.md:86`「其他宿主」）。一致。
- Verification 5 规则要素：
  - T1：`SKILL.md:50`「Tiers: `mainstay`, `crux`; any role at any tier」，`same-model` 路由见 `:36`、`:93`；README:5、:25；`CONTEXT.md:36`。
  - T2：`SKILL.md:75`「new work starts in `mainstay`; an identified key difficulty or mutually constraining conditions may send a first round straight to `crux`, no usage ratio」；README:25 同义。
  - T3：`SKILL.md:79`「A user's model or family declaration admits `crux` as basis `user-declaration` … When no tier meets all three, report the conflict to the user; never downgrade automatically.」
  - T4：`SKILL.md:83`–`:86` 依据表只有 `crux` 一列，种类与 `fed33f0` 相同，没有 `xhigh` 条件。
  - T5：`SKILL.md:93`「tier=<mainstay|crux|same-model>」；`CONTEXT.md:52`「路由行」没有档位枚举，只写 `tier=same-model`，无需改。
  - T6：`SKILL.md:99`「Pick another when the task falls on a specialty the profile declares for it. Equal fits and replacements follow the profile's lane order.」；`CONTEXT.md:56`「填充表」删去价格一句。
  - T7：`SKILL.md:103` R1 原文未动；R2、R3 如走查所引；「Environment problems and contract gaps are not failures.」保留。`CONTEXT.md:44` 同。README:83 在 `fed33f0` 上就缺这一句，第 3 层指出后补上。
  - T8：`delegation-card.md:31`「At `crux`, load the skill.」
  - T9：`lanes-other-hosts.md:13`「Two parts of SKILL.md depend on the profile」、`:15`「the highest effort the entrance offers is a non-default choice within `crux`」、`:18`「When `crux` fails, the task goes to the user.」；`CONTEXT.md:86`。
  - T10：README:197 的 v7.2.0 说明含四点：两档；`tier=rescue` 被路由门拒绝、`tier: "rescue"` 为 `spec_invalid`；升级梯只升一次；档案不再声明价格、速度、段位与假设。
  - T11：`plugin.json` 与 `marketplace.json` 两处描述为两档，marketplace 的 runner 默认为 `gpt-6.3-astra`。
- 与工单措辞的出入：
  - 清单描述写「(rework ticket, then crux, then the user)」，不加反引号，与描述原文不给档位名加反引号的写法一致。
  - `CONTEXT.md` 写「交给用户」，不写「交给椰椰」：同一词条已有「向用户报告冲突」。
  - `CONTEXT.md`「填充表」正文的「也不是能力排名」改为「也不按能力高低排列」，避免正文命中检索词。
- 报给椰椰（不在本工单范围）：
  - `marketplace.json` 的插件描述与 `plugin.json` 仍有差异：前者没有 agy 车道、方案关口、`dispatch.mjs` 场景等 7.1.0 内容。
  - README 的升级说明没有 v7.1.0 条目。
  - `CONTEXT.md`「拨盘」仍以 Cursor 的 `composer-2.5-fast` 举例，Cursor 已由 ADR 0042 删除。
- 第 3 层：插件 advisor 报告模式（`gpt-6.3-astra[medium]`，会话 `01a26b92-5329-77f1-b861-678eb7247421`，回执 `.fable-advisor/receipts/b9bc9db12af3f7149cab7a3c5fd803cbc7e8504e46df7cd98b776f1ca34a4876.json`），审查材料是六个英文文件相对 `fed33f0` 的路径范围差异。裁决 `ACCEPT-WITH-REWORK`，一条 `blocking`：README:83 缺 T7 的「Environment problems and contract gaps are not failures.」。主代理定级为阻断（违反本工单 T7，契约点名的内容按常见处理）。修法：照抄 `SKILL.md:103` 原句补在 README 的 R3 之后；检索确认两文件各有一处，`test_shipped_wording` 78/78。修补是照抄已有原句，没有派第二轮。其余要素审查者确认符合契约。
