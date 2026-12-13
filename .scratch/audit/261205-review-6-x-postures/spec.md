# 逐单元委派判断、审查分级与批次调度（7.0.0）

Status: ready-for-human

依据：[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md)（决策 1–18 有约束力）、[ADR 0039](../../../docs/adr/0039-review-severity-and-mechanical-checks.md)（决策 1–6 有约束力）。证据：本目录 `problem-report.md`（Gemini 会话写的复盘报告，按他人报告引用）、`evidence/scripts/`（会话 `d08ab455` 的统计脚本），两者脱敏后本机保留，不入库、外部实践稿 `docs/多模型协助.md`（未入库）。

## 目标

- 主代理按工作单元判断谁来做，不再按任务件是否存在锁定整个会话的姿态。
- 判断规则在每个主会话开场就在上下文里；编排技能正文只在派发、验收或咨询 `advisor` 时加载。
- 小改动不再被拖进契约与多轮车道；接口定死、和页面无关的独立后端模块默认交给 `codex` 车道。
- 审查发现分阻断与建议两级，最多两轮；机械检查守住的规则从散文删掉。
- 多份 runner 契约可以交给批次调度器一次跑完，主会话只被唤醒一次。

## 证据（基线）

复盘条件按同样的口径重跑。数字来自关键词与编辑记录的归类，属于推断。

| 指标 | 基线 | 来源 |
|---|---|---|
| 加载编排技能却零派发 | 6.x 以来 92 次加载中 15 次 | `evidence/scripts/stats_cc.py` 输出与临时查询 |
| 主代理自己改的后端代码 | 6.7.0 之后 93 处；后端改动多的 14 个会话只有 6 个用了插件 | `posture_stats.py`、`fit_stats.py` 输出与临时查询 |
| 只改 1 个文件的 claude 车道 `worker` | 23 个，其中约 7 个只写了 1 到 34 行；契约长度中位数 3,264 字符 | `one_file_workers.py` |
| 自主委派（无任务件、无用户指令） | 81 个派发会话中 1 个 | 他人报告第 1 节 |
| 编排姿态下主代理直改交付物 | 33 个会话 | 他人报告第 6.2 节 |

盲区：写入行数只统计 `Edit` 与 `Write`，170 个 `worker` 里约 100 个主要用 Bash 改文件；「多轮车道」没有统计。

## 计划

**实施时的工作规则。** 实施期间按现行 6.7.0 插件与本仓库现行 `AGENTS.md` 工作。ADR 0038、0039 描述的是要交付的新行为，7.0.0 发布之前不用于实施本身：判断卡、逐单元判断、收尾修补、用自带 `advisor` 工具代替插件 `advisor`，都不能作为本任务跳过 `worker`、同模派发或插件 `advisor` 的理由。例外：工单 09 按该工单「执行规则与单元」指定执行者（椰椰 2026-12-06 决定，见工单 09）。

执行者按现行规则（6.7.0）定：本目录是上游任务件，所以 `plugin/**` 的改动经 `worker`；`plugin/skills/**`（`routing-profile.md` 除外）与 `plugin/agents/**` 的准则散文经同模派发（`AGENTS.md`「Delegation boundary by artifact class」）。

| 工单 | 内容 | 执行者 | 依赖 |
|---|---|---|---|
| [01](issues/01-delegation-card-and-session-start-hook.md) | 判断卡、开场注入钩子、回执门提示语 | 探针：主代理；判断卡：同模派发；钩子与测试：`codex` 车道 `worker` | 开工前置 |
| [02](issues/02-doctrine-rewrite.md) | 准则散文改写 | 同模派发 | 01 的判断卡验收 |
| [03](issues/03-trim-mechanically-enforced-prose.md) | 删减机械检查守住的散文；`runners.md` 写调度器用法 | 清单：`explorer`；删减与用法：同模派发 | 02、05 |
| [04](issues/04-routing-profile-high-risk-acceptance.md) | 路由档案加高风险验收行 | 普通 `worker`（claude 车道） | 无 |
| [05](issues/05-batch-scheduler.md) | 批次调度器 `run-batch.mjs` | `codex` 车道 `worker` | 开工前置 |
| [06](issues/06-readme-manifest-agents.md) | `README.md`、`plugin.json` 描述、`AGENTS.md` | `README.md` 与 `plugin.json`：`worker`；`AGENTS.md`：主代理 | 02、05 |
| [07](issues/07-release-7-0-0.md) | 版本说明书与发布 | 说明书：`worker`；版本字段：主代理；推送与两侧更新：椰椰当次授权 | 01–06、09 与批次检查 |
| [09](issues/09-prose-delegation-and-traceability.md) | 文字类改动的委派边界与制度化追溯 | 按工单 09「执行规则与单元」 | 无 |
| [08](issues/08-global-entry.md) | 全局入口改写（仓外） | 椰椰 | 07 发布后 |

- 隔离：每份契约都在从「开工前置」那次提交建的独立 `git worktree` 里跑。01 的钩子契约、04、05 改的文件互不相交，可以并行。02 与 03 改同一批 md，必须先后进行。
- 协调件由主代理直接写：ADR 0038、ADR 0039、`CONTEXT.md` 词条、各 ADR 的反向指针（已于 2026-12-05 写好）。

## 开工前置

- **已完成：** 2026-12-05 的提交 `fe95a72`（本地 `main`，未推送），内容为 UTF-8 修复、ADR 0038 与 0039 及反向指针、`CONTEXT.md`、本目录的 spec 与工单。
- **runner 车道（`codex`、`grok`）在独立工作树里跑**，工作树用 `git worktree add` 从包含当前 spec 与工单的提交建。理由：runner 用 `git status --porcelain` 判断改动（`plugin/scripts/run-codex.mjs:634`），未跟踪的文件也算在内；主工作区里有不属于本任务的未跟踪文件，`no_diff` 不会触发，验收也难以归因。`fe95a72` 里是修订前的版本；2026-12-05 冷读修订（本节、「计划」、「椰椰的决定」第 5 项，工单 01、02、03、05、07）提交之后才满足这一条。
- **经 Agent 工具派发的 claude 车道（同模派发、`worker`、`explorer`）在主工作区工作**；两份契约同时运行时，各用自己的工作树（`lanes-claude-code.md` 第 25 行）。
- **runner 产出合回主工作区。** runner 契约验收通过后，主代理把工作树的差异（含新建文件）应用到主工作区，再派发依赖它的工单。依赖方在主工作区工作时，不需要为此提交。
- **必须先提交的一处：** 工单 01 契约 B（`codex`）的钩子读取契约 A 的判断卡，所以契约 A 验收后要先提交判断卡及其孪生，再为契约 B 建工作树。探针结果写进契约 B 正文，不靠这次提交传递。
- **提交授权。** 以上提交按「椰椰的决定」第 6 项执行，不必逐次询问；推送仍需椰椰当次授权。
- **runner 车道看不到未提交的修改。** runner 车道按路径读工作树里的工单。主代理在工单里新写的内容（工单 01 的探针结果、工单 03 的删减清单），写进契约正文交给车道；或者先提交再派发，提交需椰椰当次授权。
- **只在本机、不入库的文件**（椰椰决定，已写进本地 `.git/info/exclude`）：`problem-report.md` 与 `evidence/scripts/`（均已脱敏）、`docs/多模型协助.md`。实施不需要它们，工作树里也没有它们。
- 先前就存在的 `.scratch/feature/260927-introduce-tiers-and-routing-6-0-0/issues/05`、`06` 改动和其他未跟踪文件不属于本任务，不提交，也不改。

## 椰椰的决定（2026-12-05）

1. 授权「开工前置」所列的那次提交。`problem-report.md` 与 `evidence/scripts/` 脱敏后本机保留，不入库；`docs/多模型协助.md` 不入库。三者已写进本地 `.git/info/exclude`。原文备份在会话 `d08ab455` 的临时目录。
2. 本仓库 `AGENTS.md` 不保留常设的「全程编排」声明；工单 06 的协调件部分按此改写。
3. 探针区分不了非交互会话时，判断卡照常注入（ADR 0038 决策 15）。
4. ADR 0039 决策 4 的解读成立：常规验收保持 `gpt-6.2-sol[medium]`，高风险文件升到 `crux`。
5. 版本号 7.0.0（major）已确认：椰椰选定调度器与核心改动「同版 7.0.0」，满足 `docs/agents/plugin-release.md` 对 major 版本须经用户确认的要求。
6. 本任务范围内的提交授权（2026-12-05）：执行者可以在本地 `main` 上提交本任务的产出，不必逐次询问。范围是各工单 Files 与协调件列出的路径和本目录；不含 `problem-report.md`、`evidence/`、`docs/多模型协助.md` 与 `.scratch/feature/260927-introduce-tiers-and-routing-6-0-0/`。推送到 `origin`、两侧更新与发布仍需椰椰当次授权。

## Batch checks

- **全量测试。** 命令：`for t in tests/test_*.py; do python3 "$t" || echo "FAIL $t"; done`，以及 Windows 侧的 `node tests/test_runner_lifecycle_windows.cjs`。覆盖工单 01–06；执行者：主代理；时点：01–06 全部验收之后、工单 07 之前。结果：**passed**（2026-12-05，提交 `3049202`）。
  - WSL：全部 13 个 `tests/test_*.py` 都通过。第一次全量跑时，`test_runner_lifecycle.py` 的 `pipes: codex drain` 失败一次：那份回执的 `finished_at`（18:15:38.446）早于 `started_at`（18:15:38.682），是墙钟回拨。本任务没改 runner 代码，也没改这个测试（`git diff 76e64b5 HEAD` 对两者为空）。单独复跑一次，30 个 PASS，退出码 0。另外，`test_runner_contract.py` 的 `idle diagnostic` 在实施期间间歇失败过三次（工单 04、02 记录），这次全量跑 25/25 通过。这两处都是先前就有的时间类间歇失败，不归因于本批。
  - Windows：原生 Node 下，`tests/test_runner_lifecycle_windows.cjs` 6 个 PASS，`tests/test_batch_lifecycle_windows.cjs` 1 个 PASS，两者退出码都是 0。
  - 工单 09 的单元 4–6 改动钩子、runner 与调度器，落地后本项连同 Windows 两份 `.cjs` 重跑。结果：**passed**（2026-12-06，单元 4、7 提交前的工作树）。
    - WSL：13 个 `tests/test_*.py` 全部通过（含新增的 `test_flag.py`、`test_telemetry.py`、`test_audit_telemetry.py`）。
    - Windows 原生 Node：两份 `.cjs` 都是 PASS。
    - Windows `py`（经 `\\wsl.localhost` 路径）：`test_telemetry.py` 9 个、`test_flag.py` 8 个、`test_route_gate.py` 45 个、`test_receipt_gate.py` 12 个都通过。`test_telemetry.py` 起初 9 个用例出错，原因是测试把 Windows 路径放进 `NODE_OPTIONS` 的双引号里，Node 把反斜杠当转义符，预载脚本加载失败；改为正斜杠路径后通过。`test_session_start.py` 的 GBK 用例与 `test_runner_contract.py`（2/24 通过）在基线 `63719a7` 上同样失败，失败用例相同；`test_batch_scheduler.py` 在两边停在同一个断言上，其后的用例在 Windows `py` 下没有执行，由 WSL 覆盖。这些失败的原因是 Windows 缺 `git` 与 `true`、控制台为 GBK，不归因于本批。
    - 两侧真实 home 下都没有 `~/.fable-advisor/telemetry.jsonl`，测试没有写入真实台账。
  - 发布前复跑（2026-12-06，HEAD `43dd313`）：**passed**。WSL 13 个 `tests/test_*.py` 退出码都是 0。Windows 两份 `.cjs` 没有重跑；`git diff 65714da..HEAD -- plugin/scripts plugin/hooks tests` 为空，上一项的 Windows 结果仍然有效。
- **加载行为对照。** 这一项依赖模型行为，测试替代不了。发布并完成两侧更新后，在新会话里核对：
  - Claude Code（WSL 与 Windows 各一次）：开场上下文里有判断卡；交一个接口定死的独立后端模块，看到判断行加 `codex` 派发；交一个前端小改，看到 `who=self` 的判断行，并且没有加载编排技能。
  - `claude -p` 会话：按工单 01 的结论，注入或不注入。
  - Grok Build：是否执行插件的 `SessionStart`；不执行时，按技能描述加载。
  - 台账（工单 09）：两侧 `~/.fable-advisor/telemetry.jsonl` 出现 `session_start` 记录；跑一次 runner 后出现 `runner_receipt`，它的 `main_session_id` 等于主会话 id。

  执行者：Claude Code 两项由主代理负责；`claude -p` 由主代理负责；台账一项由主代理负责；Grok Build 由椰椰负责。结果：pending。
- **判断卡字符数基线（工单 09，ADR 0041 复盘口径表条件 0038-6）。** 工单 07 改版本字段时，记下 `plugin/skills/orchestration/delegation-card.md` 的字符数（按 `tests/test_session_start.py` 的计法），写在本项结果里。执行者：主代理。结果：**2,886 字符**（2026-12-06，发布前，工单 12 删去判断卡第 29 行的前言路径后重记，按 `tests/test_session_start.py` 的 `len(read_text())` 计）。此前记录为 2,981 字符（工单 10 第 2 步，改动于 `77ea710`），更早为 2,995 字符（改动于 `6663db0`）。发布前判断卡若再改，重记。

## Comments

- 2026-12-06 跨厂商独立评审验收（Gemini 4 Carbon High，范围 `76e64b5..ca1ff32`）：结论 `ACCEPT-WITH-REWORK`（3 项 `blocking`、5 组 `suggestion`；工单 03 宽检查分歧支持主代理保留规则）。问题清单已记入 [review.md](review.md)，待椰椰统一安排修复。
- 2026-12-06 制度化追溯方案已确认记录（自动台账 `~/.fable-advisor/telemetry.jsonl`、现场打点 `flags.jsonl` 与正典复盘脚本，拟并入 `7.0.0` 同版发布）：按「先记录不动手」写入 [traceability-plan.md](traceability-plan.md)。
- 2026-12-06 全量测试重跑（评审修复之后，`run-batch.mjs` 与测试有改动，`3049202` 的记录失效）：**passed**。WSL 13 个 `tests/test_*.py` 退出码都是 0，完整输出在 [evidence/full-tests-2026-12-06.log](evidence/full-tests-2026-12-06.log)。Windows 原生 Node 下 `tests/test_runner_lifecycle_windows.cjs` 6 个 PASS、`tests/test_batch_lifecycle_windows.cjs` 1 个 PASS，退出码都是 0（在 Windows 临时目录里的 `plugin/`、`tests/` 副本上跑，跑完已删除）。修复结果见 [review.md](review.md) 第六节。
- 2026-12-06 按磁盘独立参照源划分委派边界已确认记录（无磁盘参照源的立源型文字由主代理亲写，立源落盘后再将镜像同步、多源说明书或模块实现委派车道，多源综合长文不低于 `crux` 或同模派发，本仓 `AGENTS.md` 同模范围扩至 `README.md` 与 `docs/manuals/**`）：按「先记录不动手」写入 [prose-delegation-plan.md](prose-delegation-plan.md)。
- 2026-12-06 跨厂商独立发布前评审与残留审计（Gemini 4 Carbon High，范围 `76e64b5..43dd313`）：补记规划与契约核对 6 项缺口、会话残留与归属层完整审计表（R1–R15）、「姿态」降级方案及四层代码替代文本精简路径，详见 [review.md](review.md) 第八节；本轮仅写入评审记录，未修改任何交付物、未暂存、未提交。
- 2026-12-06 发布前整改合并定案（椰椰确认）：整合第七节与第八节评审结论，确立姿态退役、C1 六项代码改造范围、按 ADR 0040 先立源再派衍生的分工及 D1/C1/E1/D2 实施总清单，写入 [review.md](review.md) 第九节，供主会话直接开工，完工后交跨厂商会话独立验收。
- 2026-12-06 二次代码替代文本与面向代理精简补充方案（椰椰确认）：针对工单 10 后体量仅净减 8.5% 的复盘，确立散文验收豁免条款、第二批代码化改造（C2-1 至 C2-5）、拆分按需文档及主干文件预设硬预算锁（主会话常规加载目标降至约 5.0–5.25 万字符，较 43dd313 累计净减 36%–39%），写入 [review.md](review.md) 第十一节，供主会话按工单 12 实施（完成后增量同步工单 11 图示版说明书并一并终验）。
- 2026-12-06 工单 12（`512e427..29e90bb`）与工单 11 版本说明书跨厂商联合终验（Gemini 4 Carbon High）：结论 `ACCEPT-WITH-REWORK`（4 项单句级 `blocking` `B1`–`B4` 及 5 项 `suggestion` `S1`–`S5`）；随包英文文档已压至 `77,731` 字符（`-31.4%`），主会话 5 份核心加载路径压至 `48,285` 字符（`-41.0%`）；验收详情见 [review.md](review.md) 第十二节。
- 2026-12-06 工单 12 与工单 11 版本说明书返工复验结案（Gemini 4 Carbon High，范围 `29e90bb..1805c5c`）：结论 `ACCEPT`（`B1` 至 `B4` 与 `S1` 至 `S5` 全部闭环，零残余阻断项）；随包英文文档最终定格为 `77,757` 字符（`-31.3%`），主会话 5 份核心加载路径定格为 `48,311` 字符（`-41.0%`），WSL 全部 15 个测试与说明书结构校验通过，`7.0.0` 具备发版条件；详见 [review.md](review.md) 第十三节。
