# 0046 — 7.2.0：档位改为两档，路由档案删除价格、速度与假设声明；审查发现分三级并按真实频率定级；工作树按需建立、槽位复用，单独执行者不再要求干净工作区

- **Status**: accepted（2026-12-12 椰椰在 Gemini 会话中定下两档、删除 R3、三级优先级与 7.2.0；同日在 Claude 会话中确认窄红线（决策 7）、删除「Declared assumptions」（决策 5）、基线差分进本批（决策 14，后经复核撤回）；同日椰椰与 Gemini 复核本文初稿（`.scratch/refactor/261212-simplify-for-7-2-0/gemini-review-adr-0046.md`），按「7.2.0 只做减法，不为个别边界新增设定」精简决策 3、4、8、14，拉直决策 7、9、10；Claude 落实复核时的两项取舍（决策 2 中 worker `mainstay` 改为 `sonnet-5-5[high]`，决策 7 中结构与质量意见留在 `suggestion`）同日经椰椰确认；2026-12-12 随 7.2.0 发布；实施工单见 [`.scratch/refactor/261212-simplify-for-7-2-0/spec.md`](../../.scratch/refactor/261212-simplify-for-7-2-0/spec.md)；决策 6 已被 [ADR 0050](./0050-shrink-function-surface-reminders-not-refusals.md) 决策 9 撤回，决策 7 中「契约明文点名的场景按常见处理」已被 ADR 0050 决策 22 修订，决策 15 随批次调度器删除而失效，见「2026-12-21 追记」；决策 2 的填充表已由 [ADR 0052](./0052-gemini-first-reviewer.md) 决策 1 修订，型号写法已由 [ADR 0051](./0051-claude-models-by-alias.md) 改为别名；决策 2 的 explorer 行已被 [ADR 0054](./0054-widen-worker-default-review-slim-docs.md) 决策 4 删除）
- **Date**: 2026-12-12
- **影响范围**:
  - 路由代码：`plugin/hooks/route-gate.py`、`plugin/scripts/routing-profile.mjs`、`plugin/scripts/run-codex.mjs`（`tier` 白名单）；`plugin/scripts/dispatch.mjs` 与 `plugin/scripts/run-agy.mjs` 经 `routing-profile.mjs` 随之收敛。
  - 路由档案：`plugin/skills/orchestration/routing-profile.md`。
  - 运行时文档：`plugin/skills/orchestration/SKILL.md`、`delegation-card.md`、`lanes-other-hosts.md`、`lanes-claude-code.md`、`runners.md`、`plan-gate.md`、`lane-preamble-report.md`、`scenes/review.md`；`plugin/agents/advisor-{l,md,h,xh}.md`。
  - 以上 Markdown 的 `docs/zh/**` 孪生、`README.md`、`docs/manuals/7.2.0.html`（新建）、两个清单文件的版本字段与描述（`.claude-plugin/marketplace.json` 的描述还写着 runner 默认 `gpt-6.2-astra`，随本批改正）。
  - 测试：`tests/test_route_gate.py`、`tests/test_routing_profile_parity.py`、`tests/test_runner_contract.py`、`tests/test_runner_lifecycle_windows.cjs`、`tests/test_shipped_wording.py`；读取路由表的 `tests/test_dispatch.py` 与 `tests/test_agy_runner.py` 作回归。
  - 协调件：`CONTEXT.md`（档位、升级梯、定位、填充表、阻断项、建议项，新增罕见项与工作树槽位）、`AGENTS.md`（开头一段的档位名、「User routing profile」一节说档案有三列）。
- **关联**: 修订 [ADR 0021](./0021-tiers-mainstay-crux-rescue.md) 决策 1、2、3、5、7；修订 [ADR 0026](./0026-sol-6-1-advisor-row-and-segments.md) 决策 4、7；修订 [ADR 0030](./0030-global-plan-route-gate-reuse-window.md) 决策 4 中的 `rescue` 准入句；修订 [ADR 0039](./0039-review-severity-and-mechanical-checks.md) 决策 1、3；修订 [ADR 0018](./0018-post-5-1-tuning.md) 决策 1（删去实现模式「先干净再派」的前提）；修订 [ADR 0033](./0033-host-classes-and-runners-split.md) 决策 5 的其他宿主分档；修订 [ADR 0045](./0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 12 中 `review.md` 的两级划分和 Round 2 条款；补充 [ADR 0038](./0038-per-unit-delegation-judgment.md) 决策 13 的共享工作目录规则；版本规则沿用 ADR 0030 决策 10。任务件：[`.scratch/refactor/261212-simplify-for-7-2-0/`](../../.scratch/refactor/261212-simplify-for-7-2-0/)（`claude-draft.md`、`gemini-plan.md`、`merged.md`、`gemini-review-adr-0046.md`）；工作树调查：[`.scratch/fix/261212-limit-worktree-creation/problem-report.md`](../../.scratch/fix/261212-limit-worktree-creation/problem-report.md)；审查纪律来源：椰椰对 `phuryn/product-engineering` 仓库 code-review、release-gate、static-audit、delegation 的概括（Claude 侧未打开该仓库）。

## 背景

7.1.0 发布前，椰椰提出五件事。

1. GPT 车道全部改用 `gpt-6.3-astra`，理由是它的订阅额度提升为上一代的 3 倍。7.1.0 的路由档案已经改完。
2. 三档之间差别不大。涉及的型号少，层级清楚，强度基本在 `medium`、`high`、`xhigh` 之间。
3. 价格与速度声明没有起到参考作用。
4. GPT 审查偏保守，常因极端边界情况挡住验收。椰椰给出四条审查纪律。
5. 其他仓库的开发任务里频繁新建工作树。

本决定经一次盲双轨形成：Claude 先写独立草稿，再读 Gemini 方案，按四栏合并（`merged.md`）。Gemini 方案由椰椰在自己的 Gemini 会话中取得，不经 `agy` 车道。初稿写成后，椰椰与 Gemini 复核了一轮，并补充一条原则：7.2.0 定位为做减法与收敛；能由现有流程兜底、或历史上几乎没触发过的边界，优先删减或延后，不提前造新机制。决策 3、4、8、14 据此精简，决策 7、9、10 据此拉直。

证据（数据窗口与口径写在每条后面）：

- **`rescue` 与升级梯。** WSL 全部会话记录里，工具调用中的路由行出现 `tier=rescue` 2 次，两次的依据都是 `user-declaration`；`basis=failure` 出现 0 次。两侧遥测（2026-12-07 至 12-12）中 `rescue` 0 次。升级梯的自动升档在可见历史里从未触发。
- **只差强度的档位。** GPT 只剩 `gpt-6.3-astra`，三档成了同一型号的三个强度。R3 规定同一型号只提升一次，所以后端路径 `gpt-6.3-astra[medium]` → `gpt-6.3-astra[high]` 之后，`rescue` 的 `gpt-6.3-astra[xhigh]` 按规则不可达。
- **价格与速度。** 两侧共 2,505 个会话记录，查 2026-09-27 以后的助手正文与思考：同一行同时出现价格或速度词与路由词的有 8 行，没有一行是按价格或速度选型。命中内容是换代时更新价格行，和一条「grok 最便宜仍可能被选中」的风险说明（grok 已由 ADR 0042 删除）。查询条件较窄，跨行推理会漏掉。代码不解析价格行与速度行。
- **GPT 审查标签。** 两侧遥测的报告模式回执里，能识别等级的发现共 41 条，39 条标为 `blocking`，2 条标为 `suggestion`。`tests/test_telemetry.py` 保存的 GPT 审查原文里，UNC 混合斜杠路径、非 UTF-8 差异、两个进程同时恢复旧锁这类需要罕见条件的发现都标为 `blocking`。
- **工作树。** 调查报告核实：`codey` 与 `cc-usage` 的工作树并发峰值都是 3，约八成活跃时间只有一个工作树；「40+」是 `cc-usage` 列表只增不减的累计数。样本会话 9 个工作树中 7 个合理。单跑合同另建工作树的直接原因是 `runners.md` 要求单独执行者从干净工作区开始；这条要求来自 ADR 0018 决策 1，因为实现模式的 `no_diff` 按整个工作区的 `git status` 判定。

## 决策

### 档位与路由档案

1. **档位改为两档：`mainstay` 与 `crux`，删除 `rescue`。** 理由：路由门、runner 的 spec 校验与遥测用档位区分的是一个二分，即哪些拨盘不需要依据、哪些需要；第三档只多了一列格子、一列依据和一级升级梯，而且在用户可见历史里只被声明过两次。不取消档位，因为取消后仍要用别的名字重建这个二分，还要改路由行格式与遥测字段。`same-model` 路由不变。路由行与 spec 里的 `tier=rescue` 变为非法，拒绝信息说明改写为 `mainstay` 或 `crux`，不设别名映射。

2. **填充表。** `crux` 收进原 `rescue` 的拨盘；`xhigh` 只出现在 `crux`，作为非默认强度：

   | 角色 | `mainstay` | `crux` |
   |---|---|---|
   | explorer | `haiku-5-5[medium*, high]` | `sonnet-5-5[medium*, high]` › `opus-5-5[high*, xhigh]` |
   | worker | `sonnet-5-5[high]` › `gpt-6.3-astra[medium]` | `opus-5-5[medium*, high, xhigh]` › `gpt-6.3-astra[high*, xhigh]` |
   | advisor | `gpt-6.3-astra[medium]` › `opus-5-5[medium*, high]` › `fable-5-2[low*, medium]` › `gemini-4-neon[high]` | `gpt-6.3-astra[high*, xhigh]` › `opus-5-5[xhigh]` › `fable-5-2[high*, xhigh]` › `gemini-4-neon[xhigh]` |

   explorer 的 `crux` 留 `opus-5-5` 作第二候选，椰椰点名用 opus 探查时能过路由门。worker `mainstay` 的 `sonnet-5-5` 只留 `high`：WSL 会话记录中这一格的 102 次派发都是 `high`，`xhigh` 0 次。`gpt-6.3-sol` 上线后，worker 与 advisor 的 `mainstay` GPT 候选按椰椰的声明替换，档位结构不变。档案的「Advisor mapping」与「Session reuse windows」不变，`rescue` 行删除。

3. **升级梯缩为一级，删除 R3 与排名下限。** R1 不变。R2：返工也失败且诊断归为能力，从 `mainstay` 升到 `crux`，新会话带接管契约，在 `crux` 格里按任务选候选；在 `crux` 失败，交给椰椰。原 R4 改称 R3（较大执行问题可跳过返工票，记一次能力失败）。原 R3（同一型号只提升一次）与 R2 的「不低于失败型号的排名」「同一型号必须提高强度」删除。理由：只剩一次升档，R3 没有可计数的对象；同一型号在两档的拨盘不重叠，且在 `crux` 的强度高于它在 `mainstay` 的强度，表本身就保证不降级。不重叠是椰椰改表时遵守的设计条件，不加机械测试：两档表只有 6 格，一眼可查，以 `failure` 为依据的升档在历史上 0 次。档案的示例升级路径改为 `sonnet-5-5[high]` → `gpt-6.3-astra[high]` → 椰椰。

4. **`crux` 格内的 `xhigh` 不设专门的依据限制。** `crux` 的依据种类适用于格内全部拨盘；常规选择取 `*` 默认强度，`xhigh` 是非默认的可选强度。理由：不加硬锁、也不需要依据的 worker `mainstay` 里，`sonnet-5-5[xhigh]` 在 102 次派发中一次也没被选过，没有证据表明不加硬锁主代理就会首轮直取 `xhigh`。硬锁等于换个形式恢复 `rescue`，还会牵出补丁：在 codex 与 `fable` 都不可用时，advisor 的 `low-confidence` 没有合法拨盘；`agy` 车道的 `gemini-4-neon[xhigh]` 要改依据。路由门只查依据的格式，不查真假，硬锁还可能诱导主代理凑一个牵强的 `user-declaration`。是否滥用由复盘条件 3 观测。

5. **路由档案删除价格、速度与假设声明。** 删除：Price 行；速度行；「Candidates are ordered by my preference, not by capability or price」中的 "or price"；擅长点清单中的 "a lower price"；`SKILL.md`「Stage 2」中的 "(price counts)"；「Declared assumptions」一节。「Model ranking」的段位表缩为「家族 | 擅长点」两列，`starter`、`midrange`、`premium`、`flagship` 四个定位退役；`tests/test_shipped_wording.py` 的段位表校验随之调整。理由：价格只通过「价格低也算擅长点」影响选型，这条路径从未用过，却要每次换代维护，还给偏离椰椰写定的格内顺序留了口子；速度行不改变任何选择；两档且格子不重叠后，排名和两条假设都不再驱动运行时选择，它们是设计格子的依据，记在本 ADR「设计格子的依据」。不受影响：`runners.md` 的 `service_tier` 说明（spec 参数）、`race.md` 的竞速开销、`SKILL.md` 的「Cost discipline」。

6. **其他宿主按强度分两档。** `lanes-other-hosts.md`：同一型号上，`mainstay` 用入口默认强度，`crux` 默认用高一级的强度，入口的最高强度在 `crux` 内作为非默认选择，与决策 4 一致。「R2 and R3」一段删去 R3 按拨盘计数。

### 审查发现

7. **审查发现分三级，按真实用户的遭遇与频率定级。** 椰椰的高、中、低三级对应：
   - `blocking`（阻断项，高）：后果属于 ADR 0039 决策 1 的阻断后果清单，并且在常见使用下会出现；或者越过下面的红线。默认处理，进返工票。
   - `suggestion`（建议项，中）：常见使用下会出现、但后果不在阻断后果清单里的问题，以及结构与质量意见。主代理按修复代价决定自己修，或在回复中说明；不开返工票，也不引起再审。
   - `rare`（罕见项，低）：需要罕见配置或罕见前提才能复现，后果又不越红线；列出来，不修。

   定级规则：修任何发现之前、写返工票之前，主代理先写一句话，说明真实用户会遇到什么问题、多常见。需要罕见配置、极端并发时序、中途破坏环境或不支持的平台才会触发的，定为 `rare`。例外（窄红线）：越权或认证绕过、凭据或其他用户数据泄漏、不可恢复的用户数据丢失或损坏、计费错误、未经批准的不可逆外部写入（发出的消息、写入外部系统的数据），无论触发多罕见都是 `blocking`。其余后果，包括违反契约验收标准或保留约束、契约要求的验证缺失、计算错误、崩溃、发布失败，都要过频率检验；契约明文点名的场景按常见处理，所以契约要求支持的罕见配置不会被降级。契约已列出的验证命令没有执行，是已经发生的遗漏，定为 `blocking`，不做频率检验；「测试覆盖不够」一类发现照常做频率检验。红线是阻断后果清单里免于频率检验的五项，不是第二张清单；ADR 0039 的清单没有泄漏一类，所以清单补入「凭据或其他用户数据泄漏」一项，五项红线都落在清单之内。ADR 0039 决策 1 的「具体触发路径」要求保留。

   标签理由：`low`、`medium`、`high` 与强度名相撞，`CONTEXT.md`「定位」的 `_Avoid_` 已因同一原因排除它们（ADR 0026 决策 6）；沿用 `blocking`、`suggestion` 还保住了账本字段 `blocking_count`、`suggestion_count` 与复盘统计的连续性，只新增 `rare`。中文标签为阻断、建议、罕见。

   结构与质量意见留在 `suggestion`，与 ADR 0039 相同。复核曾建议把它们归入低档、只列不修，原因是避免 GPT 连续两轮提结构意见就触发决策 10；决策 9、10 改为只看 `blocking` 后，这个原因不再成立，`rare` 这个名字也只描述触发条件罕见的问题。

   红线理由：椰椰的第 2 条原本没有例外，红线由椰椰在 2026-12-12 选定。Gemini 方案的红线把「违反验收标准」「验证缺失」「崩溃」「发布失败」也列为无条件；按 `tests/test_telemetry.py` 的 GPT 审查原文验算，约 22 条 `blocking` 中有 18 到 20 条仍会保持最高级（人工判断，不是程序统计），因为 GPT 习惯把发现挂到契约条目或测试覆盖上。窄红线只留不可逆伤害。

8. **审查者的标签不算数。** advisor 的标签与裁决是主张。主代理按决策 7 逐条重新定级，以自己的定级为准：主代理认定必须修的发现，就定为 `blocking`。advisor 的答复格式（`lane-preamble-report.md`、`scenes/review.md`、`plugin/agents/advisor-*.md` 的验收形状）每条发现写出 `file:line`、触发路径、真实用户的后果、触发前提是否常见，并标 `blocking`、`suggestion` 或 `rare`。账本字段与解析不改：`runner_receipt` 仍只记 advisor 标出的 `blocking_count` 与 `suggestion_count`，标为 `rare` 的发现不计数。理由：主代理不采信这些标签，为它们扩展解析、新增字段、改审计脚本，是为一个弱信号加一圈代码。

9. **返工、再审与停止只看 `blocking`。** 只有主代理定为 `blocking` 的发现进返工票、触发下一轮审查、计入决策 10 的「同一处连续两轮」。一轮里没有新的 `blocking`，验收通过，审查结束。这落实了椰椰的「没有新的问题高于低优先级时，就停止」：`suggestion` 由主代理自己决定修不修，不引起再审；主代理认定必须修的，已按决策 8 定为 `blocking`。前几轮已经定级或已列出的发现不算新问题；`scenes/review.md` 的 Round 2 条款（作者标为不改并给出理由的项关闭）照旧，其中「Do not report low-risk items」改为不报告新的 `rare` 项。Tier 3 对同一份契约或同一个自写单元最多两轮的上限（ADR 0039 决策 3）保留。「不算新问题」指保持此前的级别：第一轮定为 `blocking`、返工后仍未修好的发现在第二轮仍是 `blocking`，按两轮上限交给椰椰，不算验收通过；`SKILL.md` 因此写「a round with no unfixed `blocking` finding passes」（2026-12-12 工单 03 的第 3 层审查指出两句冲突，主代理按两轮上限裁定）。

10. **同一处连续两轮被标出就停止打补丁。** 同一段代码或同一个机制在连续两轮审查中都有主代理定为 `blocking` 的发现时，主代理不再打补丁，三选一：删掉或回退这处改动；以减少复杂度为前提一次性简化，不再叠加特判；询问椰椰。前两项会改变椰椰批准过的行为时，必须问椰椰。这条并入 ADR 0039 决策 3 的「两轮封顶」，不另设计数；它同样适用于 R1 返工中同一处两次验收未过。这种情形不再按决策类型门「同一问题失败两次」派插件 `advisor`（`--scene check`），因为再派一个保守的审查者可能重复同样的循环；门的这一项继续适用于实现失败，例如同一个检查修了两次仍失败。`plan-gate.md` 的「Gate items during execution」写明这条分界；判断卡与门清单不改。

11. **适用范围。** 决策 7 至 10 适用于所有审查者与主代理自己的 Tier 1 定级，不只适用于 GPT。理由：这是定级规则，与型号无关；按家族分支会多一组条件。GPT 的保守倾向是本决定的起因，不是适用条件。

### 工作树

12. **这些情形不新建工作树。** 单一写入合同（没有其他并发写入者）在现有工作目录运行，主工作区有未提交的协调文件或前序改动也一样，验收按 `SKILL.md` Tier 1 读契约 Files 的路径范围差异；前提是新契约的 Files 里没有开始前就存在的未提交改动，否则 Tier 1 的差异会混入两份改动，分不出车道的部分，这时先提交那些改动，或改用槽位；返工票不受这条限制，它续做的正是车道自己上一轮留下的改动；写入者退出后的报告模式评审在被评审的目录里运行；批检查等覆盖的契约全部验收后在主工作区跑一次，不为抢跑另建工作树（`SKILL.md`「Run each check once」已有时点规定）。返工在原工作树续做；原工作树已删除、又没有并发写入者时，短小修补在主工作区做。`SKILL.md` 隔离项的四个共享条件不变：报告模式运行期间同一目录里不能有其他写入者。

13. **需要隔离时用固定槽位名，任务内复位复用。** 四个共享条件不满足、确需并发隔离时，工作树目录从固定槽位名取（如 `wt-1`、`wt-2`、`wt-3`），槽位数等于同时运行的写入者数，不按工单号或日期起一次性名字。同一任务内，槽位上一轮的改动已合入、没有未合入文件后，复位到新基线再用，不删除重建。复位用 `git reset --hard <基线>` 与 `git clean -fd`（不带 `-x`），被忽略的构建缓存因此保留；复位前保存回执与日志，并删除槽位里遗留的待处理规格。理由：重建会丢掉构建缓存，`Rust` 等项目每次冷编译。任务结束时删除槽位，删除前保存回执与日志（`runners.md` 已有）。槽位名用于任务里为隔离而建的每个工作树，包括主代理自己的试合并，与复盘条件 4 的统计口径一致（2026-12-12 椰椰确认）；批次调度器自建的工作树除外（决策 15）。

14. **删除「单独执行者必须从干净工作区开始」，runner 的变更检测本版不改。** `runners.md` 第 1 节的干净工作区前提删除。工作区不干净时，实现模式的 `no_diff` 不会触发，`changed_files` 会混入开始前已有的改动；验收照 `SKILL.md` Tier 1 读契约 Files 的路径范围 `git diff` 与 `git status --porcelain -- <Files>`，空跑在这一步暴露。报告模式照旧：开始时工作区已脏就不判 `unexpected_diff`，只读沙箱是防线。这修订 ADR 0018 决策 1 中「先干净再派」对实现模式成立的那一句；跳过逻辑与它的复盘条件保留。

    基线差分（开始时记录未提交文件的状态与内容哈希，结束时取差集）延后。理由：它要处理一串跨平台边界，包括从基线消失的文件、runner 自己写入 `.fable-advisor/` 的标记与日志、非英文文件名的转义（需 `-z --untracked-files=all`）、符号链接与子模块、ADR 0019 的非 Git 目录；而它要防的空跑，在 Tier 1 的路径范围核对里已经会暴露。放宽前提以后，主代理会在脏工作区派实现模式 runner，ADR 0018 的复盘条件与 `run-codex.mjs` shortcut 标记的替换条件从此能被观测到；触发后再立项，实现规格须覆盖上面这串边界。

15. **`run-batch.mjs` 本版不改。** 它仍按 `.fable-advisor/worktrees/<契约编号>` 建工作树，与决策 13 的槽位命名不一致，记为已知缺口。理由：工作树调查报告记录 7.0.0 实测期间它的调用次数为 0（Claude 未复核），多余的工作树来自主代理手动执行 `git worktree add`。

### 实施与发布

16. **先删后加。** `SKILL.md` 现为 25,997 / 26,000 字符，`delegation-card.md` 为 2,989 / 3,000（2026-12-12 在 `dccd4c6` 实测）。先落决策 1 至 6 的删减，再用腾出的余量写决策 7 至 14 的新增文字。按 ADR 0044 决策 8 不上调任何上限。动工前重测一次字符数与行号。

17. **版本 7.2.0。** 依据 `docs/agents/plugin-release.md` 的版本规则（ADR 0030 决策 10）：不兼容的 runner 字段与规则改动用次版本，主版本只用于破坏性改动且须椰椰确认。`tier=rescue` 失效属于前一类。

## 设计格子的依据

以下两条原写在路由档案的「Declared assumptions」，按决策 5 移到这里。它们是椰椰设计填充表时的判断，不是运行时规则。下一次模型换代时重新评估。

- 换模型的提升大于提高强度。
- `xhigh` 是一次明显的跃升。

## 未采纳

- **完全取消档位，只留排名与强度。** 路由门仍需要「默认拨盘不要依据、其余要依据」的二分，取消等于换名重建，还要改路由行格式、遥测字段与审计脚本。
- **保留三档。** `rescue` 在用户可见历史里只被声明过两次，自动升档从未发生；GPT 只剩一个型号后，三档只差强度，与「换模型的提升大于提高强度」相冲突。
- **8.0.0。** Claude 草稿按 ADR 0021 决策 12 的先例提出过；该先例已被 ADR 0030 决策 10 的版本规则取代。
- **优先级只分两级。** 两级表达不了「列出来，不要修」：罕见问题标为 `suggestion` 后仍可能被当作新单元修掉。
- **优先级标签用 `high`、`medium`、`low`，或新增 `high_count`、`medium_count`、`low_count` 并让审计脚本兼容新旧两套字段。** 与强度名相撞，且新旧字段并存会让复盘统计断层。
- **Gemini 方案的宽红线。** 见决策 7 的红线理由。
- **只对 GPT 施加审查纪律。** 见决策 11。
- **为「同一处两轮」另设第二个上限。** 并入现有两轮封顶。
- **本版实现基线差分。** Claude 草稿与本文初稿的方案，按复核原则延后，见决策 14。
- **`crux` 内 `xhigh` 的路由门硬校验。** 本文初稿的方案，见决策 4。
- **账本新增 `rare_count` 并扩展标签解析。** 本文初稿的方案，见决策 8。
- **两档拨盘不重叠的机械测试。** 本文初稿的方案，见决策 3。
- **结构与质量意见归入低档、只列不修。** 复核的建议，见决策 7。
- **`run-batch.mjs` 按并发槽位分配，并把 `mode: "report"` 且 `isolate: true` 的契约判为 `batch_invalid`。** 调查报告的选项 B；本版不改，见决策 15。
- **在 `cc-usage` 里清理已删除工作树的列表项。** 属于 `cc-usage` 仓库，不在本仓范围。

## 已知缺口

- `run-batch.mjs` 的工作树命名与决策 13 不一致（决策 15）。
- 账本解析有未查明的问题：两侧遥测中有 5 次裁决为 `ACCEPT-WITH-REWORK`，阻断数与建议数却都是 0，另有多次裁决词解析为 `None`。作为独立缺陷另行修，不随本批。
- 工作区不干净时，实现模式回执的 `no_diff` 不触发，`changed_files` 混入既有改动（决策 14）；验收依靠 Tier 1 的路径范围核对。
- `dispatch.mjs --scene review` 的自动差异（`runner-common.mjs` 的 `collectReviewDiff`）收集整个工作区相对基线的差异与全部未跟踪文件。决策 12 让单一写入者在不干净的主工作区运行后，这样派出的评审会收到无关改动。2026-12-12 实施工单 01 时发现；本批的第 3 层改为自写报告模式 spec，只附契约 Files 的路径范围差异。
- 遥测窗口只有 7.0.0 发布后的 5 天；`rescue` 与升级梯的结论另有全部会话记录支撑，审查标签的结论只来自这 5 天。

## 复盘条件

发布后两周内：

1. `crux` 失败交给椰椰后，椰椰随即声明用 `xhigh` 重试，≥2 次 → 考虑恢复一步自动的同型号 `xhigh` 升级。
2. 被定为 `rare` 的问题之后造成缺陷，≥1 次 → 重议频率检验与红线。
3. 首轮依据既非 `failure` 也非 `user-declaration` 的 `crux` 派发，跳过 `*` 默认直接选 `xhigh`，≥3 次 → 排查指引，或评估加硬校验（决策 4）。数据来源：遥测 `route_gate` 与 `runner_receipt` 事件的拨盘与依据。
4. 一个任务里新建的工作树多于同时运行的写入者，或出现非槽位名，≥2 次 → 把规则写进代码（`run-batch.mjs` 槽位分配，或 `git worktree add` 的钩子检查）。
5. 实现模式在脏工作区因既有改动误判（空跑的回执为 `complete`、到 Tier 1 才发现，或 `changed_files` 混入既有改动造成误判），≥2 次 → 按 ADR 0018 的复盘条件立项基线差分（决策 14）。
6. ADR 0039 的复盘条件 1 至 4 继续有效。

## 决策门核对

按 7.1.0 的门规则（`plan-gate.md`、[ADR 0045](./0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 13）核对。

- 决策 1 至 3 改变路由行与 spec 的 `tier` 取值，属于「修改公开接口」；决策 3 改写升级策略。这一类走盲双轨加椰椰拍板。盲双轨：Claude 草稿 `.scratch/refactor/261212-simplify-for-7-2-0/claude-draft.md` 写成后才读 Gemini 方案；合并稿 `.scratch/refactor/261212-simplify-for-7-2-0/merged.md` 列出一致、采纳、排除、分歧四栏与分派表。Gemini 一侧来自椰椰自己的 Gemini 会话，不经 `agy` 车道，所以没有 `Gemini: <spec_hash>` 回执。拍板：方向由椰椰在 Gemini 会话中定，分歧由椰椰在 2026-12-12 本会话中定；状态行列出的两项 Claude 取舍同日经椰椰确认。
- 复核：椰椰与 Gemini 在 Gemini 会话中复核本文初稿，提出四个精简开关（`.scratch/refactor/261212-simplify-for-7-2-0/gemini-review-adr-0046.md`）；椰椰带回本会话后，Claude 核对其中的派发数据（worker `mainstay` 的 `sonnet-5-5` 102 次 `high`、0 次 `xhigh`），按复核结论修订本文。
- 决策 7 至 10 让罕见问题不再返工，属于「放宽验收标准」，由椰椰决定：三级优先级在 Gemini 会话中定，窄红线在 2026-12-12 本会话选定。
- 本会话运行的插件版本较旧，判断卡仍要求用宿主自带的 `advisor` 咨询。会话中三次调用了它（分析、合并、本文初稿），意见已并入：R3 使 `rescue` 的 GPT 候选不可达这一论据、`runners.md` 第 1 节的前提依赖、红线验算、决策 7 与决策 9 的定义冲突、Files 前提。按 ADR 0045 决策 13，这些调用只作参考，不算满足任何一道门。

## 2026-12-21 追记：其他宿主删除，定级规则修订

[ADR 0050](./0050-shrink-function-surface-reminders-not-refusals.md) 随 7.4.0 发布：
- 决策 6 撤回：`lanes-other-hosts.md` 删除（ADR 0050 决策 9）。
- 决策 7：「契约明文点名的场景按常见处理」改为两句：契约明确点名的具体用例算常见用法；从宽泛承诺推演出来的特殊写法，按真实用户够不够得着来定级（ADR 0050 决策 22）。
- 决策 15 失效：`run-batch.mjs` 删除（ADR 0050 决策 10）。
