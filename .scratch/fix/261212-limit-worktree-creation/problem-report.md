# 编排工作树过度创建：现状调查与改动清单

Status: resolved

日期：`2026-12-12`。统计范围：`2026-10-01` 至 `2026-12-12` 的 `cc-usage` 调用记录、`codey` 与 `cc-usage` 仓库同步及开发记录，以及 `fable-advisor` 规则与脚本基线。

关联文档：[ADR 0009](../../../docs/adr/0009-grok-lane-dewrapper-runner.md)、[ADR 0018](../../../docs/adr/0018-post-5-1-tuning.md)、[ADR 0030](../../../docs/adr/0030-global-plan-route-gate-reuse-window.md)、[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md)、[ADR 0044](../../../docs/adr/0044-code-over-prose-round-two.md)、[SKILL.md](../../../plugin/skills/orchestration/SKILL.md)、[lanes-claude-code.md](../../../plugin/skills/orchestration/lanes-claude-code.md)、[runners.md](../../../plugin/skills/orchestration/runners.md)、[batch-scheduler.md](../../../plugin/skills/orchestration/batch-scheduler.md)、[run-batch.mjs](../../../plugin/scripts/run-batch.mjs)、[test_context_budget.py](../../../tests/test_context_budget.py)、[plugin-release.md](../../../docs/agents/plugin-release.md)。

说明：本文每项陈述标明「已核实」或「推断」。「已核实」指直接读取本机 `cc-usage` 数据库与接口、仓库 Git 历史、任务记录、会话记录与源码得到的结果；模型选路与保守决策归因一律标为「推断」。Windows 客户工作项目与本机家目录路径统一用占位符代替（如 `<Windows 客户项目>`、`<repo>`、`<wt-root>`），会话编号保留前 8 位供本机复查。

## 1. 现象与核心结论（已核实）

1. **`cc-usage` 中的「40+ 工作树」是历史累计与规则叠加计数，不是并发数。**
   - `cc-usage` 设置页「工作树归并」列表只增不减：工作树目录在用完删除后，关联记录仍永久保留，并把 `git` 自动探测条目、用户声明规则与内置规则合并计数。
   - `codey` 在 `cc-usage` 界面显示 `48` 条（`44` 条 `git` 探测记录加上 `4` 条调用数为 `0` 的声明规则；`4` 条规则命中的目录已被 `git` 记录覆盖）。
   - `cc-usage` 在 `cc-usage` 界面显示 `41` 条（`32` 条 `git` 探测记录、`7` 条通配符声明规则加上 `2` 条内置规则）；受通配符规则折叠已删除目录的影响，数据库 `usage_records` 中实际产生过调用的独立工作树目录共有 `60` 个（覆盖 `Codex` `42` 个、`Antigravity` 蜂群 `13` 个、`Grok` `4` 个与 `Claude Code` `2` 个，其中 `settings-redesign` 跨两个代理）。
2. **真实并发峰值很低，绝大部分时间是单个工作树串行。**
   - 仅统计 `cc-usage` 记录到的工作树，两仓的同时并发峰值均只有 **`3`**；按 1 分钟活跃窗口统计：
     - `codey`（`2026-10-19` 至 `2026-12-12`，`44` 个 `Codex` 工作树）：在全部 `756` 个工作树活跃分钟内，单工作树串行占 `604` 分钟（`79.9%`），`2` 并发占 `128` 分钟（`16.9%`），`3` 并发仅 `24` 分钟（`3.2%`）；峰值 `3` 仅在 `2026-11-18`（`bea`、`bew`、`rp`）与 `2026-12-01`（`be0`、`be1`、`rp`）各出现一次。
     - `cc-usage`（`2026-10-03` 至 `2026-11-24`，`60` 个历史工作树）：在全部 `1,263` 个工作树活跃分钟内，单工作树串行占 `1,094` 分钟（`86.6%`），`2` 并发占 `152` 分钟（`12.0%`），`3` 并发仅 `17` 分钟（`1.3%`）；峰值 `3` 仅出现过 `4` 次短窗口（`10-24`、`11-20` 与 `11-24` 两次）。
   - 计入因共享主仓库项目键而未进入工作树列表的 `Claude Code` 子代理后，历史同时运行峰值仍为个位数：`codey` 最高 `7`（`2026-11-18 21:10` 至 `21:30` UTC+8，`Codex` 侧 `bea`、`bew`、`rp` 与 `Claude Code` 侧 `4` 个子代理）；`cc-usage` 在带工作树运行时的最高并发为 `4`（`2026-11-24 15:10` UTC+8，`3` 个 `Codex` 工作树加 `1` 个 `Claude Code` 子代理）。
3. **跨项目对照显示，问题根源在全局编排规则与工作树使用纪律，不在具体业务仓库代码。**

   统计 `2026-10-01` 至 `2026-12-12` 的全库记录，各项目建树密度对比如下：

   | 项目或分组 | 环境 | 期间调用数 | 历史工作树数 | 每千次调用建树数 | 主要开发模式与编排触发情况 |
   |---|---|---|---|---|---|
   | `CCometixLine` | WSL | `2,550` | `6` | `2.35` | 多代理编排 |
   | `codey` | WSL | `19,669` | `44` | `2.24` | 多代理编排（`orchestration` 触发 `110` 次） |
   | `cc-usage` | WSL | `29,190` | `60` | `2.06` | 多代理编排 + 蜂群（`orchestration` 触发 `274` 次） |
   | `codex-advisor` | WSL | `3,017` | `5` | `1.66` | 多代理编排 |
   | `fable-advisor` | WSL | `6,665` | `10` | `1.50` | 多代理编排（`orchestration` 触发 `107` 次） |
   | 本地单代理与 `<Windows 客户项目>` 代表仓 | Windows | 单仓 `1,100` 至 `10,400` | `0` 至 `1` | 接近 `0` | 单代理串行主力推进（`orchestration` 触发仅 `13` 至 `26` 次） |

   说明：`codey` 与 `cc-usage` 在 WSL 多代理仓库里并不算「异常爱建树」，它们每千次调用建树密度（`2.24` 与 `2.06`）与同环境其他仓库（`1.50` 至 `2.35`）处于同一水平；总数突破 `40` 主要是两个项目的迭代总量是其余 WSL 仓的 `3` 至 `11` 倍。`codey` 与 `cc-usage` 的 `AGENTS.md`、`CLAUDE.md` 与记忆文件均无常驻建树规定，业务仓库自身无需改动。

## 2. 实证个案与非必要工作树分类（已核实）

### 2.1 近期完整样本：`codey` 上游 `v1.7.0` 同步（`2026-12-12`，会话 `5a865b6f`，UTC+8）

该会话共新建 `9` 个临时工作树，实际执行并发峰值为 **`3`**（仅看 `Codex` 车道为 **`2`**）；其中 `be1` 与 `rp` 复用了前轮目录名，因此向 `cc-usage` 列表净增 `3` 条记录（`be2`、`rp1209`、`scbe`）。**全程「多个代理同时改同一个文件」的次数为 `0` 次**——同文件或有前后依赖的合同均按串行排布，工作树隔离的实质是编译单元与 `Cargo` 构建锁、主仓库 Git 索引操作，以及执行器按整目录扫描 `git status` 的限制。

| 序号 | 目录名 | 时段（UTC+8） | 所属波次与并发度 | 用途与代理 | 必要性评估 |
|---|---|---|---|---|---|
| 1 | `trial` | `20:36` | 前置探查（单跑） | 试跑 `67` 个上游提交 `git cherry-pick --no-commit` 测冲突，测完即删 | **合理**：防止大批量试合并污染主仓库 |
| 2 | `be1` | `20:53` 至 `21:13` | 第一波（`3` 并发） | `Codex` 车道精简 `Rust` 依赖 | **合理**：文件不相交，隔离测试/提交与后续只读验收 `be1-accept` |
| 3 | `pg` | `20:53` 至 `21:19` | 第一波（`3` 并发） | `Claude Code` 子代理改页面脚本 | **合理**：与 `be1`、`scfe` 并行，互不干扰编译与提交 |
| 4 | `scfe` | `20:53` 至 `21:14` | 第一波（`3` 并发） | `Claude Code` 子代理改存储清理控制台界面 | **合理**：与 `be1`、`pg` 并行 |
| 5 | `rp` | `21:13` 至 `21:27` | 第二波（`3` 并发转 `2`） | `Codex` 车道适配 `webview.asar` 与页面补丁 | **合理**：与 `be2` 同为 `Rust` 合同，隔离 `Cargo` 构建锁与 `changed_files` 判定 |
| 6 | `be2` | `21:13` 至 `21:51` | 第二波（`3` 并发转 `2`） | `Codex` 车道移植后端修复及返工 | **合理**：与 `rp`、`rp1209` 并行 |
| 7 | `rp1209` | `21:27` 至 `21:35` | 第二波续做（`2` 并发） | `Codex` 车道适配新版安装包补丁（`4` 分钟改 `2` 文件） | **隔离合理但命名多余**：当时主仓跑只读 `be2-accept` 需隔离，但可直接复用刚删除的 `rp` 目录名，不必新起目录 |
| 8 | `scbe` | `21:51` 后 | 第三波（代码合同并发 `1`） | `Codex` 车道移植存储清理后端 | **非并发刚需**：启动时前 `6` 份代码合同已全部合入，单起树主要为沿用流程惯例把主仓留给后续验收与文档 |
| 9 | `jscheck` | `22:10` 后 | 收尾抢跑检查（无写入） | `scbe` 未合入时单独建树提前跑 `node --check`、`tsc` 与 JS 测试 | **不需要**：全部合同合入后仍须复跑全量宽检查，属于只为抢跑几分钟而额外建树 |

### 2.2 历史全量中的四类非必要工作树（`codey` `44` 个与 `cc-usage` `60` 个）

按调用时间戳与会话区间核对重叠关系，历史上存在四类明确可削减或可折叠的工作树：

1. **纯单跑、零并发的工作树**：全程不与任何其他工作树、子代理或主仓库执行器时间重叠。`codey` 共有 **`3` 个**（`scbe`、`tfix`、`codey-ci-pack-sync`），`cc-usage` 共有 **`8` 个**（含 `2026-11-20` 后半程已转为串行的 `4` 个蜂群目录、`c5`、`r1005-backend` 与 `2` 个早期 `Grok` 测试目录）。
2. **只读评审或 `1` 至 `4` 分钟微调单起新树**：例如 `cc-usage` 的 `r1004-review`、`r1005-review-b` 至 `r1005-review-e`、`cc-usage-review`、`cc-usage-review2`、`cc-usage-t07fix`、`cc-usage-pifix`，以及 `codey` 的 `tclippy`、`tdocs`、`tfix`、`rp1209`。只读评审无需独立可写目录，短小修复在原树尚未合入时应就地返工，原树已删且无并发时应在主工作区直接完成。
3. **单步串行阶段仍调用原生蜂群共享副本模式**：`2026-11-20` `08:48` 至 `12:22`（UTC+8）`cc-usage` 界面改版，`3.5` 小时内产生 `20` 个工作树，但时间线呈逐批接力推进，并发峰值 `3` 累计不足 `3` 分钟；后半程只剩单步串行修复（如 `b7fix`、`v15fix`）时仍通过 `Antigravity` 蜂群 `workspace: "share"` 派发，持续自动生成带随机后缀的新目录。
4. **每次换用一次性任务目录名而非固定槽位**：两个仓库工作树真实峰值仅 `2` 至 `3`，但习惯按工单号或日期拼出唯一目录名（如 `cc-usage-1008-01`、`t21be` 至 `t34fe`、`cc-usage-wt-A` 至 `G`）。`codey` 跨多轮复用 `be1` 与 `rp` 的实例说明，合入清理后复名即可把隔离目录数量锁定在并发上限内。

## 3. 成因分析

1. **底层技术诱因：`run-codex.mjs` 依赖整目录 `git status`（已核实）。**
   [ADR 0009](../../../docs/adr/0009-grok-lane-dewrapper-runner.md) 追记与 [ADR 0018](../../../docs/adr/0018-post-5-1-tuning.md) 为防止执行器静默空跑，按整个工作目录的 `git status --porcelain` 判定 `no_diff` 与 `unexpected_diff`（[runners.md](../../../plugin/skills/orchestration/runners.md) 第 11、91 行），确立了「派执行器前目录必须干净」的前提。
2. **制度爆发起点：`6.2.0` 并发隔离硬规则（已核实）。**
   [ADR 0030](../../../docs/adr/0030-global-plan-route-gate-reuse-window.md) 决策 1（`2026-10-04`）针对前期逐票串行过慢的问题，首次在编排技能中写入「同时进行的契约若共用一个工作目录，就各用一个独立的工作目录」。时间线与两仓爆发完全重合：`cc-usage` 在 `2026-07-25` 至 `2026-10-02` 为 `0` 个工作树，从 `2026-10-03` 至 `10-04` 开始大量建树；`codey` 在 `2026-08-05` 至 `2026-10-18` 为 `0` 个工作树，从 `2026-10-19` 起启用并在 `10-27` 集中爆发。
3. **现行规则缺口：只写了「何时隔离」，未写「何时不许建树」与「目录复名」（条文已核实，行为倾向为推断）。**
   [ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 13（[SKILL.md](../../../plugin/skills/orchestration/SKILL.md) 第 143 行、[lanes-claude-code.md](../../../plugin/skills/orchestration/lanes-claude-code.md) 第 11 行）虽允许满足四项条件时共享工作区，但仍存在三项缺失：未明确禁止为纯单跑合同、只读评审或宽检查单独建树；未约定并发隔离应复用固定槽位名；批调度器 [run-batch.mjs](../../../plugin/scripts/run-batch.mjs) 第 264 至 277 行默认生成 `.fable-advisor/worktrees/${contract.id}`。主代理在面对可能触发 `unexpected_diff`、`no_diff` 或提交冲突时，倾向采取「每单元新建一次性命名工作树」的最保守策略（推断）。
4. **外部放大因素（已核实）。**
   业务仓后续同步计划沿用早先模板中的「每份并行合同一个游离头工作目录」写法；伴随插件 `gemini-advisor` 的原生 `/swarm`（`workspace: "share"`）在收尾串行阶段仍被调用，进一步放大了目录数量。

## 4. 拟定改动清单（待决策与排期）

### 4.1 实施前必须遵守的仓库约束（已核实）

1. **字符预算硬上限（[ADR 0044](../../../docs/adr/0044-code-over-prose-round-two.md) 决策 8，[test_context_budget.py](../../../tests/test_context_budget.py)）：** 严禁为增补规则而上调上限；紧缩余量不足的文件时若需删除独立判断规则，须先过决策类型门。当前各文件字符数与余量实测如下：
   - `plugin/skills/orchestration/SKILL.md`：`25,949 / 26,000`（余量 **`51`** 字符）
   - `plugin/skills/orchestration/batch-scheduler.md`：`5,188 / 5,200`（余量 **`12`** 字符）
   - `plugin/skills/orchestration/lanes-claude-code.md`：`3,437 / 4,000`（余量 **`563`** 字符）
   - `plugin/skills/orchestration/runners.md`：`11,047 / 15,000`（余量 **`3,953`** 字符）
   - `plugin/skills/orchestration/delegation-card.md`：`2,886 / 3,000`（余量 **`114`** 字符，由 `tests/test_session_start.py` 校验）
2. **中文镜像同步与交付文案规范（`AGENTS.md`）：** 改动任何 `plugin/**/*.md` 须在同一提交更新 `docs/zh/` 对应孪生；交付文案只写定案规则与生效理由，不写历史演进或日期，型号须使用规范记法（如 `opus-5-5`、`sonnet-5-5`、`gpt-6.2-sol`、`gpt-6.2-astra`）。
3. **流程门：** 修改编排规则与调度器路径策略涉及决策类型门，定案前须咨询顾问并由椰椰确认，完成后按 [plugin-release.md](../../../docs/agents/plugin-release.md) 发版更新双侧。

### 4.2 分级改动项清单

- **P0-1：补齐「何时禁止新建工作树」的反向边界**
  - **涉及文件：** `plugin/skills/orchestration/SKILL.md`（`## Parallelism` 第 143 行 `isolation`）、`plugin/skills/orchestration/lanes-claude-code.md`（第 11 行）、`plugin/skills/orchestration/runners.md`（第 11、77、91 行），以及 `docs/zh/skills/orchestration/` 对应中文孪生。
  - **改动内容：**
    1. **单一写入不建树：** 主工作区干净且无并发只读报告执行器运行时，单一写入合同直接在主工作区执行，不为「保持干净待提交」或顺手改协调文档而另建工作树。
    2. **只读任务与宽检查不建树：** `mode: "report"` 评审、调查任务与宽检查（如 `tsc`、全量单测、构建检查）不得为自身单建可写工作树；宽检查须等覆盖合同全部合入后再在主工作区运行一次，不建临时树提前抢跑。
    3. **返工优先就地续跑：** 原工作树未合入删除前，返工直接在原工作树续跑；原树已删除且此时无其他并发写入时，短小修复直接在主工作区完成。
  - **预算落位：** `SKILL.md` 仅余 `51` 字符，不新增大段说明；通过精简第 143 行既有措辞加入一句总纲约束（单跑、只读报告与宽检查不建工作树），具体细则写入 `runners.md`（余 `3,953` 字符）与 `lanes-claude-code.md`（余 `563` 字符）。

- **P0-2：建立工作树固定槽位命名与复用规范**
  - **涉及文件：** `plugin/skills/orchestration/runners.md`（第 77 行）、`plugin/skills/orchestration/lanes-claude-code.md`（第 11 行），以及对应 `docs/zh/` 孪生。
  - **改动内容：** 确因四条件不满足而需要并发隔离时，要求从固定槽位池命名（例如 `<wt-root>/wt-1`、`wt-2`、`wt-3` 或按角色固定少数槽位）取用目录，合入清理后由后续波次或后续修复直接复用同一槽位名，不再按工单号或日期每次生成一次性新目录名。

- **P1-3（待决策是否同步实施）：`run-batch.mjs` 固定槽位分配与误隔离拦截**
  - **涉及文件：** `plugin/scripts/run-batch.mjs`（`prepareWorktree` 第 264 至 277 行及清单校验）、`plugin/skills/orchestration/batch-scheduler.md`（第 27、38 行，当前仅余 `12` 字符，修改须同步压减同段旧句）、`docs/zh/skills/orchestration/batch-scheduler.md`、`tests/test_batch_scheduler.py`、`tests/test_batch_lifecycle_windows.cjs`。
  - **二选一方案：**
    - **选项 A（建议先行）：** 先仅实施 `P0-1` 与 `P0-2` 的编排文案约束，`run-batch.mjs` 暂不修改。理由：`7.0.0` 实测期间 `run-batch.mjs` 调用为 `0` 次，当前冗余工作树主要由主代理手工执行 `git worktree add` 产生。
    - **选项 B（规则与调度器联动）：** 将 `prepareWorktree` 的 `.fable-advisor/worktrees/${contract.id}` 改为按并发槽位分配（如 `slot-1`、`slot-2`，批结束清理已合入槽位或显式提示复用），并在清单校验中对 `mode: "report"` 且 `isolate: true` 的合同直接判 `batch_invalid`。

- **P2-4（远期观察，暂不实施）：`run-codex.mjs` 改为路径范围或基线差分检测**
  - **说明：** 从根源解除 `changed_files`、`no_diff` 与 `unexpected_diff` 对整目录 `git status` 干净的依赖（呼应 [ADR 0018](../../../docs/adr/0018-post-5-1-tuning.md) 第 41 行复盘条件），使互不重叠的文件甚至在提交前也可安全共享目录；因涉及回执口径、未跟踪文件与跨平台 Git 边界，回归面大，建议在 `P0` 落地并观察一至两轮大型同步任务后再评估是否立项。

### 4.3 仓外关联项（不属 `fable-advisor` 代码改动范围）

1. **`gemini-advisor`：** 现行规则已限定仅在存在 `2` 个及以上不重叠可写模块时才启用原生 `/swarm`（`workspace: "share"`），可补充明确「转为串行收尾或 `1` 至 `2` 分钟小修时由主会话直接处理，不再新开 `share` 工作者」。
2. **业务仓库（`codey`、`cc-usage`）：** 无需修改仓库代码或常驻规范文档；后续新起大型同步计划时按新版 `fable-advisor` 规则执行，不再沿用旧计划中的「每合同独立一次性命名工作树」写法。

### 4.4 后续实施时的验证清单

1. `python3 tests/test_context_budget.py`：核验全部运行时文档均未突破 `ADR 0044` 硬上限。
2. `python3 tests/test_zh_mirror.py`：核验 `plugin/**/*.md` 与 `docs/zh/` 中文孪生一一对应。
3. `python3 tests/test_shipped_wording.py`：核验交付文案口径与规范型号记法。
4. 如落地 `P1-3`：`python3 tests/test_batch_scheduler.py` 与 `node tests/test_batch_lifecycle_windows.cjs` 通过。
5. 实效复盘观测：发布更新后观察 `2` 至 `4` 轮多合同任务，核对「纯单跑建树数为 `0`」「宽检查单独建树数为 `0`」「新建工作树收敛于固定槽位名」。

## Comments

- 2026-12-13 文档整理清账：状态由 `needs-triage` 改为 `resolved`。已随版本发布，依据见 `.scratch/refactor/261213-reorganize-process-docs/issues/01-converge-statuses.md` A 组。P1-3（批次调度器的槽位）记为 ADR 0046 决策 15 的已知缺口。
