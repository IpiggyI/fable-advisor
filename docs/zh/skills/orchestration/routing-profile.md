# Fable Advisor 路由档案

本用户路由档案于 2026-12-19 声明。锚定 `gpt-6.3-astra`、`haiku-5-5`、`sonnet-5-5`、`opus-5-5`、`fable-5-2` 与 `gemini-4-neon`。任一相关模型换代时重估对应条目。`fable-advisor:orchestration` 读取本档案并拥有编排行为，包括档位准入与升级梯。运行中的会话重启之前仍用旧档案。

## 档位与格内选择

- 表中有两列。`mainstay`（主力）承担大多数日常工作，`crux`（攻坚）处理难点。`crux` 失败后，把任务交给我。一个档位是每个角色的一组拨盘；同一型号可以按不同强度落在不同档位。
- `›` 分隔候选。
- 候选顺序是我的偏好，不按能力排序。不同模型家族各有擅长点，因此按需选择候选。
- worker 默认按擅长点委派，因为 Claude 更擅长前端，GPT 更擅长后端：前端任务选格内第一个 Claude 候选，后端任务选格内第一个 GPT 候选。worker 的其他任务和其他角色选第一个候选；任务落在某个后面候选的擅长点上时选它。其他擅长点：「家族擅长点」表中列出的擅长点；想听不同厂商的意见时优先跨厂商的候选。
- 车道默认顺序是 codex 车道 › claude 车道。它只在几个候选同样合适时，以及需要替换候选时起作用——整条车道不可用、单个候选不可用、codex runner 对某个型号启动失败，都按这个顺序换，不按书写顺序。
- 升档示例路径（worker）：`sonnet-5-5[high]` → `gpt-6.3-astra[high]` → 我。

## 家族擅长点

| 家族 | 擅长点 |
|---|---|
| Claude | 前端 |
| GPT | 后端、复杂任务 |
| Gemini | 方案发散、界面文案与交互 |

## advisor 映射

- 代码验收与跨厂商交付物审阅不走 agy 车道，同一次代码验收因此不会同时派给 GPT 与 Gemini。自写与 Claude `worker` 改动的验收形状：`mainstay`，`gpt-6.3-astra[medium]`；GPT `worker` 改动的验收形状：`mainstay`，`opus-5-5[medium]`，走 claude 车道。
- diff 涉及钱或计费、权限与登录、对外发消息、关键数据写入或数据迁移的文件时，验收形状用 `crux`：自写与 Claude `worker` 的改动用 `gpt-6.3-astra[high]`，GPT `worker` 的改动用 `opus-5-5[xhigh]`。
- 决策形状：`mainstay`，`gpt-6.3-astra[medium]`。
- verdict 自报低置信度：`crux`。
- 复杂方案的盲双轨出稿与界面文案交互顾问走 agy 车道：默认 `gemini-4-neon[high]`，极复杂架构用 `crux` 的 `gemini-4-neon[xhigh]`。

## 会话续用窗口

- claude 车道在 Claude Code（向子代理发 `SendMessage`）：1 小时。
- codex 车道：1 小时。
- agy 车道：1 小时。

每个窗口从该车道的上次活动起算。这些窗口是我的续用政策，不是实测的缓存寿命。

## Claude Code 候选

到达方式：GPT 经 codex runner（spec `model`、`effort`；每个场景文件带两档的默认拨盘）；Gemini 经 agy runner（只用于 advisor 报告模式）；Claude 经本插件的 agent 文件，每个角色每个档位一份，名为 `<角色>-<档位>`，派发不带 `name`。每份文件的 `model` 与 `effort` 是该格的第一个 Claude 拨盘，所以用这个拨盘派发时两者都不传；用格内其他 Claude 拨盘时，按次传入 `model` 与 `effort`，`model` 取该拨盘型号的别名（`opus-5-5` → `opus`）。按次 `model` 只接受别名 `haiku`、`sonnet`、`opus`、`fable`；别名是指针，实际运行的型号以子代理记录中的 `message.model` 为准。

| 角色 | `mainstay` | `crux` |
|---|---|---|
| explorer | haiku-5-5[medium*, high] | sonnet-5-5[medium*, high] › opus-5-5[high*, xhigh] |
| worker | sonnet-5-5[high] › gpt-6.3-astra[medium] | opus-5-5[medium*, high, xhigh] › gpt-6.3-astra[high*, xhigh] |
| advisor | gpt-6.3-astra[medium] › opus-5-5[medium*, high] › fable-5-2[low*, medium] › gemini-4-neon[high] | gpt-6.3-astra[high*, xhigh] › opus-5-5[xhigh] › fable-5-2[high*, xhigh] › gemini-4-neon[xhigh] |

