# Fable Advisor 路由档案

本用户路由档案于 2026-12-21 声明。锚定 `gpt-6.3-astra`、`haiku`、`sonnet`、`opus`、`fable` 与 `gemini-4-neon`。四个 Claude 名称是 Claude Code 的模型别名：别名改指另一个型号时，条目的强度不变。相关的 GPT 或 Gemini 型号换代时重估对应条目。`fable-advisor:orchestration` 读取本档案并拥有编排行为，包括档位准入与升级梯。运行中的会话重启之前仍用旧档案。

## 档位与格内选择

- 表中有两列。`mainstay`（主力）承担大多数日常工作，`crux`（攻坚）处理难点。`crux` 失败后，把任务交给我。一个档位是每个角色的一组拨盘；同一型号可以按不同强度落在不同档位。
- `›` 分隔候选。
- 候选顺序是我的偏好，不按能力排序。不同模型家族各有擅长点，因此按需选择候选。
- worker 默认按擅长点委派，因为 Claude 更擅长前端，GPT 更擅长后端：前端任务选格内第一个 Claude 候选，后端任务选格内第一个 GPT 候选。worker 的其他任务和其他角色选第一个候选；任务落在某个后面候选的擅长点上时选它。其他擅长点：「家族擅长点」表中列出的擅长点；想听不同厂商的意见时优先跨厂商的候选。
- 车道默认顺序是 codex 车道 › claude 车道。它只在几个候选同样合适时，以及需要替换候选时起作用——整条车道不可用、单个候选不可用、codex runner 对某个型号启动失败，都按这个顺序换，不按书写顺序。
- 升档示例路径（worker）：`sonnet[high]` → `gpt-6.3-astra[high]` → 我。

## 家族擅长点

| 家族 | 擅长点 |
|---|---|
| Claude | 前端 |
| GPT | 后端、复杂任务 |
| Gemini | 第三方评审、方案发散、界面文案与交互 |

## advisor 映射

- 评审交给 Gemini，因为编排和干活的是 Claude 与 GPT。验收形状：`mainstay`，`gemini-4-neon[high]`；高风险改动用 `crux`，`gemini-4-neon[xhigh]`。
- 改动一旦写错，可能让人多付或少付钱、让不该进的人进来、把消息发给不该收的人，或弄坏无法从别处还原的数据，就是高风险。按改动做了什么判断，不看文件在哪里；只改文案、样式或注释的不算高风险。
- 决策形状：`mainstay`，`gemini-4-neon[high]`。合并过 Gemini 草案的方案交给 `gpt-6.3-astra[medium]`，因为其中一部分出自 Gemini。
- agy 车道不可用时，读者取自没有写这份改动的厂商：自写与 Claude `worker` 的改动用 `gpt-6.3-astra[medium]`（`--scene review --model gpt-6.3-astra`），`crux` 用 `gpt-6.3-astra[high]`（再加 `--tier crux --effort high`）；GPT `worker` 的改动走 claude 车道，用 `opus[high]`，`crux` 用 `opus[xhigh]`。`account_blocked` 与 `not_logged_in` 不换读者，停下交用户处理（[agy-lane.md](agy-lane.md)）。
- 一次验收只交给一位读者。
- verdict 自报低置信度：`crux`。
- 复杂方案的盲双轨出稿与界面文案交互顾问走 agy 车道：默认 `gemini-4-neon[high]`，极复杂架构用 `crux` 的 `gemini-4-neon[xhigh]`。

## 会话续用窗口

- claude 车道在 Claude Code（向子代理发 `SendMessage`）：1 小时。
- codex 车道：1 小时。
- agy 车道：1 小时。

每个窗口从该车道的上次活动起算。这些窗口是我的续用政策，不是实测的缓存寿命。

## Claude Code 候选

到达方式：GPT 经 codex runner，Gemini 经 agy runner（只用于 advisor 报告模式），每个场景文件带两档的默认拨盘；Claude 经本插件的 agent 文件，每份带该格的第一个 Claude 拨盘（[lanes-claude-code.md](lanes-claude-code.md)）。

| 角色 | `mainstay` | `crux` |
|---|---|---|
| explorer | haiku[high*, xhigh] | sonnet[high*, xhigh] › opus[high*, xhigh] |
| worker | sonnet[high*, xhigh] › gpt-6.3-astra[medium] | opus[medium*, high, xhigh] › gpt-6.3-astra[high*, xhigh] |
| advisor | gemini-4-neon[high] › gpt-6.3-astra[medium] › opus[high] › fable[medium] | gemini-4-neon[xhigh] › gpt-6.3-astra[high*, xhigh] › opus[xhigh] › fable[high*, xhigh] |

