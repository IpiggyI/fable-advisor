# 规格：放宽 worker、默认评审、把插件说明减到最少

Status: resolved

日期：2026-12-26。作者：主代理（`claude-opus-5-6`）。只讨论定案，插件文件还没有改动。开工由椰椰另开的会话负责；开工、提交和发布都要椰椰当次授权。

依据：

- 椰椰 2026-12-26 的原话：

> 从第一性原理看，我搞这套插件的出发点就两个： 1. 我希望主会话能“保持整洁”不要被一些“琐事”分心，比如大段的日志、编辑时读取的代码等等，所以我搞了各类委派逻辑 2. 成果要有一定的“质量”，所以我在执行前添加了让其他模型参与规划，执行完让其他模型参与评审的逻辑

> worker就是负责干活的意思，并不一定只能写代码吧？

> 之前试了几次都瘦不下来，以第一性原理想想真的要这么多字吗？

> 其实explorer是一种特殊的worker，限制了它只读

> 可以按表删，不过本会话不急着改，先讨论好来，可以拉gemini进来

> 保留前先看下它和内置的Explore的区别，如果区别不大那就直接用内置的，只在需要时让worker代替下就行

- Gemini 的独立方案和第二轮讨论：回执 `2bdeb619`、`e6d964a8`（本机保留，未入库，30 天后由钩子清理）。
- 上次的文字自检：[261221 自检报告](../../audit/261221-check-text-bloat-since-7-0-0/report.md)。

## 问题

数据取自 2026-12-22 至 12-26 的 31 个有效会话（插件 7.4.1）。

1. **主会话不干净。** 平均收到 75.5 万字符工具输出，平均压缩 2.06 次。移出主会话的工具输出约占 19%（不含评审）。
2. **`worker` 被写成只交差异的角色。** 代理描述、`SKILL.md` 的角色表、契约和执行侧前言都这样写，所以主代理想不到让它排查、跑数据或反复构建。
3. **评审不是默认动作。** 判断卡写的是“椰椰要求，或检查排除不了具体的高代价错误时”才加评审。11 个改代码的会话里 8 个有其他厂商评审，其中 6 个来自椰椰的要求、项目记忆或交接，主代理自己安排的是 2 个。
4. **派一次活要读太多说明。** 派过车道的会话各读 3 万至 6.5 万字符的插件文档，多数只为一次评审。`SKILL.md` 的描述要求几乎每次派发前都加载它。
5. **判断行没有改变行为。** 59 行里 50 行是 `self`；4 个改了代码的会话没有写。判断行提醒只监听编辑工具，而模型多用 `Bash` 写文件，本周提醒 0 次。

## 已定的决定

椰椰已经选定：

1. `worker` 是干活的角色，不限于写代码。排查、生成并对比数据、反复构建测试都可以派给它。
2. 产品行为有改动时，自测之后、汇报之前，默认由另一家模型整批评审一次。椰椰可以免审。宿主的 `advisor` 工具不能代替。
3. 架构、数据迁移、公共接口的选型，以及推翻既定方案，默认先跑 `--scene plan`。椰椰可以跳过。
4. 可以删除规则本身，推翻 ADR 0053 决策 1 的“规则本身不删”。
5. 删除每个单元的判断行，只在需要批准的方案里列分工表。
6. 删除“派 GPT 车道一律先批准”。新功能和跨模块改动仍要批准。
7. 增加输出量提醒，替换判断行提醒，并定退出条件。
8. 插件的 `explorer` 与内置 `Explore` 区别不大时用内置的。比较结果见下一节，结论是用内置的。

主代理与 Gemini 一致，椰椰已看过、没有提出异议：

9. 两档代理文件合并，只留 `worker.md` 和 `advisor.md`，难活在派发时传入型号和强度。
10. 普通派发除判断卡外不读任何插件文档，命令写进判断卡。
11. 不增加 `--scene ask`。
12. 只适用于本仓库的规则（没有落盘依据的文字、同模型派发、多来源长文上 `crux`）移到 `AGENTS.md`，不随插件发布。

椰椰在开工之后改定（2026-12-26，经另一个会话转达）：

13. 评审默认由 GPT 做，固定为 `gpt-6.3-astra[high]`，不按风险分两档，GPT `worker` 写过任何一部分的改动由 Gemini 评审；Gemini 一律用 `gemini-4-neon[xhigh]`。混合批次的归属已由椰椰确认。取值和替补方向见 ADR 0054 决策 11。本文件里与此不符的 Gemini 评审写法以这一条为准。

## `explorer` 与内置 `Explore` 的比较

核对日期 2026-12-26，Claude Code 2.1.358，来源是[官方文档](https://code.claude.com/docs/en/sub-agents)、本机安装包里的提示词和历史会话记录。

| 项目 | 插件 `explorer-mainstay` | 内置 `Explore` | 影响 |
|---|---|---|---|
| 型号 | 固定 `haiku[high]` | 默认跟随主会话 | 派发时要写 `model: haiku`，漏写会按主会话的型号计费 |
| 命令 | 没有 `Bash` | 有 `Bash` | 内置的能查 Git 历史。插件的在最近 12 次运行里有 4 次试过 `Bash` 而用不了 |
| 改文件 | 工具上做不到 | 没有编辑工具，提示词禁止用命令写文件 | 差别很小 |
| 项目说明 | 会加载 `CLAUDE.md` | 不加载 | 更省；需要项目规则时写进提示词 |
| 交回内容 | 要求逐字引用和 `file:line` | 交路径和关键片段 | 在提示词里要求即可 |
| 续用 | 可以 | 不保证 | 宽读很少需要续用 |

结论：区别不大，用内置的。宽读派 `Explore` 并传 `model: haiku`、`effort: high`；需要反复跑命令或续用的，派 `worker`。按次传 `effort` 需要 Claude Code 2.1.292 以上。

本周主代理派了 9 次 `explorer-mainstay`，没有派过 `Explore`。判断卡点名了前者，所以换成点名后者。

## 判断卡草稿

2,293 字符，上限定为 2,300。

```markdown
# Delegation card

Keep this thread for requirements, decisions and acceptance. What the user says in this session, or a repo instruction file states, overrides this card.

**Hand it to a worker** when the work takes many commands or produces much output and you need only the result: finding an unknown cause, generating and comparing data, build-and-test loops, a module with a fixed interface.

- `fable-advisor:worker`: any work. Name the files it may change, or say it changes none. For hard work pass `model: opus` and `effort: medium`.
- `Explore` with `model: haiku` and `effort: high`: wide reading that changes nothing.
- `--scene work`: a GPT worker, for backend, algorithm and data modules. Pass each check with `--verification`.

Give the goal, the scope, what must not change and how to tell it is done. Ask for the conclusion with `file:line`, and for long output in a file. Send independent parts together; two writers never share files. Do small edits and page-coupled UI yourself.

**Plan first.** For a new feature or a cross-module change, show who does and who reviews each part, and get approval by multiple-choice question before editing. When it commits to an architecture, data migration or public interface, or overturns a settled plan, also run `--scene plan` with the user's words and constraints, not your draft, and compare; the user may skip it. Relaxing acceptance criteria is the user's decision.

**Review before reporting.** When product behaviour changed and your own checks pass, run `--scene review` once for the whole batch, with the check results in the objective, unless the user waives it. If a GPT worker wrote any of it, add `--model gemini-4-neon`. Copy, styling and small config need none. The host's `advisor` tool does not replace it. Confirm each finding before fixing it.

**Command**, alone in a background Bash call; follow its `[Next]` line. Repeat `--files` for each path. Add `--diff <base>` when the change is already committed.

`node "{plugin_root}/scripts/dispatch.mjs" --scene <plan|work|review> --cwd <repo> --title <title> --objective <text> --files <path>`

If a model the user named is unavailable, stop and say so. Load `fable-advisor:orchestration` only for parallel writers, rework of a worker's result, or a failed dispatch.
```

## 各文件的处理

目标字数除判断卡外都是估计。先把新上限写进 `tests/test_context_budget.py`，再裁剪。

| 文件 | 现在 | 目标 | 处理 |
|---|---:|---:|---|
| `delegation-card.md` | 2,977 | 2,300 | 换成上面的草稿 |
| `SKILL.md` | 24,993 | 8,000 | 只服务三件事：并行写入、返工、派发失败。描述同步改成这三种情况，不再要求每次派发前加载 |
| `plan-gate.md` | 4,637 | 0 | 删除。触发条件在判断卡，参数在 `--help`，独立方案的做法写进 `scenes/plan.md` |
| `runners.md` | 12,183 | 0 | 删除。等待和停止运行器的几条并入 `SKILL.md`，规格字段由脚本报错说明 |
| `agy-lane.md` | 4,165 | 0 | 删除。账号受限和未登录两类停止条件已在回执的 `next_action` 里 |
| `lanes-claude-code.md` | 2,498 | 0 | 删除。续用子代理的一句并入 `SKILL.md` |
| `routing-profile.md` | 4,396 | 1,600 | 只留声明日期、锚定型号、取值表、擅长表、评审默认与替补。去掉 `explorer` 行。声明日期随之更新 |
| `lane-preamble.md` | 1,977 | 1,500 | 加上“契约写明不改文件时，只交结论、`file:line` 和日志路径” |
| `lane-preamble-report.md` | 2,803 | 2,200 | 去掉 `explorer`，发现分级的规则不动 |
| `plugin/agents/` | 6 份 | 2 份 | 只留 `worker.md`（`sonnet[high]`，工具不限）和 `advisor.md`（`opus[high]`，只读） |

`SKILL.md` 需要保留：契约五部分的简表；两个写入者不共用文件、否则各用一个工作树；返工只收 `blocking`，两轮封顶；失败后升档或交椰椰；同一问题失败两次时请上下文干净的读者；“全程编排”和“这次你自己做”两种声明；运行器在后台运行、不轮询、不强杀。

## 脚本与钩子

1. `dispatch.mjs`：`review` 场景在 Git 工作区里收集不到差异时，明确说明没有差异，并提示加 `--diff <base>`。现在只有在 Git 之外才说明。
2. `dispatch.mjs`：agy 车道不可用时，给出替补评审者的完整命令。账号受限和未登录仍然停下交椰椰。
3. `dispatch.mjs`：续用到第 3 轮时，在 `[Next]` 行提示停下交椰椰。`scenes/review.md` 的 `after:` 不再指向 `SKILL.md`。
4. `run-codex.mjs`：`next_action` 里指向 `SKILL.md "Re-routing"` 的文字改成直接写明下一步。
5. `subagent-start.py`：按新的代理名注入前言。
6. 删除 `judgment-reminder.py`，换成输出量提醒。

**输出量提醒**

- 从椰椰上一句话算起，主会话累计收到超过 10 万字符的 `Bash`、`Read`、`Grep`、`Glob` 输出时，提醒一次把后续的活派出去；椰椰再说话后重新计。
- 不拦截操作。子代理里的工具调用不计。
- 不为计数而每次重读整份会话记录。钩子会在每次工具调用后运行，开工时先量它在 Windows 和 WSL 上的耗时。
- 取 10 万的理由：按本周记录会触发 78 次，涉及 34 个会话中的 29 个，触发之后的输出占总量 45%。单次输出超过 8 千字符的条件不可用：这种输出平均每个会话 33 次。
- 退出条件：用满 20 个会话后，提醒之后、椰椰再说话之前有派发的比例低于一成，就删除这个钩子。一成已由椰椰确认。
- 已知的反面证据：编辑关口拒绝 30 次，改派 0 次（ADR 0050）。

## 决策记录与连带文件

- 新 ADR 修订：ADR 0038 的判断行部分；ADR 0050 决策 11、15、16、17、18 和判断行提醒；ADR 0053 决策 1、2。实施者动笔前逐条核对原文。
- `AGENTS.md`：判断卡、路由档案、委派边界、同模型派发各节的文件名和角色名；接收上面第 12 条移来的规则。
- `CONTEXT.md`：角色、判断行、提醒等词条。
- `docs/agents/periodic-review.md`、`README.md`、`docs/zh/` 孪生、`plugin/hooks/hooks.json` 的描述。
- 测试：`test_context_budget.py`、`test_session_start.py`、`test_routing_defaults.py`、`test_subagent_start.py`、`test_hook_launcher.py`、`test_dispatch.py`、`test_agy_runner.py`、`test_runner_contract.py`、`test_shipped_wording.py`；`test_judgment_reminder.py` 随钩子替换。
- `test_gate_list_parity.py` 比对判断卡与 `SKILL.md` 描述里的五项决策门。新描述不再重复这份清单，这个测试随之删除或改写。

两侧其他仓库的 `AGENTS.md` 和 `CLAUDE.md` 都没有写死现在的代理名或文档名，两侧的全局 `CLAUDE.md` 也没有。检索范围是 WSL 的开发目录（6 层）和 Windows 的项目目录（5 层），日期 2026-12-26。

## 分工

- `Unit: 英文规则、新 ADR 与仓库说明 who=self basis=没有落盘依据`
- `Unit: 脚本三处提示与两个钩子 who=self basis=小改动`
- `Unit: 中文孪生 who=worker basis=同模型派发，依据是已写好的英文版 tier=mainstay dial=opus[high]`
- `Unit: 整批评审 who=advisor basis=改变随包行为 tier=mainstay dial=gemini-4-neon[high]`

英文规则先写好并保存，中文孪生再开始。脚本与钩子和规则文字互不依赖。

## 验证

1. 每处脚本和钩子改动先有一个会失败的用例，再改到通过。
2. 全部测试在整批完成后跑一次。
3. 发布前在真实任务上各试一次：一次排查派给 `worker` 并写明不改文件，前后对比 `git status --porcelain`；一次宽读派给 `Explore`；一次默认评审。三次都不应读取判断卡以外的插件文档。排查那次用同一份任务说明分别派 `sonnet[high]` 和 `opus[medium]` 各查一遍，互不知道对方的结论；比较根因对不对、`file:line` 证据能否核实、有没有漏掉或说错。只有一个样本，只看差别是否明显。
4. 发布后用满 20 个会话复盘，与“问题”一节的数字对照。任务构成会变，数字只看方向。

出现下面的现象时，把对应的规则加回来：

| 现象 | 加回什么 |
|---|---|
| 写明不改文件的 `worker` 改了文件，2 次 | 在 `worker.md` 首句加硬约束 |
| 改了产品行为、没有免审、也没有评审，2 次 | 先查判断卡是否在上下文里，再考虑收尾提醒 |
| 该跑 `--scene plan` 而没有跑，2 次 | 同上 |
| 并行写入互相覆盖，1 次 | `SKILL.md` 里共用目录的完整条件 |
| 轮询或强杀运行器，2 次 | 先改脚本提示，再补 `SKILL.md` |
| 派 `Explore` 漏写 `model: haiku`，3 次 | 恢复一个只读代理文件 |

## 椰椰 2026-12-26 确认的三项

- 版本号是 7.5.0。
- 输出量提醒的退出比例是一成。
- 混合批次只要有一部分由 GPT 写，就交 Gemini 评审。

## Batch checks

- 全部测试：2026-12-26 由主代理在整批完成后运行，结果见 Comments 第 1 条。
- 三次真实任务试跑：2026-12-26 由主代理在仓库副本的交互会话里完成，三次都通过，结果见 Comments 第 2 至 4 条。
- 评审：三次，结果见 Comments 第 5、6 条和末尾的处理清单。
- 发布后满 20 个会话的复盘：不在本工作项内，按 ADR 0054 的复盘条件和 `docs/agents/periodic-review.md` 做。

## Comments

2026-12-26 实施结果。椰椰授权后随 7.5.0 发布。

1. **测试。** 最后一次运行全部通过。`test_doc_hygiene.py` 要求链接的目标已入库，所以用临时索引登记新文件后运行；提交之前直接运行会报 `untracked target`。`test_runner_contract.py` 有一轮失败 1 条（`sleep 2` 只记到 1.4 秒），单独重跑两次都通过，同一时段测到系统时钟倒退两次，各约 0.6 秒。
2. **排查试跑（两个 `worker` 各查一遍）。** 任务是查 `tests/test_runner_lifecycle.py` 为什么要 40 秒。主代理核对后，两份根因都正确而且一致：39.3 秒是写死的等待。`sonnet[high]` 用时约 29 分钟，有一处行号小偏差，多查出时钟倒退会让 `drain` 用例误失败。`opus[medium]` 用时约 19 分钟，核对过的行号都正确，漏了这一点。没有明显的优劣差别，型号默认规则不改。两者都没有改动工作区。两者看到过对方存在的痕迹，都报告没有读取对方的内容。
3. **宽读试跑。** 任务是找出 `docs/adr/` 里状态行漏注的修订。主代理自己派了 4 个 `Explore`，都是 `haiku[high]`；输出量提醒触发 1 次；工作区没有改动。抽查的引用与原文一致。答复开头的计数写错，末尾自己更正为 36 份。
4. **默认评审试跑。** 任务是给 `run-agy.mjs` 加 `--help`。主代理自测后没有经过提醒就跑了一次 `--scene review`。当时的默认评审还是 Gemini；GPT 作默认评审由第 6 条覆盖。
5. **整批评审（Gemini，在评审默认改为 GPT 之前）。** 判词 `ACCEPT-WITH-REWORK`。1 条阻断：椰椰说话后没有产生计数输出、随后由后台通知唤醒时，计数不重置。已先加失败用例再修好。2 条建议已处理。
6. **评审方向增量的评审（`gpt-6.3-astra[high]`，用时 36 秒）。** 判词 `ACCEPT-WITH-REWORK`。1 条阻断：由 GPT 出方案而 codex 不可用时，运行器的 `next_action` 仍指向 Gemini。已先加失败用例再修好；替补现在只由 `dispatch.mjs` 给出。修复本身没有再评审。

试跑中没有会话读取判断卡以外的插件文档。三次试跑用的插件副本都早于评审默认改为 GPT。

椰椰随后要求看试跑和评审中发现的四个范围外问题，处理如下：

- `tests/test_runner_lifecycle.py` 改为 4 路进程并发，从约 40 秒降到约 10 秒；等待常量没有改。
- 运行器的时长改用单调时钟。`drain`、`timeout`、`timeout ignore` 三个用例加了走速异常的假系统时钟，旧代码下都失败，新代码下通过。
- codex 的强度改用 `--effort`，见 ADR 0054 决策 12。
- 时钟与 `--effort` 两项由 `gpt-6.3-astra[high]` 评审，判词 `ACCEPT`，没有发现。发布前没有在 Windows 侧实际运行过 `--effort`。
- 由 ADR 0054 引起的旧状态行漏注已补到 11 份。其余更早的漏注没有处理：试跑给出的清单没有逐条核对，也不影响当前规则。

2026-12-26 关闭：没有 `evidence/` 目录，没有需要清理的附件；长期规则已写入 ADR 0054、`CONTEXT.md` 和 `AGENTS.md`。
