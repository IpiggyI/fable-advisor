# Fable Advisor 路由档案

本用户路由档案于 2026-12-12 声明。锚定 `gpt-6.3-astra`、`haiku-5-5`、`sonnet-5-5`、`opus-5-5`、`fable-5-2` 与 `gemini-4-neon`。任一相关模型换代时重估对应条目。`fable-advisor:orchestration` 读取本档案并拥有编排行为，包括档位准入与升级梯。运行中的会话重启之前仍用旧档案。

## 档位与格内选择

- 三列：`mainstay`（主力）承担大多数日常工作，`crux`（攻坚）处理难点，`rescue`（后援）只在 `crux` 失败后或凭我的声明进入。一个档位是每个角色的一组拨盘；同一型号可以按不同强度落在不同档位。
- `›` 分隔候选。
- 候选顺序是我的偏好，不是能力或价格排名。不同模型家族各有擅长点，因此按需选择候选。
- worker 默认按擅长点委派，因为 Claude 更擅长前端，GPT 更擅长后端：前端任务选格内第一个 Claude 候选，后端任务选格内第一个 GPT 候选。worker 的其他任务和其他角色选第一个候选；任务落在某个后面候选的擅长点上时选它。其他擅长点：型号排名表里各家族的擅长点；价格低本身就是擅长点；想听不同厂商的意见时优先跨厂商的候选。
- 车道默认顺序是 codex 车道 › claude 车道。它只在几个候选同样合适时，以及需要替换候选时起作用——整条车道不可用、单个候选不可用、codex runner 对某个型号启动失败，都按这个顺序换，不按书写顺序。
- 升档示例路径（worker）：`sonnet-5-5[high]` → `gpt-6.3-astra[high]` → `opus-5-5[xhigh]` → 我。

## 型号排名

- 能力按定位排名，从低到高依次是 `starter`（入门）、`midrange`（中端）、`premium`（高端）、`flagship`（旗舰）。每个家族只给自己的型号定位。一个型号的定位更低，才算低于另一个型号；同一定位里不同家族的型号不分高下，在它们之间换模型不算降级。破折号表示该家族在这个定位没有型号。

| 家族 | `starter` | `midrange` | `premium` | `flagship` | 擅长 |
|---|---|---|---|---|---|
| Claude | haiku-5-5 | sonnet-5-5 | opus-5-5 | fable-5-2 | 前端 |
| GPT | — | — | — | gpt-6.3-astra | 后端、复杂任务 |
| Gemini | — | — | — | gemini-4-neon | 方案发散、界面文案与交互 |

- 价格：`gemini-4-neon` < `gpt-6.3-astra` < `sonnet-5-5` < `opus-5-5` < `fable-5-2`。
- 各型号速度无明显差异。

## 已声明假设

- 换模型带来的提升大于提高强度。
- `xhigh` 有明显跃升。

两条都在下一次模型换代时失效；届时重估本表。

## advisor 映射

- 代码验收与跨厂商交付物审阅不走 agy 车道，同一次代码验收因此不会同时派给 GPT 与 Gemini。验收形状：`mainstay`，`gpt-6.3-astra[medium]`。
- diff 涉及钱或计费、权限与登录、对外发消息、关键数据写入或数据迁移的文件时，验收形状用 `crux`，`gpt-6.3-astra[high]`。
- 决策形状：`mainstay`，`gpt-6.3-astra[medium]`。
- verdict 自报低置信度：`crux`。
- 复杂方案的盲双轨出稿与界面文案交互顾问走 agy 车道：默认 `gemini-4-neon[high]`，极复杂架构用 `crux` 的 `gemini-4-neon[xhigh]`。
- `rescue`：只凭我的声明。

## 会话续用窗口

- claude 车道在 Claude Code（向子代理发 `SendMessage`）：1 小时。
- codex 车道：1 小时。
- agy 车道：1 小时。

每个窗口从该车道的上次活动起算。这些窗口是我的续用政策，不是实测的缓存寿命。

## Claude Code 候选

到达方式：GPT 经 codex runner（spec `model`、`effort`）；Gemini 经 agy runner（只用于 advisor 报告模式）；Claude 经本插件的 agent 文件加按次 `model`（派发不带 `name`）。按次 `model` 只接受别名 `haiku`、`sonnet`、`opus`、`fable`；别名是指针，实际运行的型号以子代理记录中的 `message.model` 为准。每个 Claude 拨盘对应的 agent 文件：`<role>-<effort>`，强度缩写为 `l`、`md`、`h`、`xh`（依次对应 `low`、`medium`、`high`、`xhigh`），派发时带该拨盘型号的 `model` 别名（`opus-5-5` → `opus`）。

| 角色 | `mainstay` | `crux` | `rescue` |
|---|---|---|---|
| explorer | haiku-5-5[medium*, high] | sonnet-5-5[medium*, high] | opus-5-5[high*, xhigh] |
| worker | sonnet-5-5[high*, xhigh] › gpt-6.3-astra[medium] | opus-5-5[medium*, high] › gpt-6.3-astra[high] | opus-5-5[xhigh] › gpt-6.3-astra[xhigh] |
| advisor | gpt-6.3-astra[medium] › opus-5-5[medium*, high] › fable-5-2[low*, medium] › gemini-4-neon[high] | gpt-6.3-astra[high] › opus-5-5[xhigh] › fable-5-2[high] › gemini-4-neon[xhigh] | gpt-6.3-astra[xhigh] › fable-5-2[xhigh] |

