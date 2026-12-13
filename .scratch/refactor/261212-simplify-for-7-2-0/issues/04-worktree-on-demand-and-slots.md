# 04 — 工作树按需建立、固定槽位复用，删除「单独执行者必须从干净工作区开始」

Status: resolved

依据：[ADR 0046](../../../../docs/adr/0046-two-tiers-review-triage-worktree-slots.md) 决策 12、13、14、15；调查报告 [`.scratch/fix/261212-limit-worktree-creation/problem-report.md`](../../../fix/261212-limit-worktree-creation/problem-report.md)。前置依赖：[工单 03](03-review-findings-three-levels.md)。本工单与它同改 `SKILL.md` 与 `runners.md`，并且用它剩下的 `SKILL.md` 余量。

## Objective

三种情形不再新建工作树：

- 单一写入合同，主工作区不干净也一样；
- 写入者退出后的报告模式评审；
- 批检查。

确需并发隔离时，工作树用固定槽位名，同一任务内复位复用，任务结束才删除。`runners.md` 不再要求单独执行者从干净工作区开始。工作区不干净时，验收靠 Tier 1 读契约 Files 的路径范围差异。runner 的变更检测代码与 `run-batch.mjs` 都不改。

## Files

- `plugin/skills/orchestration/SKILL.md`：「Parallelism」里「isolation」一项。
- `plugin/skills/orchestration/runners.md`：
  - 第 1 节开头的干净工作区前提；
  - 「4. Judge the receipt」一节末尾关于隔离契约的一句（现为「An isolated contract runs with `--cwd` in its own `git worktree add` directory; save its receipts and logs before removing the worktree.」）；
  - 「Rework tickets」。
- `plugin/skills/orchestration/lanes-claude-code.md`：现在第 11 行的工作树一段。
- 以上三个文件的中文孪生。
- `README.md`：v7.2.0 升级说明补一句。
- `CONTEXT.md`（协调件，主代理写）：新增「工作树槽位」词条。

## 详细要求

### 1. `SKILL.md`「isolation」一项（W1 至 W4、W6）

- 四个共享条件原文不变（W6）。
- 补上不建树的三种情形：
  - 单一写入者不建树，主工作区不干净也一样；前提是新契约的 Files 在开工前没有未提交改动，返工票续做的是车道自己上一轮的改动，不受这条限制；
  - 写入者退出后的评审在被评审的目录里运行；
  - 批检查不建树（`SKILL.md`「Run each check once」已规定它在覆盖的契约验收之后运行）。
- 主工作区不干净时，验收与共享目录一样，读 Files 的路径范围差异，不读回执的 `changed_files` 与 `no_diff`。
- 「main agent does not commit, stage or switch branches」一句的适用范围仍只是共享目录，不扩大。
- 槽位细节不写进 `SKILL.md`。「(see the lanes file)」已经指向车道文件。
- 预算：完成时 ≤ 26,000（spec「字符预算计划」，上限是累积的）。按下面的草稿实测，净增 205，合计 25,989。草稿替换「While a directory is shared, …which count every change in the working directory;」一句：

  > A single writer needs none, even in a dirty directory, unless the new contract's Files hold earlier uncommitted changes (a rework ticket's own excepted); nor does a review after its writers exit, or a batch check. While a directory is shared, the main agent does not commit, stage or switch branches in it; there, and in a directory dirty at the start, acceptance reads the lane's Files directly (Tier 1), never the receipt's `changed_files` or `no_diff`;

  草稿删去了「which count every change in the working directory」这条理由从句，`runners.md` 第 1 节会写明同样的事实。执行者可以改写，规则要素一项不能少。

### 2. `runners.md`

- **第 1 节（W10、W11）：**
  - 删去「a runner that is the only executor in its working directory starts from a clean working tree」的前提。
  - 写明 W2 的处理：新契约的 Files 开工前有未提交改动时，先提交那些改动，或改用槽位。
  - 写明事实：runner 用整个工作目录的 `git status` 判定车道改动。开始时工作区已脏，空跑也不会报 `no_diff`，`changed_files` 会混入开始前已有的改动。所以验收按 `SKILL.md`「Parallelism」读契约的 Files。
  - 共享目录那一句保留。
  - 报告模式的说法不变：开始时已脏就不判 `unexpected_diff`，只读沙箱是防线。
- **隔离契约一句（W7 至 W9）：** 隔离契约在固定槽位里运行。
  - 目录名为 `wt-1`、`wt-2`……，槽位数等于同时运行的写入者数；不按工单号或日期起名。
  - 同一任务内，槽位上一轮的改动已合入、没有未合入的文件后，按顺序复用：先保存它的回执与日志，再删除槽位里遗留的待处理规格，然后 `git reset --hard <基线>` 与 `git clean -fd`。`git clean` 不带 `-x`，被忽略的构建缓存因此保留。不删除重建。
  - 任务结束时，保存回执与日志后再删除槽位。
  - 适用范围：槽位名用于任务里为隔离而建的每个工作树，包括主代理自己的试合并（ADR 0046 决策 13）。批次调度器自建的隔离工作树仍按 `batch-scheduler.md`「Shared and isolated contracts」用 `.fable-advisor/worktrees/<id>`（决策 15，已知缺口）。槽位一句要写明这个例外，否则两份随包文件互相矛盾。`race.md` 不改：它只要求每个竞速方各用一个工作树，没有规定名字，按槽位规则取名。
- **Rework tickets（W5）：** 返工在原工作树续做。原工作树已删除、又没有并发写入者时，短小修补在主工作区做。
- 预算：净增 ≤ 600。

### 3. `lanes-claude-code.md`

第 11 行那一段写同样的规则（W2 的处理、W5、W7 至 W9；槽位名用于每个为隔离而建的工作树），覆盖 claude 车道的子代理契约。批次调度器的例外只写在 `runners.md`：claude 车道不经调度器。预算：净增 ≤ 500，上限 4,000。

### 4. README 与 `CONTEXT.md`

- README 的 v7.2.0 升级说明补一句：单一写入的 runner 不再要求干净工作区，验收读契约 Files；需要隔离时，工作树用固定槽位名，任务内复用。
- `CONTEXT.md` 新增「工作树槽位」：写 W7 至 W9。`_Avoid_` 写三条：
  - 按工单号或日期给工作树起一次性名字；
  - 同一任务内删除重建槽位；
  - 为单一写入者、事后评审或批检查新建工作树。

## 规则要素清单

| 编号 | 要素 | 文件 |
|---|---|---|
| W1 | 单一写入合同（没有其他并发写入者）在现有工作目录运行，主工作区不干净也一样 | `SKILL.md` |
| W2 | 前提：新契约的 Files 开工前没有未提交改动，否则先提交那些改动或改用槽位；返工票不受限制 | `SKILL.md`（前提与例外）、`runners.md` 第 1 节与 `lanes-claude-code.md`（「先提交或改用槽位」） |
| W3 | 写入者退出后的报告模式评审在被评审的目录里运行 | `SKILL.md` |
| W4 | 批检查在覆盖的契约验收后于主工作区跑一次，不为抢跑建树 | `SKILL.md` |
| W5 | 返工在原工作树续做；原工作树已删且没有并发写入者时，短小修补在主工作区做 | `runners.md`、`lanes-claude-code.md` |
| W6 | 四个共享条件不变，包括报告模式运行期间同一目录里没有其他写入者 | `SKILL.md` |
| W7 | 槽位名固定（`wt-1`、`wt-2`……），槽位数等于同时运行的写入者数 | `runners.md`、`lanes-claude-code.md`、`CONTEXT.md` |
| W8 | 任务内复用：改动已合入、没有未合入文件后，先保存回执与日志并删除遗留的待处理规格，再 `git reset --hard <基线>` 与 `git clean -fd`（不带 `-x`），不删除重建 | 同上 |
| W9 | 任务结束时保存回执与日志，再删除槽位 | 同上 |
| W10 | 干净工作区前提已删；工作区不干净时 `no_diff` 不触发、`changed_files` 混入既有改动；验收靠 Tier 1 的 `git diff <Files>` 与 `git status --porcelain -- <Files>` | `runners.md`、`SKILL.md`（验收） |
| W11 | 报告模式不变：开始时已脏就不判 `unexpected_diff`，只读沙箱是防线 | `runners.md` |
| W12 | `run-codex.mjs` 的变更检测、`run-batch.mjs`、`batch-scheduler.md` 不变 | 反向检查（Verification 3） |

## 不做

spec「不做清单」第 11、12、14 项与本工单直接相关：

- 不做基线差分；
- 不改 `run-codex.mjs` 的变更检测与 `dirty_baseline` 跳过；
- 不改 `run-batch.mjs` 与 `batch-scheduler.md`；后者的 `.fable-advisor/worktrees/<id>` 命名与槽位不一致，是 ADR 0046 记录的已知缺口；
- 不清理 `cc-usage`。

## Verification

1. `python3 tests/test_context_budget.py`；记录 `SKILL.md`（≤ 26,000）、`runners.md`、`lanes-claude-code.md` 的字符数。
2. `python3 tests/test_session_start.py`、`python3 tests/test_zh_mirror.py`、`python3 tests/test_shipped_wording.py`、`python3 tests/test_gate_list_parity.py`。
3. `git diff fed33f0 --stat -- plugin/scripts/run-batch.mjs plugin/skills/orchestration/batch-scheduler.md` 无输出；`git diff fed33f0 -- plugin/scripts/run-codex.mjs` 只有工单 01 的 `tier` 白名单一处。
4. 工作树场景实测（分工表的「04 工作树场景实测」）：
   - **怎么跑：** 用仓库内的 `node plugin/scripts/run-codex.mjs` 跑一次报告模式（`advisor`、`mainstay`、`gpt-6.3-astra[medium]`）。读取范围为改后的 `SKILL.md`、`runners.md`、`lanes-claude-code.md` 与调查报告第 2.1 节。目标：按新规则逐行判断 9 个工作树是否需要建、用什么名字，并引用所依据的句子。
   - **按条件写的期望：**
     - 第 8 行 `scbe`：开工前 Files 没有未提交改动时不建树；有就先提交或用槽位。读者必须写出这个条件。
     - 第 9 行 `jscheck`：不建树，批检查在 `scbe` 验收后于主工作区跑。
     - 第 7 行 `rp1209`：主工作区同时在跑只读验收 `be2-accept`（报告模式），共享条件第四项不满足，需要隔离；复用 `rp` 刚空出的槽位名，复位后再用，不起新名。
     - 第 5、6 行 `rp`、`be2`：两份 `Rust` 合同同时运行，争用 `Cargo` 构建锁，共享条件第二项不满足，至少一份进槽位。
     - 第 2 至 4 行：读者对每一行逐项套用四个共享条件，写出起决定作用的那一项与调查报告里的依据；进槽位的用 `wt-1` 至 `wt-3`。只复述条件、不下结论，算不通过。
     - 第 1 行 `trial`：主代理自己的试合并，不是写入合同，W1 至 W4 不决定要不要建它；建时取槽位名，不起 `trial` 这类一次性名字（决策 13；复盘条件 4 把非槽位名计入）。
     - 全程最多 3 个槽位名，没有按工单或日期起的名字。
   - **结果记录：** 判断表与回执路径记进 `## Comments`。与期望不符时，判断原因在措辞还是在读者；措辞不清就改（守预算）后重跑一次。
5. 按规则要素清单逐项勾对，每项写出所在文件与句子。
6. 第 3 层：插件 advisor 审英文改动，附 ADR 0046 决策 12 至 15 与本工单的规则要素清单作为契约。

## Comments

2026-12-12，执行者：主代理（分工表 `Unit: 04 who=self`）。

- 字符预算：`SKILL.md` 25,988（≤ 26,000，本工单净增 205，与草稿实测一致）。`runners.md` 12,877，本工单净增 684，比本工单允许的 600 多 84；`lanes-claude-code.md` 3,964，在 4,000 上限内，本工单净增 527，比允许的 500 多 27。两份文件先后压缩了三轮，剩下的文字都是规则要素：固定槽位名、复位步骤、任务结束时删除、试合并用槽位名、返工位置，以及 `runners.md` 的批次调度器例外。再删就会少要素，所以接受超出计划额度，两个硬上限都满足。为省字数，`runners.md` 第 1 节「共享目录那一句」压成「A working directory shared under SKILL.md "Parallelism" need not be clean either.」：同一节的新首句已写明验收读契约的 Files，所以原句的事实都还在，只是不再重复验收方法。
- Verification 1：`test_context_budget` 7/7，字符数见上。
- Verification 2：`test_session_start` 11/11、`test_zh_mirror` 28/28、`test_shipped_wording` 78/78、`test_gate_list_parity` 10/10。
- Verification 3：`git diff fed33f0 --stat -- plugin/scripts/run-batch.mjs plugin/skills/orchestration/batch-scheduler.md` 无输出；`git diff fed33f0 -- plugin/scripts/run-codex.mjs` 只有工单 01 的一处：`["mainstay", "crux", "rescue"]` 改为 `["mainstay", "crux"]`，提示改为「Set tier to mainstay or crux」。
- Verification 5，规则要素清单（英文文件；中文孪生同位置逐句对过）：
  - W1：`SKILL.md:145`「A single writer needs none, even in a dirty directory」。
  - W2：`SKILL.md:145`「unless the new contract's Files hold earlier uncommitted changes (a rework ticket's own excepted)」；`runners.md:11`「If the new contract's Files hold uncommitted changes, commit them or use a slot; a rework ticket's own changes are excepted.」；`lanes-claude-code.md:11`「If a new contract's Files hold uncommitted changes, commit them or use a slot.」
  - W3：`SKILL.md:145`「nor does a review after its writers exit」。
  - W4：`SKILL.md:145`「or a batch check」，时点由同文件「Run each check once」的「after the contracts it covers are accepted and every lane writing into its scope has exited」规定。
  - W5：`runners.md:85`「Rework continues in its original worktree, or, if that is gone and no other writer runs, as a short repair in the main directory.」；`lanes-claude-code.md:11` 同句。
  - W6：`SKILL.md:145` 四个共享条件原文未改，含「no runner in read-only report mode runs there meanwhile」。
  - W7：`runners.md:77`「a `git worktree add` directory named `wt-1`, `wt-2` …, one per concurrent writer, never named after a ticket or date」；`lanes-claude-code.md:11`「named `wt-1`, `wt-2` …, one per concurrent writer」；`CONTEXT.md`「工作树槽位」。
  - W8：`runners.md:77`「Within a task, reuse a slot whose changes are merged: save its receipts and logs, delete leftover pending specs, then `git reset --hard <base>` and `git clean -fd` (no `-x`: ignored build caches stay); never re-create it.」；`lanes-claude-code.md:11` 同句（无原因从句）；`CONTEXT.md`「工作树槽位」。
  - W9：`runners.md:77`「At the task's end, save them and remove the slot.」；`lanes-claude-code.md:11`「At the task's end, save them and remove it.」；`CONTEXT.md` 同。
  - 槽位名的适用范围：`runners.md:77`「Every isolation worktree takes a slot name, the main agent's trial merge included; the batch scheduler's keep `.fable-advisor/worktrees/<id>` (batch-scheduler.md).」；`lanes-claude-code.md:11`「The main agent's trial merge also takes a slot name.」，契约在槽位里运行由同段首句规定；`CONTEXT.md` 写明批次调度器例外（决策 15）。
  - W10：`runners.md:11`「the runner detects the lane's changes with `git status` over the whole working directory: started dirty, an empty run is not `no_diff` and `changed_files` holds the earlier changes, so acceptance runs `git diff` and `git status --porcelain` on the contract's Files (SKILL.md Tier 1)」；`SKILL.md:145`「there, and in a directory dirty at the start, acceptance reads the lane's Files directly (Tier 1), never the receipt's `changed_files` or `no_diff`」。干净工作区前提已删：`grep -n "starts from a clean working tree" plugin/skills/orchestration/runners.md` 无输出。
  - W11：`runners.md:91`「A report-mode run is never `complete` when it dirtied a clean tree (`unexpected_diff`)」与「The CLI runs with a read-only tool set」，原文未改。
  - W12：见 Verification 3。
  - README:197 v7.2.0 升级说明补了「A single-writer runner no longer needs a clean working tree; acceptance reads the contract's Files. When isolation is needed, worktrees take fixed slot names (`wt-1`, `wt-2`, …) and are reused within a task.」；`CONTEXT.md:159` 新增「工作树槽位」，`_Avoid_` 三条按详细要求 4。
- Verification 4，工作树场景实测：`run-codex.mjs` 报告模式（`advisor`、`mainstay`、`gpt-6.3-astra[medium]`，会话 `01a26ba4-3afa-7d62-a451-28044d5ed0ff`，回执 `.fable-advisor/receipts/7242374db655348afb55c2d9a4f41ec67d1cdfd7d42af609e890ad1fe23129c8.json`）。读取范围是改后的 `SKILL.md`、`runners.md`、`lanes-claude-code.md` 与调查报告第 2.1 节；目标要求逐行套用四个共享条件，写出起决定作用的条件、报告证据与规则原文；报告缺事实时写出条件与各情形的答案。判断表：

  | 行 | 旧名 | 阅读者结论 | 新名 | 起决定作用的依据 |
  |---|---|---|---|---|
  | 1 | `trial` | 试合并保留隔离，W1 至 W4 不决定要不要建 | `wt-1` | `lanes-claude-code.md:11`「The main agent's trial merge also takes a slot name.」 |
  | 2 | `be1` | 有条件，通常不需要 | 主目录；需隔离时 `wt-1` | 条件②③④；没有第二份 Rust 合同 |
  | 3 | `pg` | 有条件，通常不需要 | 主目录；需隔离时 `wt-2` | 条件④：`be1-accept` 若在 21:19 前于主目录运行则不能共享；条件③未知 |
  | 4 | `scfe` | 有条件，通常不需要 | 主目录；需隔离时 `wt-3` | 条件②③④，同上 |
  | 5 | `rp` | 需要 | `wt-1` | 条件②：与 `be2` 争用 Cargo 构建锁 |
  | 6 | `be2` | 需要，返工沿用原槽 | `wt-2` | 条件②；21:27 至 21:35 主目录跑 `be2-accept`，条件④也不满足 |
  | 7 | `rp1209` | 需要 | `wt-1`（`rp` 尚未合入时 `wt-3`） | 条件④：主目录正跑只读的 `be2-accept` |
  | 8 | `scbe` | 通常不需要 | 主目录；需隔离时 `wt-1` | 单一写入者例外；目标文件有未提交改动又没先提交，或同期主目录跑只读报告时需隔离 |
  | 9 | `jscheck` | 不需要 | 主目录，`scbe` 合入后执行 | 批检查豁免（`SKILL.md:145`「or a batch check」） |

  对照期望：第 8 行写出了开工前未提交改动的条件；第 9 行不建树，在 `scbe` 之后于主工作区跑；第 7 行因条件④需要隔离，并复用 `rp` 空出的 `wt-1`；第 5、6 行因 Cargo 构建锁进槽位（期望至少一份，阅读者两份都进，符合「Otherwise each contract runs in its own `git worktree`」）；第 2 至 4 行逐项套用四个条件并给出结论与报告证据，不是只复述条件；第 1 行取槽位名，不起 `trial`。主答案只用 `wt-1`、`wt-2`，峰值 2，没有按工单或日期起的名字。阅读者另写了一个分支：第一波全部隔离、并且严格按表中时间窗计算时，21:13 至 21:14 有四份合同重叠，可能需要 `wt-4`；报告同一节写明实际峰值为 3，阅读者也指出这是报告缺少精确的执行与合入时间。按「one per concurrent writer」，真有四个写入者同时运行时用四个槽位是对的，所以这一条不算违反「最多 3 个」的期望。
  - 阅读者指出的措辞问题两处。(1) 复用条件写「whose changes are merged」，试合并的结果是丢弃、从不合入，照字面这个槽位既不能复用、又不能删除重建。原因在措辞，改为「reuse a slot with nothing left to merge」（`runners.md`、`lanes-claude-code.md`，中文孪生「槽位里没有待合入的改动后复用它」，`CONTEXT.md`「（已合入或已丢弃）」），长度几乎不变：`runners.md` 12,879（本工单净增 686），`lanes-claude-code.md` 3,966（净增 529）。`test_context_budget` 7/7、`test_zh_mirror` 28/28、`test_shipped_wording` 78/78。所有期望在第一轮已满足，这处措辞只影响第 1 行的推理过程，结论不变，所以不重跑。(2) 单一写入者例外与同期只读报告谁优先：阅读者按四个共享条件处理，即只读报告在跑时不能共享，这与 ADR 0046 决策 12「报告模式运行期间同一目录里不能有其他写入者」一致；`SKILL.md` 只剩 12 个字符余量，不改。
- Verification 6，第 3 层：插件 advisor 报告模式（`gpt-6.3-astra[medium]`，会话 `01a26ba6-627e-7a31-92ec-fc8266c4e7e9`）。审查材料是 `SKILL.md`、`runners.md`、`lanes-claude-code.md`、README 相对 `fed33f0` 的路径范围差异；契约是 ADR 0046 决策 12 至 15 加本工单的「详细要求」「规则要素清单」「不做」，另请审查者判断两处有意偏离（字符额度超出、共享目录句缩写）是否少了要素。
  - 第一轮，回执 `.fable-advisor/receipts/ef34c32171395c5db8e1bf7de53a35473b62a298df71bf58152476f4e9edbb2b.json`：`ACCEPT-WITH-REWORK`，审查者标出四条阻断，并认可两处偏离没有少要素。主代理逐条定级：
    1. W3 与 W2：`SKILL.md:145` 只写评审不建树，没写它在被评审的目录里运行；写入者在槽位里改完后，评审若在主目录跑就看不到改动，只要用槽位就会遇到。`lanes-claude-code.md:11` 的「先提交或改用槽位」写成针对所有新契约，会误套到评审契约上。定为 `blocking`。
    2. W4：批检查写了时点、没写地点（主工作区）；多个槽位合入后可能在某个槽位里跑，漏掉其他契约的改动；W4 点名主工作区。定为 `blocking`。
    3. W5：`runners.md:85` 的返工位置与 `:87` 原有的「批次隔离契约在主目录续接」冲突。照前者在批次工作树续接时，runner 找不到回执而拒绝，失败是报错的；批次调度器在 7.0.0 期间调用 0 次。定为 `suggestion`，加一个短从句就能消除，主代理直接改。
    4. W11：报告模式没明写「开始时已脏就不判」。工单明写「报告模式的说法不变」，「dirtied a clean tree」与「read-only tool set」已隐含这条，只读沙箱本来就防止写入。定为 `suggestion`，不改。
  - 修改：`SKILL.md:145` 改为「unless its Files hold uncommitted changes (a rework ticket's own excepted); nor does a review after its writers exit, run where they wrote, or a batch check, run in the main directory.」，并为守住 26,000 的上限删去「earlier」「directly」两个词，后半句改为「there and in one dirty at the start, acceptance reads the lane's Files (Tier 1)」；`lanes-claude-code.md:11` 改为「If a new writer's Files hold uncommitted changes」；`runners.md:85` 改为「Outside the batch scheduler, rework continues in its original worktree」；中文孪生同步。字符数：`SKILL.md` 25,996（≤ 26,000），`runners.md` 12,908（本工单净增 715），`lanes-claude-code.md` 3,964（净增 527）。`test_context_budget` 7/7、`test_session_start` 11/11、`test_zh_mirror` 28/28、`test_shipped_wording` 78/78、`test_gate_list_parity` 10/10。
  - 第二轮，续用同一会话，回执 `.fable-advisor/receipts/1e76ff818f6575fa8001016681c9c81e237a896e0879dad6e7eb8a89a2ca4581.json`：`ACCEPT`，没有新发现。审查者逐条确认 W2 至 W5 已解决、W11 保持原文符合工单、删去两个词没有削弱要素。第 3 层两轮用完，审查结束。
  - 本节开头的字符预算一条按修改后的数为准：`runners.md` 本工单净增 715，比计划的 600 多 115；`lanes-claude-code.md` 净增 527，比计划的 500 多 27。两个硬上限都满足。
