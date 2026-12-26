# 0044 — 第二批代码替代文本：散文验收豁免、C2-1 至 C2-5、批次调度器拆为按需文件、预设硬上限

- **Status**: accepted（2026-12-06 椰椰确认 `.scratch/audit/261205-review-6-x-postures/review.md` 第十一节；未发布，并入 7.0.0；决策 7、8 的按需文件与预设上限延续到 `plan-gate.md` 与 `agy-lane.md`，见 [ADR 0045](./0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 8；决策 2 已被 [ADR 0048](./0048-gate-scope-and-non-git-runners.md) 决策 11 修订，见「2026-12-19 追记」；决策 5 已被 [ADR 0050](./0050-shrink-function-surface-reminders-not-refusals.md) 决策 1 撤回，决策 4、7 随批次调度器删除而失效，见「2026-12-21 追记」；决策 8 的上限数值已由 [ADR 0053](./0053-text-self-check-and-manual-visible-tables.md) 决策 2 下调，并新增 `README.md`；决策 6 按六个代理文件名注入前言已被 [ADR 0054](./0054-widen-worker-default-review-slim-docs.md) 决策 4 改为 `worker` 与 `advisor` 两个，决策 8 的上限数值再由其决策 7 更新）
- **Date**: 2026-12-06
- **影响范围**:
  - 代码：`plugin/scripts/run-codex.mjs`、`plugin/scripts/run-batch.mjs`、`plugin/hooks/route-gate.py`、`plugin/hooks/hooks.json`，新增 `plugin/hooks/subagent-start.py`。
  - 运行时 md：`plugin/skills/orchestration/` 下 `SKILL.md`、`runners.md`、`lanes-claude-code.md`、`delegation-card.md`、`lane-preamble.md`、`handoff-lane.md`、`lanes-other-hosts.md`，新增 `batch-scheduler.md`；`plugin/agents/*.md`；以上的 `docs/zh/` 孪生；`README.md`。
  - 测试：`tests/test_runner_contract.py`、`tests/test_batch_scheduler.py`、`tests/test_route_gate.py`、`tests/test_session_start.py`、`tests/test_context_budget.py`，新增 `tests/test_subagent_start.py`。
- **关联**: 修订 [ADR 0043](./0043-posture-retirement-and-code-over-prose.md) 决策 10（上限的定法与数值）与「未采纳」第 2 条（拦截 Bash 轮询循环的钩子）；扩展 ADR 0043 决策 3 的口径；把 [ADR 0034](./0034-lane-session-title-marker.md) 决策 3、4 的标题边界交给 runner 检查；分工按 [ADR 0040](./0040-prose-delegation-by-on-disk-reference.md)。任务件：[工单 12](../../.scratch/audit/261205-review-6-x-postures/issues/12-code-over-prose-round-two.md)。

## 背景

工单 10 在 `512e427` 结项后，`plugin/**/*.md` 共 20 份、103,587 字符，比 `43dd313`（113,239）只少 8.5%。主会话最高加载路径（判断卡、`SKILL.md`、`routing-profile.md`、`lanes-claude-code.md`、`runners.md`）共 73,886 字符，比基线 81,866 只少 9.7%；`SKILL.md` 只少 2.8%。原因有三个：

- 确定性的处置仍写在散文里。
- 文字仍按人类读者写，带铺垫和复述。
- 插件内部的散文复核要求静态文字穷举代码分支。主代理因此补回约 1,380 字符，再按回涨后的字数加 3% 定上限。

## 决策

1. **三条准则。** 它们接续 ADR 0043 决策 3，用于本轮和以后各轮的裁剪。
   1. 确定性意图和低频异常的处置写进代码。参数边界、运行标记交接、工具误用和低频故障，只要运行器或钩子能直接校验或闭环处理，或者能在事件发生时写进拒绝信息、回执的 `reason` 或 `next_action`，就由代码表达，静态文字不再预先写出。
   2. 运行时文字的读者是执行的模型。以下内容删去：认识论铺垫、没有操作后果的原理解释、同一文件里的复述、已被代码报错覆盖的静态示例、字面自明的 JSON 字段解说。只在单批次有两份以上运行器契约时才用到的批次调度器，拆成按需读取的文件。
   3. **散文验收豁免。** 一个分支如果由钩子或运行器确定性执行，并且拒绝信息、回执的 `reason` 或 `next_action`、或自动注入的上下文给出了可执行的指引，静态文字就故意不写它。范围包括路由门细则、参数校验、进程终止的平台差异与未退出告警、运行标记交接、报告模式内部的错误优先级。插件内部和跨厂商的第 3 层散文验收只核查两件事：没有写进代码的判断规则是否准确；已写出的引用是否与代码一致。「静态文字没有穷举代码分支」不判为 `blocking`。

2. **C2-1：runner 检查 `title` 的边界。** `run-codex.mjs` 的 `normalizeSpec` 拒绝以下 `title`，判 `spec_invalid`：
   - 去掉首尾空白后为空。
   - 含换行符，包括 `\r`、`\n` 和 Unicode 行分隔符与段分隔符。
   - 含 Unicode 十进制数字（`\p{Nd}`，全角数字也算）。
   - 含标点或符号（`\p{P}`、`\p{S}`，全角标点也算）。
   - 含汉字、假名或谚文时，非空白字符超过 12 个；不含这些文字时，按空白切分超过 6 个词。

   `reason` 写出合法写法和例子（`"Token renewal API"`），或建议省略 `title`、改用 slug。省略 `title` 时 runner 用 spec 文件名，文件名不受这条检查约束。这些条件把 ADR 0034 决策 3、4 写成了代码。

3. **C2-2：未观察到退出时的告警，空闲超时时的实测余量。** `executeCodex` 已经采集了 `processStopped`，再加上子进程 `pid`，都记进运行状态。`processStopped === false` 时，`next_action` 开头加一句：`Exit of Codex CLI process (pid <pid>) was not observed; confirm and stop any surviving process before resuming or dispatching another writer. ` `error_class` 为 `idle_timeout` 且 `max_idle_ms` 不为 `null` 时，`reason` 附上实测的 `max_idle_ms`。回执的键不变，`receipt_version` 也不变。

4. **C2-3：批次的运行标记交接没有空档。** 非隔离契约启动 runner 之前，调度器不再删除自己的标记。它给子进程设环境变量 `FABLE_BATCH_PID=<调度器 pid>`，并停止刷新这份标记。runner 认领标记时，如果遇到新鲜标记，而标记的 `runner` 是 `"batch"`、`pid` 等于 `FABLE_BATCH_PID`，就原地覆写接管。runner 在规格校验失败（`spec_invalid`）时不接管，由调度器结束契约时删除标记。runner 退出后不会再有标记出现。隔离契约的处理不变。效果是：批次运行期间，每份排队中或运行中的契约始终有新鲜标记，回执门不再在交接空档里误拦。

5. **C2-4：`PreToolUse` 钩子拦截包在 runner 外面的轮询循环。** 这一条推翻 ADR 0043「未采纳」第 2 条。
   - 那条否决的理由是误拦风险：本仓库的维护命令里有 `grep … run-codex.mjs | while read` 这类写法，而收益只是一段散文。现在两点都变了。
     - 误拦风险：检测改为对命令分词后判断，只看命令词，不看原始文本。只有某个命令词真的以 `node` 调用 `run-codex.mjs` 或 `run-batch.mjs`，同一条命令里又有 `sleep`、`while`、`until` 或 `pgrep` 作为命令词时，才会拒绝。检索管道、`git commit -m "…"` 的引号文本、`echo` 的参数都不会命中。
     - 收益：E1 实证（`.scratch/audit/261205-review-6-x-postures/rule-frequency.md`）显示，散文存在时这条规则仍有 11 个会话、20 次违规。
   - `hooks.json` 为 `Bash` 新增一个独立的 `PreToolUse` 条目，原有 `Agent|SendMessage` 条目不变。这样 `Bash` 的快速放行路径不会绕过路由门。
   - 壳层入口只用 POSIX `case` 匹配负载：负载里没有 `run-codex.mjs` 和 `run-batch.mjs` 时，直接输出 `{}`，不启动 Python。命中时交给 `route-gate.py` 判断。
   - 拒绝信息给出两种标准写法：前台直接运行 runner，或者把 runner 本身作为 `run_in_background: true` 的后台调用。

6. **C2-5：`SubagentStart` 钩子为角色池子代理注入执行侧前言。**
   - 探针（2026-12-06，Claude Code 2.1.337，`--plugin-dir` 加载的一次性插件）通过。证据：
     - 钩子收到的 `agent_type` 是带命名空间的名字。
     - `hookSpecificOutput.additionalContext` 进入子代理的请求，前台派发和后台派发都是如此。
     - 父会话不收到这段上下文。
   - 新增 `plugin/hooks/subagent-start.py`，在 `hooks.json` 注册：
     - `fable-advisor:worker-*` 注入 `lane-preamble.md` 全文。
     - `fable-advisor:explorer-*` 与 `fable-advisor:advisor-*` 注入 `lane-preamble-report.md` 全文。
     - 其他子代理输出 `{}`。负载里没有 `fable-advisor:` 时，壳层入口直接输出 `{}`，不启动 Python。
   - 主代理派发时不再写「先读前言」的第二行，子代理也不再为读前言多花一次 `Read`。判断卡、`lanes-claude-code.md` 和 6 个 `explorer-*`、`worker-*` 文件里的前言寻路说明随之删除。其他宿主仍按 `lanes-other-hosts.md` 在派发提示词里指向前言的绝对路径。
   - 第十一节的兜底方案（路由门检查提示词里有没有前言文件名）随探针通过而不采用。

7. **批次调度器拆为按需文件。** `runners.md`「The batch scheduler」一节移到 `plugin/skills/orchestration/batch-scheduler.md`，只在单批次有两份以上运行器契约时读取。`runners.md` 和 `SKILL.md` 只留一行指针，写明触发事件和文件名。拆分时删去两类文字：已由 `run-batch.mjs` 报错接管的校验细则，以及与 `SKILL.md` 重复的共享工作目录和宽检查归因段落。C2-3 消除的标记空档说明也一并删去。

8. **硬上限先定，再裁剪。** 这一条取代 ADR 0043 决策 10 的定法（定稿实测值加约 3%）。`tests/test_context_budget.py` 在裁剪之前就写入以下上限：

   | 文件 | 上限（字符） |
   |---|---:|
   | `SKILL.md` | 26,000 |
   | `runners.md` | 15,000 |
   | `batch-scheduler.md` | 5,200 |
   | `lanes-claude-code.md` | 4,000 |
   | `routing-profile.md` | 5,200 |

   - 文件不存在时，测试报 FAIL，不抛异常。
   - 判断卡的 3,000 字符上限仍在 `tests/test_session_start.py`。
   - 10 个 `plugin/agents/*.md` 合计目标为 16,200 字符，在任务件里实测记录，不进测试。
   - 完工后不按实测值反推放宽上限。如果守住某个上限就必须删掉一条独立的判断规则，就属于放宽验收标准：先过决策类型门，再请椰椰决定。

9. **分工按 ADR 0040。**
   - C2-1 至 C2-5 的代码和测试交 `codex` 车道 `worker`，在独立工作树里完成。
   - 英文运行时 md 的裁剪和拆分由主代理亲写。
   - `docs/zh/` 孪生与 `README.md` 的一对一同步经同模派发交给 `worker`。

## 未采纳

- **用 `matcher` 正则过滤 `SubagentStart`**：探针只验证了精确名匹配。改用壳层 `case` 加 Python 里按 `agent_type` 判断，行为不依赖宿主的匹配语义。
- **在回执里新增 `pid` 或 `process_stopped` 键**：现有读者只读已有的键，`next_action` 的告警句已经能让主代理采取行动。

## 已知缺口

- **没有 Python 时，`SubagentStart` 钩子放行，子代理拿不到执行侧前言。** 这与现有的降级状态一致：`SessionStart` 不注入判断卡，路由门和回执门也放行。`lanes-claude-code.md` 让主代理按「上下文里没有判断卡」认出这种状态，并在派发提示第二行写前言的绝对路径。
- **钩子读不到前言文件时，子代理拿不到前言，主代理也看不出来。** `subagent-start.py` 遇到 `OSError` 或 `ValueError` 时输出 `{}` 并放行。这时判断卡照常注入，上一条的回退条件不成立。这种情况只在插件安装文件缺失或不可读时出现。工单 12 的散文复核第二轮提出这一条，椰椰 2026-12-06 决定记为已知缺口，散文不再改。
- **C2-4 只看同一条 `Bash` 命令的分词结果。** 以下情况都查不到：把 runner 和轮询写进脚本文件再执行、`eval`、here-document 正文里的命令。
- **C2-1 是近似规则。** 词数按空白切分，没有空格的非中日韩文字会算成一个词。

## 决策门核对

本 ADR 推翻 ADR 0043 的一条否决（C2-4），并新增钩子（C2-5）。这两项属于决策类型门。2026-12-06 在本会话里用顾问工具审过一次，结论如下：

- C2-4 可以推翻，条件有三个：`Bash` 用独立条目，不能绕过路由门；测试要跑 `hooks.json` 里的真实命令串；按分词判断，排除引号文本。
- C2-5 先做探针，再写定。没有 Python 时的缺口要写明。
- 硬上限守不住时，按放宽验收标准处理。

以上结论已并入本 ADR。椰椰在 `review.md` 第十一节确认了范围。

## 2026-12-19 追记：标题检查改为合并和截断

[ADR 0048](./0048-gate-scope-and-non-git-runners.md) 决策 11 修订决策 2，随 7.3.0 发布：运行器不再因 `title` 判 `spec_invalid`。换行连同两侧空白合并成一个空格；超过 80 个字符（按码点）时取前 79 个字符加「…」；空白时改用 slug；做了其中一种处理时，标准错误输出写一行说明。数字、标点、符号和长度都不再检查。

## 2026-12-21 追记：轮询检查与批次调度器删除

[ADR 0050](./0050-shrink-function-surface-reminders-not-refusals.md) 随 7.4.0 发布：
- 决策 5 撤回：运行器命令的 Bash 轮询检查删除，插件的钩子不拒绝任何工具调用（ADR 0050 决策 1）。
- 决策 4、7 失效：`run-batch.mjs` 与 `batch-scheduler.md` 删除（ADR 0050 决策 10）；决策 8 上限表里 `batch-scheduler.md` 的条目随之删除。
