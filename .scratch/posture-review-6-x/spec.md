# 逐单元委派判断、审查分级与批次调度（7.0.0）

Status: ready-for-agent

依据：[ADR 0038](../../docs/adr/0038-per-unit-delegation-judgment.md)（决策 1–18 有约束力）、[ADR 0039](../../docs/adr/0039-review-severity-and-mechanical-checks.md)（决策 1–6 有约束力）。证据：本目录 `problem-report.md`（Gemini 会话写的复盘报告，按他人报告引用）、`evidence/scripts/`（会话 `d08ab455` 的统计脚本），两者脱敏后本机保留，不入库、外部实践稿 `docs/多模型协助.md`（未入库）。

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

执行者按现行规则（6.7.0）定：本目录是上游任务件，所以 `plugin/**` 的改动经 `worker`；`plugin/skills/**`（`routing-profile.md` 除外）与 `plugin/agents/**` 的准则散文经同模派发（`AGENTS.md`「Delegation boundary by artifact class」）。

| 工单 | 内容 | 执行者 | 依赖 |
|---|---|---|---|
| [01](issues/01-delegation-card-and-session-start-hook.md) | 判断卡、开场注入钩子、回执门提示语 | 探针：主代理；判断卡：同模派发；钩子与测试：`codex` 车道 `worker` | 开工前置 |
| [02](issues/02-doctrine-rewrite.md) | 准则散文改写 | 同模派发 | 01 的判断卡验收 |
| [03](issues/03-trim-mechanically-enforced-prose.md) | 删减机械检查守住的散文 | 清单：`explorer`；删减：同模派发 | 02 |
| [04](issues/04-routing-profile-high-risk-acceptance.md) | 路由档案加高风险验收行 | 普通 `worker`（claude 车道） | 无 |
| [05](issues/05-batch-scheduler.md) | 批次调度器 `run-batch.mjs` | `codex` 车道 `worker` | 开工前置 |
| [06](issues/06-readme-manifest-agents.md) | `README.md`、`plugin.json` 描述、`AGENTS.md` | `README.md` 与 `plugin.json`：`worker`；`AGENTS.md`：主代理 | 02、05 |
| [07](issues/07-release-7-0-0.md) | 版本说明书与发布 | 说明书：`worker`；版本字段：主代理；推送与两侧更新：椰椰当次授权 | 01–06 与批次检查 |
| [08](issues/08-global-entry.md) | 全局入口改写（仓外） | 椰椰 | 07 发布后 |

- 隔离：每份契约都在从「开工前置」那次提交建的独立 `git worktree` 里跑。01 的钩子契约、04、05 改的文件互不相交，可以并行。02 与 03 改同一批 md，必须先后进行。
- 协调件由主代理直接写：ADR 0038、ADR 0039、`CONTEXT.md` 词条、各 ADR 的反向指针（已于 2026-12-05 写好）。

## 开工前置

- **先提交一次，所有车道在从这次提交建的工作树里跑。**
  - runner 用 `git status --porcelain` 判断改动（`plugin/scripts/run-codex.mjs:634`），未跟踪的文件也算在内。主工作区里有不属于本任务的未跟踪文件（`ONBOARDING.md`、`outputs/` 等），所以在主工作区里 `no_diff` 永远不会触发，验收也难以归因。
  - 只从 `HEAD` 建工作树也不行：本任务的 ADR、词条、spec 和工单都还没提交，车道读不到它们；工单 01 契约 B 要改的 `receipt-gate.py` 里，还带着尚未提交的 UTF-8 修复。
  - 所以需要椰椰授权一次提交，范围如下：
    - UTF-8 修复：`plugin/hooks/route-gate.py`、`plugin/hooks/receipt-gate.py`、`tests/test_route_gate.py`、`tests/test_receipt_gate.py`；
    - `docs/adr/0038-per-unit-delegation-judgment.md`、`docs/adr/0039-review-severity-and-mechanical-checks.md`，以及 ADR 0008、0013、0014、0022、0030、0036 的状态行反向指针；
    - `CONTEXT.md`；
    - 本目录的 `spec.md`、`issues/`、`evidence/scripts/`。
  - 以下文件经椰椰决定脱敏后不入库（原列出的风险）：
    - `problem-report.md`：里面写有公司客户项目名和 Windows 用户路径。`.scratch/` 是入库的，发布时会推送到 `origin`。不入库的话，ADR 0038、0039 指向它的链接在别的克隆里会失效。
    - `evidence/scripts/`：里面写有两侧的本机路径。
    - `docs/多模型协助.md`：第三方文章的副本，建议不入库；两份 ADR 已注明它未入库。
  - 先前就存在的 `.scratch/tiers-and-routing-6-0/issues/05`、`06` 改动以及其他未跟踪文件不属于本任务，不放进这次提交。

## 椰椰的决定（2026-12-05）

1. 授权「开工前置」所列的那次提交。`problem-report.md` 与 `evidence/scripts/` 脱敏后本机保留，不入库；`docs/多模型协助.md` 不入库。三者已写进本地 `.git/info/exclude`。原文备份在会话 `d08ab455` 的临时目录。
2. 本仓库 `AGENTS.md` 不保留常设的「全程编排」声明；工单 06 的协调件部分按此改写。
3. 探针区分不了非交互会话时，判断卡照常注入（ADR 0038 决策 15）。
4. ADR 0039 决策 4 的解读成立：常规验收保持 `gpt-6.2-sol[medium]`，高风险文件升到 `crux`。

## Batch checks

- **全量测试。** 命令：`for t in tests/test_*.py; do python3 "$t" || echo "FAIL $t"; done`，以及 Windows 侧的 `node tests/test_runner_lifecycle_windows.cjs`。覆盖工单 01–06；执行者：主代理；时点：01–06 全部验收之后、工单 07 之前。结果：pending。
- **加载行为对照。** 这一项依赖模型行为，测试替代不了。发布并完成两侧更新后，在新会话里核对：
  - Claude Code（WSL 与 Windows 各一次）：开场上下文里有判断卡；交一个接口定死的独立后端模块，看到判断行加 `codex` 派发；交一个前端小改，看到 `who=self` 的判断行，并且没有加载编排技能。
  - `claude -p` 会话：按工单 01 的结论，注入或不注入。
  - Grok Build：是否执行插件的 `SessionStart`；不执行时，按技能描述加载。

  执行者：Claude Code 两项由主代理负责；`claude -p` 由主代理负责；Grok Build 由椰椰负责。结果：pending。

## Comments
