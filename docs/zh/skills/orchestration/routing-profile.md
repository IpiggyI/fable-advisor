# Fable Advisor 路由档案

本用户路由档案于 2026-12-28 声明，锚定 `astra`、`haiku`、`sonnet`、`opus`、`fable` 与 `gemini-4-neon`。`luna`、`sol` 和 `astra` 是 GPT 系列：每次派发取 Codex 列出的该系列最新型号，续用的会话保留原来的型号。

## Claude Code 候选

| 角色 | `mainstay` | `crux` |
|---|---|---|
| worker | sonnet[high*, xhigh] › astra[medium] | opus[medium*, high, xhigh] › astra[high*, xhigh] |
| advisor | astra[high] › gemini-4-neon[xhigh] › opus[high] › fable[medium] | astra[high] › gemini-4-neon[xhigh] › opus[xhigh] › fable[high*, xhigh] |

`›` 按偏好排列候选；`*` 标出默认强度。`crux` 用于难点；它失败时，任务交给我。

## 家族擅长点

| 家族 | 擅长点 |
|---|---|
| Claude | 前端 |
| GPT | 后端、复杂任务 |
| Gemini | 第三方评审、方案发散、界面文案与交互 |

## 评审

- 默认由 GPT 评审。GPT 的 `worker` 写过其中任何一部分时，由 Gemini 评审。
- 合并过 Gemini 草案的方案交给 `astra[high]`。
- GPT 不可用时，Gemini 评审 Claude 的改动。Gemini 不可用时，`opus[high]` 评审 GPT 的改动。账号被封锁或没有登录时，停下来交给我处理。
