# fable-advisor 档位重构与过程咨询：讨论交接（2026-09）

## 元信息

- 日期：2026-09-26。
- 来源：codex-advisor 仓库本轮讨论和由此产出的规格（见第七节）。本文件从中提取已定内容，交给 fable-advisor 仓库新开讨论使用。
- 定位：本文件是讨论输入，不是对 fable-advisor 的决定。新讨论关闭后，以新的 `final.md` 为准。
- 授权范围：本文件不授权修改插件、提交、推送、发布或改动用户目录。
- 写法：第一节是用户原话，逐字保留。第二至六节是起草方整理的事实和待定问题，不包含推荐方案。

### 版本识别

| 对象 | 位置 | 版本 |
|---|---|---|
| fable-advisor 源仓库 | `~/develop/personal/GitHub/fable-advisor` | `HEAD` `e5d65a4d8843ef28fd528dbc2d1f89da3af979e8`；插件 `5.2.0` |
| fable-advisor 编排技能 | `plugin/skills/orchestration/SKILL.md` | SHA-256 `1ffe75247cc4beb603e1cc3fd3af2356d819eb3acaf7ba43ac91ec77164d34a8` |
| 用户路由档案（编辑源） | `docs/agents/fable-advisor-routing.md` | SHA-256 `8b5ca0448c4f1c2576d1ed791e43f43ad5fe5ddd6aa55ecd846e5ec6da70f07f`；档案内声明日期 2026-09-16 |
| codex-advisor 规格 | `~/develop/personal/GitHub/codex-advisor/.scratch/tiers-and-advisor-consult/spec.md` | SHA-256 `35bad6333d963baffef313f5f7509cd974079bb2010091246c0386212cba5939`（未提交） |
| codex-advisor 原文与决定台账 | 同目录 `sources.md` | SHA-256 `51466c306f7666e973f14e4734ca97f0cdf130591fd069c0253f8e97f0802226`（未提交） |
| codex-advisor 讨论结论 | `~/develop/personal/GitHub/codex-advisor/.agent-discuss/tiers-and-advisor-next-iteration/final.md` | SHA-256 `67eb045f8d130cc6a0b9b1c4fc76ea6c4d08bc799d750dd3779d679a45fc293a`（已关闭，未跟踪） |

codex-advisor 的规格和台账在 `final.md` 之后还吸收了用户的补充决定。两者不一致时，以规格为准。

## 一、用户原话（逐字）

> 还有就是fable-advisor插件也需要进行类似的迭代，本轮讨论已经确定的内容可以提取出来交接过去，请出一份新的讨论文档。下面是一些不一样的地方：
> explorer优先使用同厂商的模型
> 路由表：
> explorer：
> - mainstay：haiku-4.5 / luna[high*, xhigh] / grok-4.7[medium*, high]
> - crux档：sonnet-5[high] / luna[max] / grok-4.7[xhigh]
> - rescue：opus-5-5[high*, xhigh] / 6-sol[high*, xhigh]
> worker：
> - mainstay：grok-4.7[high*, xhigh] / luna[xhigh*, max] / sol[high]
> - crux档：sol[xhigh*, max] / opus-5-5[medium*, high] / astra[low, medium]
> - rescue：opus5-5[xhigh] / astra[high*, xhigh]
> advisor：
> - mainstay：astra[low*, medium] / opus-5-5[medium] / fable-5-1[medium]
> - crux档：opus-5-5[high*, xhigh] / astra[high] / fable-5-1[high]
> - rescue：astra[xhigh] / fable-5-1[xhigh]
> 模型排名：
> 能力：gpt-6-luna < grok-4.7 ≤ gpt-6-sol < opus-5-5 ≈ gpt-6-astra ≈ fable-5-1
> 价格：gpt-6-luna << grok-4.7 < gpt-6-sol < opus-5-5 < gpt-6-astra < fable-5-1
> 速度：没有明显差异，不再列出
> gpt-6-sol和grok-4.7接近但grok-4.7更便宜
> 思考一点：在Claude Code中插件的advisor模式如何和内置的advisor共存？

## 二、codex-advisor 本轮已定的内容

下表按主题列出 codex-advisor 已定的内容。"状态"沿用 codex-advisor 决定台账的分类：

- **已确认**：用户明确决定的内容。
- **推导**：规格为闭合已确认决定而补充的内容，用户可以推翻。

"依赖的宿主事实"一栏只标出该条是否建立在 Codex 专有的机制上。它不判断这一条在 fable-advisor 是否适用。

| # | 内容 | 状态 | codex-advisor 依据 | 依赖的宿主事实 |
|---|---|---|---|---|
| H1 | 三档改名为主力 `mainstay`、攻坚 `crux`、后援 `rescue`。档位按模型划分，推理强度只做档内细分。多数任务在 `mainstay` 结束，极少数到 `rescue`。 | 已确认 | spec TR-1；台账 D1 | 无 |
| H2 | 档内排列顺序约等于使用顺序：第一个候选是默认。结果越依赖任务包写不进去的判断，越往后选。未标默认值的格子，以第一个列出的强度为默认。 | 已确认；默认值规则为推导 | TR-3、TR-4；D4、D5 | 无 |
| H3 | 首轮准入：默认 `mainstay`。已识别出关键难点，或需要处理相互制约的条件时，首轮可以直接用 `crux`。不设使用比例。首轮不用 `rescue`，除非用户声明。 | 已确认 | TR-5；D6 | 无 |
| H4 | 保留一个未启用的收窄选项：首轮 `crux` 只限失败看不见、失败代价高、已有证据表明会失败三种情况，以及用户声明。是否启用由用户凭日常观察决定。 | 已确认（保留） | TR-6；D7 | 无 |
| H5 | 能力失败后升到下一档，不在同一档内换模型，除非没有其他选择。升档后的模型级别不低于原来的模型；同一模型升档必须提高强度。在这条下限之上，按失败暴露的难点选择。 | 已确认 | TR-7；D9 | 无（codex-advisor 用 luna < sol < astra 比较级别） |
| H6 | 失败计数：一次完整尝试未过验收，加上同线程、同 dial 的一次返工也失败，且诊断归为能力，才算一次能力失败。路径是 `mainstay` → `crux` → `rescue` → 用户。`rescue` 只能经 `crux` 或由用户声明进入。首轮就在 `crux` 的任务，在 `crux` 失败一次即可进入 `rescue`。保留"同一模型只提升一次"。 | 已确认 | TR-8；D10 | 无 |
| H7 | 两条经验写进路由档案，作为已声明的假设：换模型的提升大于加强度；`xhigh` 有明显跃升。失效条件是下一次模型换代。 | 已确认 | TR-9；D13 | 无 |
| H8 | 过程咨询取代顾问的决策数据包，具体要求如下：<br>• 不带参数，自动携带调用方当前的全部有效上下文：压缩摘要、之后的全部消息，以及本轮未完成的工具调用。<br>• 顾问不带任何工具，只读工具也不行。证据必须是请求实际带的工具集合为空。<br>• 只返回计划、纠正、停止三种结果之一，并附上实际使用的模型和强度。<br>• 失败时明确返回失败。<br>• 只走宿主自己的认证通道。<br>• 主会话、worker 和 explorer 都能调用。 | 已确认；上下文定义、工具证据和认证通道三项为推导 | AC-3；D17、D18、D41、D43、D44 | 机制候选依赖 Codex：`fork_turns`、App Server、`codex exec` |
| H9 | 咨询所用的顾问 dial 跟随调用方：`mainstay` 调用方对应 `mainstay` 顾问，其余档位同理。主会话取不弱于自身的最低一档顾问；主会话模型不在路由表里时，取最强顾问。顾问没有自己的升级梯子。 | 已确认；最后一条为推导 | AC-4；D19、D16a | 无 |
| H10 | 调用姿态：比较调用方的模型和它要咨询的顾问模型。两者相同用精简姿态（只在多步任务定方法前、完成前各咨询一次）；不同用完整姿态（实质工作前、卡住时、换方法时、宣布完成前，多步任务至少两次，遇到冲突再对账一次）。不写死模型家族名单。 | 已确认 | AC-5；D20 | 无 |
| H11 | 采纳规则：默认采纳。照做后失败，或一手证据与建议矛盾时偏离，并说明理由。与约束冲突时直接不采纳。以推理缺陷为由不采纳时：顾问和调用方是不同模型，先对账一次；是同一模型，可以直接说明理由不采纳。建议不授予任何授权。 | 已确认；对账条件为推导 | AC-6；D21、D22 | 无 |
| H12 | 姿态文字改写自 Claude Code 和 rpiv-advisor 的调用说明，删掉"提交"要求，保留"下一条可见回复复述要点"。 | 已确认 | AC-7；D25 | 无 |
| H13 | 常驻：主会话的姿态说明由插件自带的 `SessionStart` 钩子注入；子代理的姿态写进各自的入口说明。 | 已确认 | AC-8、EN-5；D27、D28 | Codex 钩子 |
| H14 | 完成前强制：只用插件自带的 `SubagentStop` 钩子拦 worker（改过文件、且最后一次改动后没咨询时，拦一次）。不用 `Stop` 钩子逐轮拦主会话，因为钩子分不清一轮结束和任务完成，逐轮拦截的成本也高。 | 已确认 | AC-9；D29、D30 | Codex 钩子 |
| H15 | 每次派发都自动核对实际模型和强度。不匹配时当场报告给主会话，受影响的工作保持待定。 | 已确认 | AC-10；D31 | Codex 钩子与会话记录 |
| H16 | 保留独立验收：基于数据包、在新线程中进行，允许只读检查。验收 dial 按被验收工作所在的档位选择；低置信度的结论交给用户决定，不自动升档。 | 已确认 | AC-1、AC-2；D14、D16 | 无 |
| H17 | 不为观察效果增加标记、持久日志或统计，效果由用户凭日常观察判断。只允许为强制咨询保留会话内的临时状态。 | 已确认 | AC-11；D8、D33 | 无 |
| H18 | 插件钩子的信任是用户的关口：插件不替用户信任钩子，也不使用绕过参数；安装、更新和发布步骤都包含 `/hooks` 审阅。 | 推导 | AC-12；D42、D46 | Codex 钩子信任机制（Hooks 文档，2026-09-26 读取） |
| H19 | codex-advisor 还有两项未决：<br>• O3：完成前那次咨询失败时怎么算；<br>• O4：临时环境里的实机检查能否绕过钩子信任。 | 未决 | spec §Open Decisions | O4 依赖 Codex |

以下内容已被否决，列出来以免新讨论在不知情时重新引入：
- 首轮 light、standard 自由平选，外加两次失败才开的 senior gate。
- 同一档内换模型重试。
- 整体替换顾问、放弃独立验收。
- 逐轮拦主会话的 `Stop` 钩子（codex-advisor 称为方案 A）。
- 为观察效果增加日志。
- 原样照搬 rpiv 的调用说明。
- 顾问在更强时，调用方也可以直接否决它的建议。
- 顾问设置自己的升级梯子。

完整清单和依据见 codex-advisor `sources.md` §2.4。

## 三、fable-advisor 与 codex-advisor 的不同点（用户给出）

1. **explorer 优先使用同厂商的模型。** 新表的 explorer 各档都把 Claude 模型放在首位：`mainstay` 是 haiku-4.5，`crux` 是 sonnet-5，`rescue` 是 opus-5-5。
2. **路由表是多厂商的。** 覆盖三条车道：claude 车道（haiku-4.5、sonnet-5、opus-5-5、fable-5-1）、codex 车道（gpt-6-luna、gpt-6-sol、gpt-6-astra）、grok 车道（grok-4.7）。
3. **模型排名。**
   - 能力：gpt-6-luna < grok-4.7 ≤ gpt-6-sol < opus-5-5 ≈ gpt-6-astra ≈ fable-5-1。
   - 价格：gpt-6-luna << grok-4.7 < gpt-6-sol < opus-5-5 < gpt-6-astra < fable-5-1。
   - 速度不再列出。
   - gpt-6-sol 和 grok-4.7 能力接近，但 grok-4.7 更便宜。
4. **与 Claude Code 内置 advisor 的共存问题。**

## 四、fable-advisor 与宿主的现状事实

### fable-advisor 5.2.0

- **档位。** 现在是 light、standard、senior 三档。light 和 standard 组成首轮池；senior 要在池内出现两次能力失败，或由用户声明才能进入。升级梯是 R1–R4。来源：`CONTEXT.md` 的"档位""升级梯"两条，以及路由档案。
- **路由表位置。** 路由表是用户级档案，不随插件发布（ADR 0017）。编辑源是 `docs/agents/fable-advisor-routing.md`，由配套安装器写到 `~/.claude/docs/fable-advisor-routing.md`。档案规定：任何相关模型换代时要重新评估。现行档案锚定的是 grok-4.6、gpt-5.6-sol、gpt-5.6-luna 和 opus-5；新表换成了 grok-4.7、gpt-6-*、opus-5-5，已经触发这一条。
- **两张填充表。** 档案分别为 Claude Code 和 Cursor 写了填充表。Cursor 表受当回合 allowlist 的约束：2026-09-16 时，Sonnet 和 Haiku 在 Cursor 里没有 slug。用户这次给出的新表没有注明是哪个宿主的。
- **现行档案里的其他规则**：
  - 格内候选按车道默认顺序排列：grok › codex › claude。
  - 专长只用来打破平局：前端偏 claude 车道，后端偏 codex 车道。
  - "Luna 当 worker"只在用户声明时，或任务简单且需要 GPT 家族时使用。
  - Haiku 没有强度维度。
- **车道和 agent 文件。**
  - 每个（角色，强度）组合一个 agent 文件：`explorer-h/xh`、`worker-md/h/xh`、`advisor-l/md/h/xh`。
  - claude 车道靠 agent 文件加每次派发时指定的 `model` 派发。
  - codex 和 grok 车道经各自的 runner 调用外部 CLI。
  - 档位只写在路由档案里，没有写进 agent 文件名。这一点和 codex-advisor 的"按档位命名入口"不同。
- **决策类型门**（`CONTEXT.md`）：咨询时机是一张五项清单：
  1. 架构、数据迁移、API 形状、重构策略；
  2. 推翻既定方案；
  3. 改公共接口或跨模块依赖；
  4. 放宽验收标准；
  5. 同一问题两次失败。

  ADR 0015 决定 3 退役了第六项"宣告多步交付物完成前"。理由是验收形状只经验证 Tier 3 到达，不按步数触发。ADR 0015 同时写了重议条件：编排姿态下同族多步改动漏判累计两次及以上时重议。
- **已有钩子。** `plugin/hooks/hooks.json` 已经有一个主会话 `Stop` 钩子，即 receipt gate：`.fable-advisor/pending/` 下的任务包缺少完整回执时，阻止宣称完成。
- **runner 回执的来源。** 回执里的 `model_used` 和 `effort` 取自提交给 CLI 的配置，不是对服务端生效配置的独立观测（见 `docs/fable-advisor-orchestration-handoff-2026-09.md`）。
- **双宿主。** 插件同时支持 Claude Code 和 Cursor（ADR 0010）。Cursor 侧另有用户级的 `preToolUse` 门和 pin 规则（ADR 0011）。

### Claude Code 内置 advisor

来源：[Claude Code advisor 文档](https://code.claude.com/docs/en/advisor)，2026-09-25 读取。另有一项本会话观察，见最后一条。

- **机制。**
  - 它是服务端工具，不带参数，会转发当前会话的完整对话，包括全部工具调用和结果。
  - 什么时候调用由模型自己决定，没有调用次数上限。
  - 每次调用都会重新读取完整对话，这部分不走缓存。
- **开关。**
  - 开启方式：`/advisor`、`advisorModel` 设置、`--advisor` 参数。
  - 关闭方式：`/advisor off`，或设置 `CLAUDE_CODE_DISABLE_ADVISOR_TOOL=1`。
- **配对规则：顾问必须不弱于主模型。** 与本表相关的几条：
  - 主模型是 Fable 5.1 时，只接受 Fable 5.1 当顾问。
  - 主模型是 Opus 5.5 时，接受 Fable 和 Opus 5 及以上。
  - 主模型是 Sonnet 5 时，接受 Fable、Opus 4.7 及以上、Sonnet 5。
  - Haiku 4.5 可以调用顾问，但不能当顾问。
- **子代理。** 子代理继承已配置的顾问，并按自己的模型重新做配对检查。
- **适用范围。**
  - 只在 Anthropic API 上可用，还需要能拉取功能开关。
  - codex、grok 车道调用的是外部 CLI，不在它的覆盖范围内。
- **本会话观察（2026-09-26）。** 开启内置 advisor 后，Claude Code 会往系统提示里注入一段调用说明，内容与 H12 的来源一致：实质工作前调用、完成前先落盘再调用、卡住时调用、证据冲突时对账。

### 不能直接搬过来的 codex-advisor 事实

以下事实是 Codex 专有的，对 Claude Code 和 Cursor 需要另行核实：
- `fork_turns` 的覆盖规则；
- App Server 的 `thread/fork`；
- Codex 钩子的哈希信任和 `/hooks` 审阅；
- 临时 `CODEX_HOME` 的本地安装路线；
- codex-advisor 的入口命名和安装器。

## 五、新讨论需要确定的问题

以下问题只列事实和可能的方向，不含推荐。

1. **新表的名称和缺项。**
   - 表里有简写和笔误：`luna`、`sol`、`astra`、`6-sol`、`opus5-5`。它们与完整模型 ID（`gpt-6-*`、`claude-opus-5-5`、`claude-sonnet-5`、`claude-haiku-4-5-20251001`、`claude-fable-5-1`、`grok-4.7`）的对应关系需要确认。
   - haiku-4.5 和 sonnet-5 出现在表里，但不在能力和价格排名中。
   - Haiku 没有强度维度，表里写的 `haiku-4.5` 应当按"无强度"处理。
   - worker `crux` 的 `astra[low, medium]` 没有标默认值。
2. **"同厂商优先"的范围和含义。**
   - 只管 explorer，还是也管其他角色？
   - "同厂商"以主代理的厂商为准吗？在 Cursor 里主代理不是 Claude 时怎么办？
   - 它和另外两条规则怎么并存：H2 的"档内越往后越依赖判断"，以及现行档案的"grok › codex › claude"车道顺序？新表 explorer 的 `rescue` 把能力更强的 opus-5-5 排在 gpt-6-sol 前面。
3. **多厂商排名下，升档下限怎么比较。**
   - 排名里有 ≈ 和 ≤。"模型级别不低于"遇到这些关系时怎么算？
   - opus-5-5、gpt-6-astra、fable-5-1 能力相当，它们之间互相切换算不算升级？
   - "同一模型只提升一次"在跨厂商切换时怎么计数？
   - 排名里没有的模型（第 1 问）怎么参与比较？
4. **`rescue` 放两个候选是否有意为之。** codex-advisor 讨论时用户说过"第三档通常只留一个模型"；新表的三个角色在 `rescue` 各有两个候选。
5. **顾问格子有多个候选时，咨询用哪一个。**
   - 选择会影响 H10 的姿态判断：调用方和顾问是同一模型时用精简姿态。
   - 主代理是 fable-5-1 或 opus-5-5 时，按 H9 的"不弱于调用方"，在能力相当的候选之间怎么取？
   - 顾问 `crux` 把 opus-5-5 排在首位，`mainstay` 和 `rescue` 把 astra 排在首位，这是否有意为之？
6. **怎样与 Claude Code 内置 advisor 共存。** 这是用户提出的问题。需要确定：
   - 哪些调用方、哪些场景用内置 advisor，哪些用插件的过程咨询。内置 advisor 只覆盖 Claude 模型，并受配对规则限制；跨厂商顾问（例如 astra）只能走插件。
   - 两套调用说明（内置注入的一段，加上插件的 H13 常驻文本）同时出现在上下文时，怎么避免重复或冲突。
   - 内置 advisor 开着的时候，插件是否关闭自己的同类注入。
   - 插件的跨厂商咨询怎样拿到 Claude 会话的完整上下文。Claude Code 钩子是否提供对话记录路径，需要核实。
   - codex、grok 车道的执行者不在内置 advisor 的覆盖范围内，它们怎么咨询。
   - Cursor 没有这个内置功能，Cursor 侧怎么处理。
   - 内置 advisor 不属于"新线程、按数据包"的独立验收。H16 规定独立验收仍由插件的 advisor 代理负责；这一点在 fable-advisor 是否照旧？
7. **决策类型门和新调用姿态是什么关系。** 五项门是保留、合并还是被取代？H10 的"宣布完成前咨询"是过程咨询，不是验收，它和 ADR 0015 退役"宣告多步交付物完成前"的决定是什么关系？
8. **完成前强制怎么落地。**
   - fable-advisor 已经有主会话 `Stop` 钩子（receipt gate），而 H14 否决了"逐轮拦主会话"。
   - claude 车道的 worker 是 Claude 子代理，可以用 `SubagentStop` 拦；codex、grok 车道的 worker 是外部 CLI，不会触发 `SubagentStop`，需要另想办法。
   - codex-advisor 的未决 O3（完成前咨询失败时怎么算）在这里同样存在。
9. **逐次派发核对的证据来源。** runner 回执记录的是提交的配置，不是独立观测。claude 车道派发时指定的 `model` 又怎样得到独立观测？
10. **Cursor 侧。**
    - 新表是否也用于 Cursor？
    - allowlist 缺少对应 slug 时怎么处理？
    - Cursor 的钩子能否实现 H13 到 H15？
11. **现行档案里用户这次没有提到的规则**，是保留、修改还是删除：
    - "grok › codex › claude"车道默认顺序；
    - 专长打破平局的规则；
    - "Luna 当 worker"的限制；
    - 2026-09-16 的测试集数据；
    - 规格外的额度和期限声明。
12. **版本号。** 当前是 `5.2.0`。档位改名会改变路由档案和规则文字的含义，版本号由用户决定。
13. **钩子信任。** H18 基于 Codex 的钩子信任机制。Claude Code 和 Cursor 的插件钩子是否需要用户单独信任，需要核实。codex-advisor 的 O4 是 Codex 专有的，不直接适用。

## 六、需要实机核实的事实

- grok-4.7、gpt-6-luna、gpt-6-sol、gpt-6-astra、opus-5-5、sonnet-5、haiku-4.5、fable-5-1：在各自车道和两个宿主上能否调用，新表里的每个强度是否可用。
- Claude Code 和 Cursor 的钩子：有哪些事件，输入里有哪些字段（例如对话记录路径、子代理的模型），能否阻止结束、能否注入上下文。
- Claude Code 内置 advisor：在本机主模型和子代理模型上实际能否挂载，以及配对结果。

## 七、材料

| 材料 | 位置 | 用途 |
|---|---|---|
| codex-advisor 规格 | `~/develop/personal/GitHub/codex-advisor/.scratch/tiers-and-advisor-consult/spec.md` | H1–H19 的完整条文、理由、偏离清单 |
| codex-advisor 原文与决定台账 | 同目录 `sources.md`（第一部分：用户原话；§2.4：决定台账；§2.5：未决事项） | 每条决定的状态和依据 |
| codex-advisor 讨论记录 | `~/develop/personal/GitHub/codex-advisor/.agent-discuss/tiers-and-advisor-next-iteration/`（`request-001.md`、`request-002.md`、`claude/001.md`、`gpt/001.md`、`gpt/002.md`、`final.md`） | 溯源 |
| codex-advisor 执行者承接审查 | 同规格目录的 `handoff-review.md`（SHA-256 `46069f0ae81ee5a2c2ccac88bd7121cadd4b2c4ccdcac31fa72c30a915f55890`） | 审查提出的 F1–F5 如何修进规格 |
| rpiv-advisor 参考实现 | `~/develop/personal/GitHub/rpiv-mono/packages/rpiv-advisor/`，提交 `d74b1c99830a565f3df3f37e0a36616d17ffc574` | 零参数咨询和调用说明的来源 |
| fable-advisor 现状 | 本仓库的 `CONTEXT.md`、`docs/adr/0014`–`0020`、`docs/agents/fable-advisor-routing.md`、`plugin/skills/orchestration/`、`plugin/hooks/` | 现行规则 |
| Claude Code advisor 文档 | <https://code.claude.com/docs/en/advisor>（2026-09-25 读取；2026-09-26 有访问者遇到 HTTP 403） | 内置 advisor 的事实 |

codex-advisor 的规格目录和讨论目录都没有提交到 git，只在本机这个工作区里能访问。如果新讨论要在其他检出或其他机器上进行，需要先提交这些材料，或者复制一份过去。
