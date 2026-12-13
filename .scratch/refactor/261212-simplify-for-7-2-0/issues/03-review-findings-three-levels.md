# 03 — 审查发现分三级：按真实频率定级，只看阻断项返工与停止，同一处两轮就停止打补丁

Status: resolved

依据：[ADR 0046](../../../../docs/adr/0046-two-tiers-review-triage-worktree-slots.md) 决策 7、8、9、10、11；椰椰的审查纪律四条（[spec.md](../spec.md)「椰椰的五项原始要求与去向」第 4 行）。前置依赖：[工单 02](02-two-tier-doctrine-prose.md)。它先腾出 `SKILL.md` 的余量，并且与本工单同改 `SKILL.md`、README 与两个清单文件。

## Objective

主代理与所有审查者用同一套三级规则给审查发现定级：`blocking`、`suggestion`、`rare`。定级按真实用户会遇到什么、多常见来判断，审查者的标签只是主张。只有主代理定为 `blocking` 的发现才进返工票、引起下一轮审查、计入「同一处连续两轮」。一轮里没有新的 `blocking`，验收就通过，审查结束。同一处连续两轮被定为 `blocking` 时，不再打补丁，改为三选一：删掉或回退、一次性简化、问椰椰。账本代码不改。

## Files

- `plugin/skills/orchestration/lane-preamble-report.md`：「Answer」一段改写，成为三级定义的唯一完整出处（见「详细要求」1）。
- `plugin/skills/orchestration/SKILL.md`：「Verification」下的「Finding severity」与「Two review rounds」两段。后者可以改名，改名后同步其他文件里的引用。
- `plugin/skills/orchestration/scenes/review.md`：发现格式一句、定义段、`=== Round 2 ===` 条款、frontmatter 的 `after:` 一行。
- `plugin/agents/advisor-l.md`、`advisor-md.md`、`advisor-h.md`、`advisor-xh.md`：「Acceptance shape」第 3 项。
- `plugin/skills/orchestration/plan-gate.md`：「Gate items during execution」。
- `plugin/skills/orchestration/runners.md`：「Report mode」里的账本计数一段。
- 以上每个文件的中文孪生：`docs/zh/skills/orchestration/…`、`docs/zh/agents/advisor-*.md`。
- `README.md`：「**Review severity.**」一段；v7.2.0 升级说明补一句三级定级。
- `plugin/.claude-plugin/plugin.json` 与 `.claude-plugin/marketplace.json` 的描述：「with blocking and suggestion findings」改为三级。
- `CONTEXT.md`（协调件，主代理写）：阻断项、建议项、返工票；新增「罕见项」。

## 详细要求

### 1. 三级定义只写一份完整的，放在报告前言

现在同一张阻断后果清单写在三处：`SKILL.md`「Finding severity」、`lane-preamble-report.md`「Answer」与 `scenes/review.md`。本工单把完整定义只写在 `lane-preamble-report.md`，理由有三：

- codex 与 agy runner 在报告模式下把它放在提示词最前面；
- `SubagentStart` 钩子把它注入 claude 车道的 advisor；
- 主代理定级时读它。

`SKILL.md` 只写主代理的职责并指向它。`scenes/review.md` 删去自己的定义段，因为 `dispatch.mjs --scene review` 走 codex runner 的报告模式，前言已经在提示词里。这样 `SKILL.md` 才放得下（spec「字符预算计划」）。

前言「Answer」必须写出要素 E1、E3 至 E9、E11、E19、E21（见「规则要素清单」），并保留现有两句：

- advisor 的裁决在 300 词以内，附理由与决定性的风险或代码块；
- 验收形状下，只有 `suggestion` 时裁决为 `ACCEPT`，有 `blocking` 就不能是 `ACCEPT`。

裁决规则补上 `rare`：只有 `suggestion` 与 `rare` 时裁决为 `ACCEPT`，两者附在后面。

阻断后果清单在 ADR 0039 的七类之外补入「凭据或其他用户数据泄漏」。五项红线逐项对应清单里的条目：

- 越权或绕过认证；
- 凭据或其他用户数据泄漏；
- 不可恢复的用户数据丢失或损坏；
- 计费错误，属于计算错误；
- 未经批准的不可逆外部写入，属于错误的外部副作用。

ADR 0046 决策 7 已写明这一点。

### 2. `SKILL.md`

- 「Finding severity」写主代理的职责：要素 E2、E10，`suggestion` 与 `rare` 的处理（E5、E9），并指向前言「Answer」。删去与前言重复的后果清单。
- 「Two review rounds」（可改名为「Review rounds」）写要素 E12、E13、E15、E16。原有两句照旧保留：
  - 两轮封顶后把剩余阻断项与三个选项交给用户：带着已知问题接受、继续返工、改方案；
  - 返工上限另算。
- 「Rework tickets」里的「Grounds: `blocking` findings only (see "Finding severity")」不用改，标题改名时同步引用。
- 预算：完成时 `SKILL.md` ≤ 25,790 字符（spec「字符预算计划」，上限是累积的）。按下面的草稿措辞实测，净增 145：

  > **Finding severity.** The main agent grades every acceptance finding, the advisor's and its own in Tier 1, as `blocking`, `suggestion` or `rare` by the rules in [lane-preamble-report.md](lane-preamble-report.md), "Answer"; a reviewer's label and verdict are claims. Before fixing a finding or writing a rework ticket, write one sentence: what a real user meets, and how often. A finding the main agent decides must be fixed is `blocking`. A `suggestion` goes into the reply or task artifact, or becomes a new unit; a `rare` finding is listed, never fixed.

  > **Review rounds.** Only `blocking` findings enter a rework ticket, start another round and count toward the same spot; a round with no new `blocking` finding passes and ends review, and a finding graded or listed earlier is not new. Tier 3 gives one contract, or one self-written unit, at most two advisor acceptance rounds; when the second round still has `blocking` findings, the main agent stops and gives the user them and the options: accept with the known problems, continue the rework, or change the plan. When one code spot or mechanism has `blocking` findings in two consecutive rounds, R1 rework included, stop patching: delete or revert it, simplify it once without new special cases, or ask the user, always when approved behaviour would change. The rework limit counts separately.

  草稿只用来证明放得下，执行者可以改写，规则要素一项不能少。

### 3. `scenes/review.md`

- 发现格式一句：每条发现标 `blocking`、`suggestion` 或 `rare`，写 `file:line`、触发路径、真实用户的后果、触发前提是否常见；`rare` 发现放在 `Rare` 标题下（E11、E19）。
- 删去定义段，三级定义由前言给出。
- `=== Round 2 ===`：「Do not report low-risk items」改为不报告新的 `rare` 项；其余两句不变（E14）。
- `after:`：仍是一行 `key: value`，因为 `dispatch.mjs` 按这个格式解析 frontmatter。内容改为：主代理自己定级；只有主代理定为 `blocking` 的发现进返工；第二轮仍有阻断项，或同一处连续两轮有阻断项时，按 `SKILL.md` 的审查轮次规则处理。

### 4. `advisor-*.md` 第 3 项

四个文件同样改：每条发现标 `blocking`、`suggestion` 或 `rare`，并写出前言「Answer」列出的各个字段（E11）。「Each `blocking` finding is written as rework grounds…never as a fix」保留。

### 5. `plan-gate.md`「Gate items during execution」

- 「The same problem failing twice」一条写明只管实现失败，例如同一个检查修了两次仍失败。
- 新增一条：同一处在连续两轮审查中被定为 `blocking`，不属于这一项，不派 `--scene check`，按 `SKILL.md` 的审查轮次规则处理（E17）。
- 预算：净增 ≤ 250 字符。

### 6. `runners.md` 账本一段

账本仍只记 `blocking` 与 `suggestion` 两个数。补一句：`rare` 发现不计数；标签只写 `rare`（或「罕见」），放在名为 `Rare`（或「罕见」）的标题下；标签与标题里都不要出现 blocking、suggestion、阻断、建议这些词。原因：`runner-common.mjs` 的 `findingLabel` 把含这些词的加粗或方括号标签计入那一类，标题含这些词时，标题下的发现全部计入那一类（E19）。`runner-common.mjs` 的 `findingLabel` 与 `findingCounts` 不改。

### 7. README、清单描述与 `CONTEXT.md`

- README「**Review severity.**」一段改为三级、频率检验、五项红线、只有阻断项驱动返工与停止、同一处两轮停止打补丁。v7.2.0 升级说明补一句：审查发现分 `blocking`、`suggestion`、`rare` 三级，审查者的标签只是主张，由主代理定级。
- 两个清单文件的描述改为「with blocking, suggestion and rare findings」。
- `CONTEXT.md`：
  - **阻断项**按 E3、E4、E6 至 E8 改写；
  - **建议项**按 E9 改写；
  - 新增**罕见项**：E5，账本不计数；
  - **返工票**写明只承载主代理定为阻断的发现。
  - `_Avoid_` 加两条：用 `high`、`medium`、`low` 给审查发现分级（与强度名相撞）；按审查者自标的等级返工。

## 规则要素清单

完成后逐项检查，每项都能在所列文件中找到。中文孪生同样检查。

| 编号 | 要素 | 文件 |
|---|---|---|
| E1 | 三级，标签只有 `blocking`、`suggestion`、`rare`；中文为阻断、建议、罕见 | 前言、`SKILL.md`、`scenes/review.md`、`advisor-*.md`、README、`CONTEXT.md` |
| E2 | 修任何发现之前、写返工票之前，主代理先写一句话：真实用户会遇到什么，多常见 | `SKILL.md` |
| E3 | `blocking`：有具体触发路径（输入、状态、步骤），在常见使用下会出现，后果在阻断后果清单里 | 前言 |
| E4 | 阻断后果清单：违反验收标准或保留约束；契约要求的验证缺失；数据丢失或损坏；计算错误；越权或绕过认证；凭据或其他用户数据泄漏；错误的外部副作用（发出的消息、写入外部系统的数据）；崩溃或发布失败 | 前言 |
| E5 | `rare`：要罕见配置、极端并发时序、中途破坏环境或不支持的平台才触发，且不越红线；列出来，不修 | 前言、`SKILL.md`（不修） |
| E6 | 红线五项，不论触发多罕见都是 `blocking`：越权或绕过认证；凭据或其他用户数据泄漏；不可恢复的用户数据丢失或损坏；计费错误；未经批准的不可逆外部写入 | 前言 |
| E7 | 契约明文点名的场景按常见处理 | 前言 |
| E8 | 契约已列出的验证命令没有执行，定为 `blocking`，不做频率检验；「测试覆盖不够」一类照常做频率检验 | 前言 |
| E9 | `suggestion`：常见使用下出现、后果不在清单里的问题，包括结构与质量意见；主代理自己修或在回复中说明；不开返工票，也不引起再审。去向沿用 `fed33f0`「Finding severity」末句：进回复或任务件，或者成为新单元；不写成主代理亲手改。草稿的「becomes a new unit」已满足这一项，不必补写「全程编排」从句：声明「全程编排」时，每个新单元本来就经 `worker`（`SKILL.md`「Declarations」） | 前言、`SKILL.md` |
| E10 | 审查者的标签与裁决是主张；主代理逐条重新定级，以自己的为准；主代理认定必须修的就是 `blocking` | `SKILL.md` |
| E11 | 每条发现写 `file:line`、触发路径、真实用户的后果、触发前提是否常见，并标三级之一 | 前言、`scenes/review.md`、`advisor-*.md` |
| E12 | 只有主代理定的 `blocking` 进返工票、引起下一轮、计入「同一处连续两轮」 | `SKILL.md` |
| E13 | 一轮没有新的 `blocking`，验收通过，审查结束；前几轮已定级或已列出的发现不算新问题 | `SKILL.md` |
| E14 | Round 2：作者写明不改并给出理由的项关闭；不报第一轮没报的旧代码；不报告新的 `rare` 项 | `scenes/review.md` |
| E15 | 第 3 层对一份契约或一个自写单元最多两轮；第二轮仍有阻断项就停下，把阻断项与三个选项交给用户 | `SKILL.md` |
| E16 | 同一段代码或同一个机制连续两轮都有 `blocking` 时停止打补丁，三选一：删掉或回退；以减少复杂度为前提一次性简化，不再叠加特判；问用户。前两项会改变用户批准过的行为时，必须问用户。适用于 R1 返工；不另设计数 | `SKILL.md` |
| E17 | 「同一问题失败两次」只管实现失败；审查同一处两轮不派 `--scene check` | `plan-gate.md` |
| E18 | 规则适用于所有审查者与主代理自己的 Tier 1 定级，没有家族条件 | 反向检查：E1 至 E17 的文字里没有 GPT 或家族限定 |
| E19 | 账本只计 `blocking` 与 `suggestion`；`rare` 发现的标签只写 `rare` 或 `罕见`，放在 `Rare` 标题下，标签与标题里不带 blocking、suggestion、阻断、建议 | `runners.md`、前言、`scenes/review.md` |
| E20 | 判断卡与门清单不变 | 反向检查：`git diff fed33f0 -- plugin/skills/orchestration/delegation-card.md` 只有工单 02 那一处 |
| E21 | 保留「具体触发路径」要求（ADR 0039 决策 1） | 前言 |

## 不做

spec「不做清单」第 4 至 10、13 项与本工单直接相关：

- 不改 `runner-common.mjs`、`scripts/audit-telemetry.py`、`tests/test_telemetry.py`、`tests/test_audit_telemetry.py`；
- 不用 `high`、`medium`、`low`；
- 不采用宽红线；
- 不按家族区分；
- 不另设计数，不派 `--scene check`；
- 不改判断卡；
- 不把结构意见归入 `rare`；
- 不修账本解析的已知缺陷。

## Verification

1. `python3 tests/test_context_budget.py`；记录 `SKILL.md`（≤ 25,790）与 `plan-gate.md` 的字符数。
2. `python3 tests/test_session_start.py`、`python3 tests/test_gate_list_parity.py`、`python3 tests/test_zh_mirror.py`、`python3 tests/test_shipped_wording.py`、`python3 tests/test_subagent_start.py`、`python3 tests/test_dispatch.py`（`dispatch.mjs` 的参数与拒绝路径；它用 `FABLE_DISPATCH_SCENES_DIR` 指向合成场景，不读随包的 `scenes/review.md`。随包 `review.md` 能否解析，由 Verification 6 的 `--scene review` 运行证明，结果记进 `## Comments`）、`python3 tests/test_telemetry.py`（解析器未改，原有计数不变）。
3. 账本格式探针，不入库。在临时目录写一个一次性脚本，复用 `tests/test_telemetry.py` 的 `Telemetry` 测试类：用一个已有的测试方法名实例化（如 `Telemetry("test_session_start")`），先调 `setUp`，再调 `assert_finding_counts`，最后调 `doCleanups()`：这个类没有 `tearDown`，临时目录由 `addCleanup` 清理。喂入一份按新格式写的样例答复，含 `Blocking`、`Suggestion`、`Rare` 三个标题，每条发现带标签，其中一条 `rare` 发现的正文含「not blocking」字样。期望计数只含前两组。结果与样例原文记进 `## Comments`。
4. 定级场景实测（分工表的「03 定级场景实测」）：
   - **怎么跑：** 用仓库内的 `node plugin/scripts/run-codex.mjs` 跑一次报告模式（`advisor`、`mainstay`、`gpt-6.3-astra[medium]`），runner 会把新前言放在提示词最前面。
   - **读取范围与目标：** 读取范围为 `tests/test_telemetry.py`。目标：按前言「Answer」的规则，给 `ADVISOR_REPORTS` 里每条原标为阻断的发现重新定级；每条写一句真实用户的后果与频率，并说明依据；没有契约可查，按「契约未点名这些场景」处理。
   - **通过条件：**
     - 每条都有后果与频率句；
     - `a223ee96` 的 UNC 混合斜杠路径与 `92e9b6cb` 的非 UTF-8 差异字节必须定为 `rare`。前者的后果是一次写入被误拒，后者丢失的是收集到的差异副本，原文件与 Git 记录完好，可以重新生成；两者都不在红线上。
     - `5dd8108c` 第 9 项（两个失败进程同时恢复旧锁）：后果只是一次误报的锁失败或重试时定为 `rare`；能删掉另一进程的锁、进而丢失或损坏用户数据时定为 `blocking`，并写明落在哪一项红线上。读者必须写出自己按哪种后果判断、依据是什么。
   - **结果记录：** 定级表与回执路径记进 `## Comments`。执行者逐条读完整张表，列出自己不同意的定级与原因。原因出在前言措辞不清时，改措辞（守预算）后重跑一次，两次的结果都记下。
5. 按规则要素清单逐项勾对，每项写出所在文件与句子；E18、E20 写出反向检查的命令与输出。
6. 第 3 层：插件 advisor 审英文改动，附 ADR 0046 决策 7 至 11 与本工单的规则要素清单作为契约。

## Comments

2026-12-12，执行者：主代理（分工表 `Unit: 03 who=self`）。

- Verification 1：`test_context_budget` 7/7。`SKILL.md` 25,784（≤ 25,790）；`plan-gate.md` 4,764，相对 `fed33f0` 的 4,536 净增 228（≤ 250）；`runners.md` 12,173，净增 250（≤ 400）；判断卡 2,977；`lane-preamble-report.md` 2,672。
- Verification 2：`test_session_start` 11/11、`test_gate_list_parity` 10/10、`test_zh_mirror` 28/28、`test_shipped_wording` 78/78、`test_subagent_start` 4/4、`test_dispatch` OK、`test_telemetry` OK（解析器未改，原有计数不变）。随包 `scenes/review.md` 的解析：`node plugin/scripts/dispatch.mjs --scene review --cwd "$(pwd)" --objective-file /nonexistent-probe` 在读目标文件一步失败，没有生成待处理规格，说明场景文件已解析通过。没有跑完整的 `--scene review`：主工作区不干净，它的自动差异会收进整个工作区（spec 全局约束 6）。
- Verification 3：账本探针放在会话草稿区，不入库。它按本节写法复用 `Telemetry("test_session_start")`，并把 `tests/` 加进导入路径，因为 `test_telemetry.py` 导入了 `test_route_gate`。样例原文：

  ```
  ACCEPT-WITH-REWORK

  ## Blocking
  - **blocking** `a.py:10` The second run deletes the saved file. Common: every rerun.

  ## Suggestion
  - **suggestion** `b.py:20` The helper repeats a loop. Common.

  ## Rare
  - **rare** `c.py:30` Only a UNC path with mixed slashes is denied; not blocking for common use.
  - **rare** `d.py:40` Needs the environment broken mid-run.
  ```

  结果：`blocking_count=1`、`suggestion_count=1`，两条 `rare` 不计数。反向对照：期望改成 `(2, 1)` 时探针失败（`AssertionError: Tuples differ: (1, 1) != (2, 1)`），说明探针能失败。另测一份无标签的写法：`## Suggestion` 下一条、`## Rare` 下一条正文含「not blocking」，计数为 `(0, 1)`，说明 `Rare` 标题会结束上一组。
- Verification 5，规则要素清单（英文文件；中文孪生的同一位置逐句对过）：
  - E1：前言「Answer」「It carries one label … `blocking`, `suggestion` or `rare` (in Chinese 阻断, 建议, 罕见)」；`SKILL.md:171`「as `blocking`, `suggestion` or `rare`」；`scenes/review.md`「each labelled `blocking`, `suggestion` or `rare`」；`advisor-{l,md,h,xh}.md:28` 同句；README:81；`CONTEXT.md`「阻断项」「建议项」「罕见项」。
  - E2：`SKILL.md:171`「Before fixing a finding or writing a rework ticket, write one sentence: what a real user meets, and how often.」
  - E3：前言「Each advisor finding gives `file:line`, its concrete trigger path (which input, which state, which steps) …」与「`blocking`: under common use, its consequence is one of these: …」。
  - E4：前言 `blocking` 一条列出八类后果，含「a credential or another user's data leaked」。计算一类在 Verification 4 后改为「a value the code computes wrong」，见下文。
  - E5：前言「`rare`: it needs a rare configuration, extreme concurrent timing, an environment broken mid-run or an unsupported platform. It is listed, never fixed.」，不越红线由红线一句保证；`SKILL.md:171`「a `rare` finding is listed, never fixed」。
  - E6：前言「Five consequences are `blocking` however rare the trigger: …」五项齐全。
  - E7：前言「A scenario the contract names counts as common use.」
  - E8：前言「A verification command the contract lists that did not run is `blocking` without the frequency test; a finding that tests cover too little takes the test.」
  - E9：前言「`suggestion`: every other finding, structure and quality notes included. It gets no rework ticket and starts no further round.」；`SKILL.md:171`「A `suggestion` goes into the reply or task artifact, or becomes a new unit」。
  - E10：`SKILL.md:171`「a reviewer's label and verdict are claims」「A finding the main agent decides must be fixed is `blocking`.」
  - E11：前言（见 E3）；`scenes/review.md`「giving `file:line`, the trigger path, what a real user meets and whether its precondition is common」；`advisor-*.md:28` 同。
  - E12：`SKILL.md:173`「Only `blocking` findings enter a rework ticket, start another round and count toward the same spot」；`SKILL.md:133`「Grounds: `blocking` findings only」。
  - E13：`SKILL.md:173`「a round with no new `blocking` finding passes and ends review, and a finding graded or listed earlier is not new」。
  - E14：`scenes/review.md`「=== Round 2 ===: an item the author marked as not changed, with a reason, is closed … Do not report old code the first round did not report. Do not report new `rare` items.」
  - E15：`SKILL.md:173`「Tier 3 gives one contract, or one self-written unit, at most two advisor acceptance rounds; when the second round still has `blocking` findings, the main agent stops and gives the user them and the options …」
  - E16：`SKILL.md:173`「When one code spot or mechanism has `blocking` findings in two consecutive rounds, R1 rework included, stop patching: delete or revert it, simplify it once without new special cases, or ask the user, always when approved behaviour would change. The rework limit counts separately.」
  - E17：`plan-gate.md:33`「an implementation failure such as one check still failing after two fixes」；`:34`「One code spot with `blocking` findings in two consecutive review rounds is not that item and gets no `--scene check`」。
  - E18 反向检查：把前言「Answer」起至文末、`SKILL.md:171,173`、`scenes/review.md` 全文、`advisor-*.md` 第 3 项、`plan-gate.md:33-34`、`runners.md:93`、README:81 拼成一份（34 行），执行 `grep -n -i -E "gpt|claude|gemini|famil|vendor|cross-vendor|codex lane|agy"`。唯一命中是 `scenes/review.md` 前置区的 `default_dial: gpt-6.3-astra[medium]`；它是场景的默认拨盘，在 `fed33f0` 上已有，不是定级规则的家族限定。中文孪生用 `GPT|Claude|Gemini|家族|厂商` 检索，无命中。
  - E19：`runners.md:93`「`rare` findings are not counted: label one exactly `rare` or `罕见`, under a heading `Rare` or `罕见`, because …」；前言「Label a `rare` finding exactly `rare` and put it under a heading `Rare`; neither contains blocking, suggestion, 阻断 or 建议.」；`scenes/review.md`「put `rare` findings under a heading `Rare`」。前言只写 `rare`、`runners.md` 另许「罕见」；两种写法都不会被计数，属于范围宽窄之差，不矛盾，保持原样。
  - E20 反向检查：`git diff fed33f0 -- plugin/skills/orchestration/delegation-card.md` 只有一处，即工单 02 的「At `crux` or `rescue`, load the skill.」改为「At `crux`, load the skill.」。
  - E21：前言「its concrete trigger path (which input, which state, which steps)」。
- Verification 4，定级场景实测（`run-codex.mjs` 报告模式，`advisor`、`mainstay`、`gpt-6.3-astra[medium]`，读取范围 `tests/test_telemetry.py`，目标按本节原文写，另要求答案为一行一条的表格，不受 300 词限制）。两轮回执同为 `.fable-advisor/receipts/bcc41b44308a9b94a5e3c9b0f149842be458e261bdb96b58ce0273b9e0175535.json`：两轮规格相同，第二轮覆盖了第一轮的回执。第一轮的答复原文保存在会话草稿区的运行日志中，不入库；下表记下两轮的定级。
  - 第一轮，会话 `01a26b98-956a-7f11-bd70-44acf1e8dc14`：`blocking` 4、`suggestion` 13、`rare` 9。
  - 第二轮，会话 `01a26b9b-07b2-7991-a687-7a59ab410952`，前言改措辞后：`blocking` 2、`suggestion` 15、`rare` 9。
  - 通过条件在两轮都满足：26 行都有后果与频率句；`a223ee96` 与 `92e9b6cb` 第 3 项都定为 `rare`，后者的依据写「原文件仍在，可以重新生成差异」；`5dd8108c` 第 9 项都定为 `rare`，阅读者写明按「冷却提前 55 秒结束」这一后果判断，依据是极端并发时序且不在红线上。

  | 报告 | 项 | 第一轮 | 第二轮 | 主代理 |
  |---|---|---|---|---|
  | `78a379df` | 5 | `blocking` | `suggestion` | `blocking` |
  | `78a379df` | 8 | `blocking` | `suggestion` | `suggestion` |
  | `78a379df` | 9 | `suggestion` | `suggestion` | 同意 |
  | `78a379df` | 10、14 | `suggestion` | `suggestion` | 同意 |
  | `f9aa9b84` | D15、依赖、宽检查 | `suggestion` ×3 | `suggestion` ×3 | 同意 |
  | `f9aa9b84` | 运行标记 | `rare` | `rare` | 同意 |
  | `c86053cf` | 第 2 节 | `blocking`（红线：不可恢复的用户数据丢失） | `blocking`（同） | 同意 |
  | `c86053cf` | 第 23 节 | `suggestion` | `suggestion` | 同意 |
  | `c86053cf` | 第 11 节 | `rare` | `rare` | 同意 |
  | `c86053cf` | 第 7、14 节 | `blocking` | `suggestion` | `suggestion` |
  | `db5f5896` | 第 23 节两项 | `suggestion` ×2 | `suggestion` ×2 | 同意 |
  | `db5f5896` | 第 11 节 | `rare` | `rare` | 同意 |
  | `5dd8108c` | 9 | `rare` | `rare` | 同意 |
  | `92e9b6cb` | 1、2、4 | `suggestion` ×3 | `suggestion` ×3 | 同意 |
  | `92e9b6cb` | 3 | `rare` | `rare` | 同意 |
  | `e2bee6c4` | 1d/1f、1a、约束 3 | `rare` ×3 | `rare` ×3 | 同意 |
  | `e2bee6c4` | 2 | `suggestion` | `blocking` | `suggestion` |
  | `e2bee6c4` | 4 | `suggestion` | `suggestion` | 同意 |
  | `a223ee96` | 返工 2 | `rare` | `rare` | 同意 |

  - 第一轮的分歧出在措辞。`78a379df` 第 8 项（验收漏读新文件）与 `c86053cf` 第 7、14 节（手册给错了计数方法）都被算作「a wrong computed result」。这两项是文档或流程写错，程序本身没有算错；在有契约的审查里，它们归「违反验收标准」。阅读者在结尾也写明这个词的边界最难判断。处理：把这一类后果改为「a value the code computes wrong」，共四处：前言（中文孪生「代码算出的值错误」）、README:81、`CONTEXT.md`「阻断项」。改后 `test_shipped_wording` 78/78、`test_zh_mirror` 28/28、`test_subagent_start` 4/4、`test_session_start` 11/11。第二轮两项都改为 `suggestion`，依据写「报告没有证明程序本身算错」。
  - 第二轮剩下两处分歧，原因都在阅读者，不在措辞，所以不再改前言。`78a379df` 第 5 项：用户声明「全程编排」后主代理自改交付物，违反的是用户自己设下的保留约束；没有工单契约，这条约束也成立，而且常见，所以主代理定为 `blocking`。阅读者以「没有适用契约」为由降级，这是本场景不给契约造成的。`e2bee6c4` 第 2 项：四栏标题只出现在代码围栏里、正文不写四栏的方案并不常见，阅读者把「代码围栏常见」当成了触发前提常见；它也不属于 `rare` 的四类条件，所以主代理定为 `suggestion`。
- Verification 6，第 3 层：插件 advisor 报告模式（`gpt-6.3-astra[medium]`，会话 `01a26b9c-cb30-7bd1-ab62-196107314586`）。审查材料是英文改动的路径范围差异，共 12 个文件，相对 `fed33f0`。契约是 ADR 0046 决策 7 至 11 加本工单的「详细要求」「规则要素清单」「不做」。另请审查者判断 Verification 4 后的措辞澄清是否仍在决策 7 之内。
  - 第一轮，回执 `.fable-advisor/receipts/15e8f8342cbca23928dc159675bd60246e93ee6831289a65c5060c7639af20dc.json`：`ACCEPT-WITH-REWORK`，审查者标出两条阻断、一条建议、一处契约冲突，并认可措辞澄清符合决策 7。主代理逐条定级：
    1. README:81 的红线漏了「或损坏」。读 README 的人每次都看到一条比规则窄的红线；本节要求 7 点名 README 写五项红线。定为 `blocking`，补上「or corruption」。
    2. `runners.md:93` 的原因从句写成「含阻断或建议的标签都计入」，而 `runner-common.mjs:347` 的 `findingLabel` 对中文只认开头。照规则写标签，计数仍然正确；但第 3 层契约的 Interfaces 要求账本措辞与计数方式一致，契约点名的场景按常见处理。定为 `blocking`，原因从句改为「a label containing blocking or suggestion, or starting with 阻断 or 建议」，中文孪生同步。
    3. `plan-gate.md:34` 只写「One code spot」，漏了「or mechanism」（E17 对照决策 10）。前一条已把「失败两次」限定为实现失败，误派 `--scene check` 的风险低。定为 `suggestion`，改动只有 13 个字符，主代理直接补上，中文孪生同步。
    4. 契约冲突：`SKILL.md:173` 的「a finding graded or listed earlier is not new」让返工后仍未修好的第一轮阻断项在第二轮不算新的，于是第二轮直接通过，和 E15「第二轮仍有阻断就交给用户」矛盾。返工没修好在实际中常见，这会让带着阻断项的改动通过验收。定为 `blocking`。裁定：以两轮上限为准（ADR 0046 决策 9 末句保留它），「不算新的」解释为保持原级别。`SKILL.md` 改为「a round with no unfixed `blocking` finding passes and ends review, and a finding graded earlier keeps its grade.」，中文孪生「一轮里没有未修好的 `blocking` 发现……前几轮已定级的发现保持原级别。」，README:81 改为「a round with no unfixed `blocking` finding ends review」；裁定写进 ADR 0046 决策 9 末尾。E13 的要素文字（「没有新的 `blocking`」）按此裁定理解。
  - 修改后：`SKILL.md` 25,783（≤ 25,790），`plan-gate.md` 4,777，净增 241（≤ 250），`runners.md` 12,193，净增 270（≤ 400）。Verification 1、2 的 8 个测试重跑全部通过。
  - 第二轮，续用同一会话，回执 `.fable-advisor/receipts/2d13e9750624205af743ca60e5f5fd3b3d6683e4f7e503bfa616b14a65ae5cd4.json`：`ACCEPT`，没有新发现，四处修改逐条确认，E6、E13、E15、E16、E17、E19 相符。第 3 层两轮用完，审查结束。
- 本工单以外，留给椰椰决定：工单 02 的 Comments 已列三项（清单描述缺 7.1.0 内容、README 缺 v7.1.0 升级说明、`CONTEXT.md`「拨盘」用了 Cursor 的例子）；`dispatch.mjs --scene review` 在脏工作区收进整个工作区的问题已记入 ADR 0046「已知缺口」。
