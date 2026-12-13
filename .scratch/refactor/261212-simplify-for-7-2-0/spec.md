# 7.2.0：两档路由、审查发现三级、工作树按需建立（ADR 0046）

Status: resolved

依据：[ADR 0046](../../../docs/adr/0046-two-tiers-review-triage-worktree-slots.md)（`accepted`，2026-12-12）。基线：`main` 的 `fed33f0`（7.1.0 已提交，未推送）。本文件是这批工作的入口：没有读过本会话的执行者，读完本文件与「必读材料」就能接手任何一张工单。

## 接手步骤

1. 读完「必读材料」。ADR 0046 是唯一的决定来源；本文件与工单只说明怎么落实，与 ADR 冲突时以 ADR 为准，并把冲突报给椰椰。
2. 看「分工表」一节的拍板状态。写着「待椰椰拍板」时，先把分工表发给椰椰，拍板后再改交付物（`plan-gate.md` 的方案拍板关口）。
3. 在「工单」表里取第一张满足两个条件的工单：`Status: ready-for-agent`，阻塞它的工单都已是 `resolved`。
4. 动工前重测字符数、行号与工作区状态（命令见「执行环境」），与工单里的数字不符时以实测为准，并在工单 `## Comments` 记一笔。
5. 按工单的「详细要求」与「规则要素清单」实施，按 Verification 验收。交付记录、验收证据与未做事项写进工单 `## Comments`，验收通过后把 `Status:` 改为 `resolved`。
6. 批次检查只在本文件 `## Batch checks` 记一次结果。

## 椰椰的五项原始要求与去向

| 原始要求 | 去向 |
|---|---|
| 1. GPT 模型全部改用 `gpt-6.3-astra` | 7.1.0 已改完路由档案。`.claude-plugin/marketplace.json` 的插件描述还写着 "runner default gpt-6.2-astra"，由工单 02 改正。runner 白名单里的旧型号不属于这一项，保留。 |
| 2. 简化三档 | 工单 01（代码、档案、测试）、工单 02（规则散文与说明） |
| 3. 删除价格与速度声明 | 工单 01（档案的价格行、速度行、段位表、假设声明）、工单 02（`SKILL.md` 的 "(price counts)"、`CONTEXT.md`「填充表」） |
| 4. 审查纪律四条 | 工单 03。第 1 条（分优先级，最高级默认处理）对应要素 E1、E12；第 2 条（修之前写一句真实用户后果与频率，罕见配置只列不修）对应 E2、E5；第 3 条（没有新的高于低优先级的问题就停止，审查者的标签不算数）对应 E10、E13；第 4 条（同一处连续两轮被标记就停止打补丁）对应 E16 |
| 5. 工作树创建过多 | 工单 04 |

## 必读材料

所有执行者都读：

1. 本文件。
2. ADR 0046 全文。决策按编号引用；「未采纳」「已知缺口」「复盘条件」三节同样约束实施。
3. `AGENTS.md` 的五节：「Delegation boundary by artifact class」「Chinese mirror of runtime docs」「Wording of shipped text」「Canonical notation for the user's declarations」「Plugin release & local update」。
4. `CONTEXT.md` 的词条：档位、拨盘、升级梯、路由行、定位、填充表、返工票、阻断项、建议项、批次验收。
5. `docs/agents/issue-tracker.md`（`## Batch checks` 与 `## Comments` 的写法）与 `docs/agents/triage-labels.md`。
6. 自己那张工单，以及工单 Files 里列出的文件。
7. 要运行 runner 或派车道时：仓库内的 `plugin/skills/orchestration/runners.md`（spec 写法与回执）、`plan-gate.md`「Dispatch command」、`lanes-claude-code.md`。

只作背景、不作实施依据：

- `gemini-review-adr-0046.md`：复核意见，已按椰椰的决定吸收进 ADR 0046。它与 ADR 不同的地方以 ADR 为准，例如它建议把结构与质量意见归入低档，ADR 决策 7 没有采纳。
- `.scratch/fix/261212-limit-worktree-creation/problem-report.md`：工作树调查，工单 04 的场景样本出自这里。

不得作为实施依据：`claude-draft.md`、`gemini-plan.md`、`merged.md`。它们含有已被否决的方案，包括 8.0.0、`rare_count` 账本字段、基线差分、两档不重叠测试、`xhigh` 路由门硬校验、宽红线。`merged.md` 末尾的分派表已作废。

## 执行环境

2026-12-12 实测。动工前重新核对：

- 交付物目录在 `fed33f0` 上没有未提交改动。检查命令：`git status --short plugin tests scripts README.md .claude-plugin AGENTS.md`，输出应为空，或只有前序工单的改动。
- 主工作区有未提交的协调件：`docs/adr/` 下多份 ADR、`.scratch/` 下多个目录、`docs/` 下几份未跟踪文档、`ONBOARDING.md`、`outputs/`。它们不属于本批交付物，暂存时按文件名挑选，不用 `git add -A`。
- `main` 比 `origin/main` 多一个提交（7.1.0）。swimlane-7-1 工单 06 的推送、双端更新与全局 `CLAUDE.md` 步骤仍是 `ready-for-human`。两侧已安装的插件是 7.0.0，所以执行会话里的判断卡与钩子按 7.0.0 运行。
- 仓库里的 runner（`node plugin/scripts/run-codex.mjs`、`node plugin/scripts/dispatch.mjs`）读取仓库内的路由档案与前言，所以工单 01 合入后，它们按新的两档表检查路由。本批一律运行仓库内的 runner：已安装的 7.0.0 档案里没有 `gpt-6.3-astra`。
- 已安装的 7.0.0 路由门检查 claude 车道的 `Agent` 派发，按 7.0.0 的档案判断拨盘；同模派发的拨盘必须是执行会话自己的型号。
- 字符预算：`python3 tests/test_context_budget.py`；判断卡：`python3 tests/test_session_start.py`；单个文件：`wc -m <file>`（测试按 Python 字符数计，与 `wc -m` 一致）。

## 全局约束

1. **先删后加，不上调上限（ADR 0046 决策 16，ADR 0044 决策 8）。** 工单 01、02 只删减；工单 03、04 用腾出的余量写新增文字。任何上限都不改。
2. **规则要素不得因预算而丢失。** 工单 02、03、04 各有一张「规则要素清单」。压缩措辞时，清单里的每一项都必须仍能在指定文件里找到。只有删掉一项才放得下时，停下问椰椰。
3. **中文孪生同工单完成。** 改动的每个 `plugin/**/*.md` 都在同一张工单里更新 `docs/zh/` 下的同路径孪生，内容对应，不只是存在。
4. **随包文字只写结论（`AGENTS.md`「Wording of shipped text」）。** 随包文字不写「`rescue` 已删除」「定位已退役」这类演变说明，`tests/test_shipped_wording.py` 也会拒绝 `retired`、「已退役」等措辞。退役的名字写进 `CONTEXT.md` 的 `_Avoid_`，并注明 7.2.0；理由写在 ADR。模型与拨盘用规范记法。
5. **工作目录按 ADR 0046 决策 12、14 安排。** 同一时间只有一个写入者时，就在主工作区运行，主工作区有未提交的协调件也一样；前提是该契约的 Files 在开工前没有未提交改动。验收按 `SKILL.md` Tier 1 读 Files 的路径范围 `git diff <file>` 与 `git status --porcelain -- <Files>`，不把回执的 `no_diff` 与 `changed_files` 当依据。只有确实并发写入时才建工作树，目录名用 `wt-1`、`wt-2`。
6. **第 3 层验收。** 自写的规则散文与车道写的代码，都由插件 advisor 做第 3 层验收：`gpt-6.3-astra[medium]`，从仓库运行 `node plugin/scripts/dispatch.mjs --scene review`（参数见 `plugin/skills/orchestration/plan-gate.md`「Dispatch command」）。主工作区不干净时不用它：它的自动差异收集整个工作区与全部未跟踪文件，会把无关改动交给审查者。这时自己写报告模式 spec，附上契约 Files 相对 `fed33f0` 的路径范围差异，直接运行 `node plugin/scripts/run-codex.mjs`；做法见工单 01 的 `## Comments`。一份契约或一个自写单元最多两轮，第二轮仍有阻断项时停下，交椰椰裁决。
7. **提交与推送须椰椰当次授权。** 没有授权时，改动留在工作区，工单照常可以 `resolved`。工单之间的提交粒度由椰椰决定。
8. **遇到下列情形停下问椰椰：**
   - ADR 0046 的文字不足以决定一个实施选择；
   - 预算放不下规则要素清单的某一项；
   - 实施中发现似乎需要「不做清单」里的某一项；
   - 第 3 层第二轮仍有阻断项。

## 不做清单

每一项都注明依据。实施或验收中发现自己在做其中一项，就停下。

1. 给 `tier=rescue` 设别名或自动映射到 `crux`（决策 1）。
2. 对 `crux` 格内的 `xhigh` 加专门的依据限制，包括 `route-gate.py`、`routing-profile.mjs`、`agy-lane.md`（决策 4）。
3. 新增检查两档拨盘不重叠或强度递增的机械测试（决策 3）。
4. 改 `plugin/scripts/runner-common.mjs` 的账本解析、新增 `rare_count`、改 `scripts/audit-telemetry.py` 或 `tests/test_telemetry.py`、`tests/test_audit_telemetry.py`（决策 8）。
5. 用 `high`、`medium`、`low` 作审查发现的标签（决策 7）。
6. 把「违反验收标准」「验证缺失」「崩溃」「发布失败」列为不论频率都阻断（宽红线，决策 7）。
7. 只对 GPT 或某个家族施加审查纪律（决策 11）。
8. 为「同一处连续两轮」另设计数，或为它派 `--scene check`（决策 10）。
9. 改判断卡 `delegation-card.md` 的决策类型门与门清单（决策 10）；判断卡只改工单 02 那一处档位名。
10. 把结构与质量意见归入 `rare`（决策 7）。
11. 改 `plugin/scripts/run-codex.mjs` 的变更检测，包括 `no_diff`、`changed_files`、报告模式的 `dirty_baseline` 跳过逻辑；实现基线差分（决策 14）。
12. 改 `plugin/scripts/run-batch.mjs` 或 `batch-scheduler.md`（决策 15）。
13. 修账本解析的已知缺陷：`ACCEPT-WITH-REWORK` 却记 0/0，裁决词为 `None`（「已知缺口」）。
14. 清理 `cc-usage` 仓库的工作树列表（不在本仓范围）。
15. 定为 8.0.0（决策 17）。
16. 改 `runners.md` 的 `service_tier` 说明、`race.md` 的竞速开销说明、`SKILL.md`「Cost discipline」（决策 5）。本批也没有工单需要改 `race.md` 的其他内容。
17. 改路由档案的「Advisor mapping」与「Session reuse windows」，删 `rescue` 那一行除外（决策 2）。
18. 从 codex runner 白名单删除旧 GPT 型号（原始要求 1 只涉及路由档案）。

## 工单

| 工单 | 内容 | 阻塞它的工单 | 交付 |
|---|---|---|---|
| [01](issues/01-two-tier-routing-code-and-profile.md) | 路由代码、路由档案与测试改为两档；档案删除价格、速度、段位与假设声明 | 无 | 路由门、runner、`dispatch.mjs` 只接受 `mainstay`、`crux`；档案的填充表等于 ADR 决策 2 |
| [02](issues/02-two-tier-doctrine-prose.md) | 规则散文、README、清单描述、`CONTEXT.md` 改为两档与一级升级梯 | 01 | 所有随包文字与词表只有两档，升级梯为 R1 到 R3 |
| [03](issues/03-review-findings-three-levels.md) | 审查发现分三级，按真实频率定级，只看阻断项返工与停止，同一处两轮停止打补丁 | 02 | 主代理与各审查者按同一套三级规则定级与收敛 |
| [04](issues/04-worktree-on-demand-and-slots.md) | 工作树按需建立、固定槽位复用，删除干净工作区前提 | 03 | 单一写入者、事后评审、批检查不再建树；并发时用固定槽位 |
| [05](issues/05-release-7-2-0.md) | 7.2.0 说明书、版本字段、批次检查、发布 | 01、02、03、04 | 可安装的 7.2.0 |

03 与 04 都改 `SKILL.md` 并共用它的预算，所以串行；02 必须先腾出余量，所以 03 等 02。01 与 02 不共享文件，但各自的 Verification 读对方正在改的文件（`test_shipped_wording.py`、`test_context_budget.py`、`test_zh_mirror.py` 读 `SKILL.md`、README 与路由档案），执行者会去追查对方改到一半造成的失败，所以先 01 后 02。三个 `SKILL.md` 上限是累积的：前一张工单多用的字符，从后面工单的余量里扣。

## 分工表（椰椰 2026-12-12 拍板）

按 `AGENTS.md`「Delegation boundary by artifact class」与判断卡的默认规则拟定。执行者开工时仍写自己的判断行；与本表不同时说明理由，改变分工的要重新拍板。

```
Unit: 01a 路由档案、路由代码与测试 who=worker basis=默认 1：后端模块，接口固定（两档表与路由行格式）；档案与孪生经普通 worker（AGENTS.md），与解析器同在一份契约 dial=gpt-6.3-astra[medium]
Unit: 01b AGENTS.md 两处档位说明 who=self basis=协调件
Unit: 02 两档规则散文、README、清单描述、孪生、CONTEXT.md who=self basis=以删减为主的几十行改动，默认 1 的自做出口
Unit: 03 审查三级的规则散文、孪生、README、CONTEXT.md who=self basis=新规则的措辞受预算约束，要逐项对照 ADR 决策 7 至 11
Unit: 03 定级场景实测 who=advisor basis=用新前言检验 GPT 审查者的定级是否符合意图 dial=gpt-6.3-astra[medium]
Unit: 04 工作树规则散文、孪生、CONTEXT.md who=self basis=同 03
Unit: 04 工作树场景实测 who=advisor basis=用新规则检验读者能否对调查样本做出预期判断 dial=gpt-6.3-astra[medium]
Unit: 05 版本说明书 who=worker basis=多源合成长文，经同模派发（SKILL.md「Routing」） dial=<执行会话自己的型号>[high]（本会话为 opus-5-5[high]）
Unit: 05 版本字段、批次检查记录、ADR 状态、工单状态 who=self basis=协调件
Unit: 第 3 层验收 who=advisor basis=自写规则散文与车道代码，跨厂商 dial=gpt-6.3-astra[medium]
```

档案与解析器在同一份契约里改，原因见工单 01 的 Files。

## 字符预算计划

`fed33f0` 实测，「目标」是工单完成时的上限：

| 文件 | 基线 / 上限 | 工单 02 后 | 工单 03 | 工单 04 |
|---|---|---|---|---|
| `SKILL.md` | 25,997 / 26,000 | 完成时 ≤ 25,645（实测 25,639） | 完成时 ≤ 25,790（草稿净增 145，合计 25,784） | 完成时 ≤ 26,000（草稿净增 205，合计 25,989） |
| `delegation-card.md` | 2,989 / 3,000 | 约 2,976 | 不改 | 不改 |
| `routing-profile.md` | 4,961 / 5,200 | 由工单 01 缩减 | 不改 | 不改 |
| `plan-gate.md` | 4,536 / 5,000 | 不改 | 净增 ≤ 250 | 不改 |
| `runners.md` | 11,923 / 15,000 | 不改 | 净增 ≤ 400 | 净增 ≤ 600 |
| `lanes-claude-code.md` | 3,437 / 4,000 | 不改 | 不改 | 净增 ≤ 500 |
| `lane-preamble-report.md` | 1,601 / 无上限 | 不改 | 约增 900 | 不改 |
| `batch-scheduler.md` | 5,188 / 5,200 | 不改 | 不改 | 不改 |

`SKILL.md` 放得下的前提是下面两项安排。试算按草稿措辞，见工单 03、04：

- **阻断后果清单只留一份。** 目前同一张清单写在 `SKILL.md`「Finding severity」、`lane-preamble-report.md`「Answer」与 `scenes/review.md` 三处。工单 03 把三级定义、后果清单、红线与频率检验只写在 `lane-preamble-report.md`：runner 在报告模式下把它放在提示词最前面，`SubagentStart` 钩子把它注入 claude 车道的 advisor，主代理定级时读它。`SKILL.md` 只写主代理的定级职责并指向它，`scenes/review.md` 也改为依赖它。
- **槽位细节写在车道文件里。** 工单 04 在 `SKILL.md` 只写不建树的情形，槽位命名、复位命令、复位前保存回执、任务结束删除，写进 `runners.md` 与 `lanes-claude-code.md`。这两个文件分别在首次运行 runner 前、首次派 claude 车道前读到，与现有的工作树说明位置相同。

还超出时，可以删去新文字已经覆盖的理由从句，例如 `SKILL.md` 隔离一项末尾的 "which count every change in the working directory"。规则要素清单里的项不能删。仍放不下就停下问椰椰。

## 决定与工单对应

| ADR 0046 决策 | 工单 |
|---|---|
| 1 两档，`rescue` 非法、无别名 | 01（代码）、02（散文） |
| 2 填充表 | 01 |
| 3 升级梯一级，删 R3 与排名下限；示例升级路径 | 01（档案示例路径）、02（`SKILL.md`、README、`CONTEXT.md`） |
| 4 `xhigh` 不设专门依据限制 | 01（场景用例守住）、02（依据表只有 `crux` 一列） |
| 5 删价格、速度、假设声明，段位表缩两列 | 01（档案、`test_shipped_wording.py`）、02（"(price counts)"、`CONTEXT.md`） |
| 6 其他宿主按强度分两档 | 02 |
| 7 至 11 审查三级与收敛 | 03 |
| 12 至 14 工作树与干净工作区前提 | 04 |
| 15 `run-batch.mjs` 不改 | 04（不做） |
| 16 先删后加 | 本文件「字符预算计划」 |
| 17 7.2.0 | 05 |

## Batch checks

各项只在覆盖的工单都验收之后跑一次，执行者是工单 05 的执行者。完整输出存到文件，失败从文件里读。

| 编号 | 检查 | 覆盖 | 时机 | 结果 |
|---|---|---|---|---|
| B1 | WSL 全量 Python 测试：逐个运行 `tests/test_*.py`，输出存 `.fable-advisor/batch-7-2/python.log` | 01–04 | 01–04 都 `resolved` 后 | 通过（2026-12-12，HEAD `5599923` 加工作区内工单 05、08 的改动，即 7.2.0 发布提交的内容）：16 个测试文件全部退出码 0；输出 `.fable-advisor/batch-7-2/python.log`。此前在 `16d1262` 上的一次通过因工单 08 改了 `dispatch.mjs`、`run-codex.mjs`、`runner-common.mjs` 而作废，已重跑 |
| B2 | Windows 原生测试：把工作区复制到 Windows 临时目录（不含 `.git` 与 `.fable-advisor`），从 `/mnt/c` 用 `cmd.exe /c` 运行 `node tests\test_runner_lifecycle_windows.cjs` 与 `node tests\test_batch_lifecycle_windows.cjs` | 01 | 同 B1 | 通过（2026-12-12，同 B1 的内容）：两个 `.cjs` 都退出码 0；输出 `.fable-advisor/batch-7-2/windows-runner.log`、`windows-batch.log`；工单 08 改了运行器共用模块，已重跑 |
| B3 | 预算与判断卡：`tests/test_context_budget.py`、`tests/test_session_start.py`；记录 `SKILL.md`、`delegation-card.md`、`routing-profile.md` 的最终字符数 | 02–04 | 同 B1 | 通过（2026-12-12，同 B1 的内容）：`test_context_budget` 7/7、`test_session_start` 11/11；`SKILL.md` 25,996、`delegation-card.md` 2,977、`routing-profile.md` 3,927 字符；`plan-gate.md` 4,847（工单 08 加一句轮次口径） |
| B4 | 全仓检索：运行工单 02 Verification 第 3 项的命令，除该项列出的允许命中外没有其他命中；此时工单 01 已合入，代码与档案里不应再有 `rescue` | 01–03 | 同 B1 | 通过（2026-12-12，同 B1 的内容）：8 处命中，与上次相同，都属允许的四类（`runners.md` 与孪生的 speed mode、`AGENTS.md` 示例句、`CONTEXT.md` 两行 `_Avoid_`、README 的 at most once、not a ranking 与升级说明）；输出 `.fable-advisor/batch-7-2/b4-grep.log` |
| B5 | 说明书自检：`docs/manuals/7.2.0.html` 覆盖 7.2.0 全貌与相对 7.1.0 的每项变更，每条行为陈述有源文件锚点 | 05 | 说明书写成后 | 通过（2026-12-12）：主代理对照锚点核对第 06、08、10、12、15、16 节与第二部分；517 个行号锚点都解析到唯一文件且不越界；必写内容 38 项（工单 05 的 34 项加工单 08 的 4 项）都在；HTML 可解析；第 3 层事实核查两轮，见工单 05 `## Comments` |
| B6 | 发布后抽检：两侧缓存出现 7.2.0 目录，且新版 `SKILL.md` 含工单 03 新增的一句原文 | 05 | 椰椰授权推送并更新两侧后 | 通过（2026-12-12，发布提交 `0ea9170`）：WSL 与 Windows 两侧缓存都有 `7.2.0` 目录，`SKILL.md` 含工单 03 新增的「a round with no unfixed」各 1 处，`scripts/dispatch.mjs` 含工单 08 的 `CODEX_ROUTE_MODELS`，`plugin.json` 为 `7.2.0`；输出 `.fable-advisor/batch-7-2/b6-spotcheck.log` |

## Comments

- 2026-12-12 冷读核查。插件 advisor（`opus-5-5[high]`，claude 车道，同家族）以无会话上下文的执行者身份读本文件、ADR 0046 与工单 01–05，裁决 `ACCEPT-WITH-REWORK`：17 项决策都有工单承接，没有「未采纳」内容回流。13 条发现经主代理对照源文件核实，全部采纳并已改入：
  - 工单 01 的档案与解析器合并为一份 codex 契约。原来先改档案再改代码，会让仓库内所有 runner 在启动时报 `spec_invalid`（`routing-profile.mjs` 第 9 行只认三列表头）。
  - 工单 01 的场景用例写明放在哪个测试文件；拒绝信息的断言要求不含 `rescue`。
  - 工单 02 的检索允许命中补全，B4 引用同一列表；检索词加中文与 "or above"；补 `SKILL.md`「Prose with no on-disk reference」与 `CONTEXT.md`「其他宿主」两处。
  - 工单 03 的 `suggestion` 去向写成「成为新单元」，不写成主代理亲手改；`rare` 标签只写 `rare` 或 `罕见`；两条 GPT 样本的通过条件定为必须判 `rare`；探针改用 `doCleanups()`。
  - 工单 04 的场景期望按调查报告的事实定死；批次调度器的例外写进 `runners.md`；W2 的处理指定文件。
  - 反向检查的 `git diff` 都以 `fed33f0` 为基线。
- 同日实测 `SKILL.md` 预算：按工单 02 的改法在内存中删减得 25,639；工单 03 的草稿净增 145（含保留「or task artifact」的 18 字符），工单 04 的草稿净增 205；合计 25,989。
- 工单 04 把槽位名用于任务里为隔离而建的每个工作树，包括主代理自己的试合并。决策 13 原按并发写入者表述，复盘条件 4 却把任何非槽位名计入；椰椰同日确认按前者扩大，已写进 ADR 0046 决策 13。
- 2026-12-12 椰椰批准五张工单的拆分与本文件的分工表。上一个会话写工单前没有先交椰椰批准（`/to-tickets` 第 4 步），这次补上。
- 2026-12-12 工单 01 至 04 已结案（各工单 `## Comments` 有验收记录）。椰椰对工单 05 开工前提问的回答见工单 05 `## Comments`：先本地提交、暂不推送，7.2.0 还有其余改动；三处 7.1.0 缺漏并入本版；评审自动差异保持已知缺口。字符预算的实际结果：`SKILL.md` 25,996（≤ 26,000）；`runners.md` 12,908（工单 03 净增 270，工单 04 净增 715，计划为 400 与 600，硬上限 15,000）；`lanes-claude-code.md` 3,964（工单 04 净增 527，计划 500，硬上限 4,000）；`plan-gate.md` 4,777。超出计划的原因与取舍记在工单 04。
- 2026-12-13 文档整理清账：状态由 `ready-for-agent` 改为 `resolved`。已随版本发布，依据见 `.scratch/refactor/261213-reorganize-process-docs/issues/01-converge-statuses.md` A 组。
