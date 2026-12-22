# agy lane

`agy lane` 经 Antigravity 命令行 `agy` 运行 Gemini，只用只读的 `advisor` 报告模式。它服务验收评审与决策评审、盲双轨方案的 Gemini 一方（[plan-gate.md](plan-gate.md)），以及其他只读契约，例如界面文案与交互评审。它不跑任何 `worker`。

## Spec

`.fable-advisor/pending/<slug>.json`，一个 JSON 对象：

```json
{
  "title": "…", "objective": "…", "files": ["…"], "interfaces": "…", "constraints": "…",
  "role": "advisor", "mode": "report", "tier": "mainstay", "lane": "agy",
  "model": "gemini-4-neon", "effort": "high"
}
```

- `mode` 必须是 `report`；写了 `lane` 时必须是 `agy`。`role`、`tier`、`basis` 与类型写法的调整按 [runners.md](runners.md) 第 1 节。
- 拨盘取路由档案的「advisor 映射」。型号标识可以带强度后缀（`-high`）；此时 `effort` 与后缀一致，或省略。不在 runner 已知清单里的型号原样传给 `agy`，没写 `effort` 时不带强度。
- 可选：`title`（规则与 codex runner 相同）、`idle_timeout_sec`（默认 600）、`timeout_sec`、`resume_session_id`、`force`。`verification` 里的命令不执行，标准错误里写明这一点。其他任何键都是 `spec_invalid`。

把它单独放在一次后台 Bash 调用里运行：

```
node "<plugin root>/scripts/run-agy.mjs" --spec .fable-advisor/pending/<slug>.json --cwd <repo> [--force]
```

`dispatch.mjs` 带 `--scene plan` 或 `--scene review` 时，替你写出 spec 并运行这条命令；其他 agy 请求的 spec 由你自己写。

## 只读运行与写入检测

runner 在 `--cwd` 工作区里启动 `agy`，带报告前言与只读指令。它读取 stream-json 事件，对每次工具调用分类一次：

- `write_file`、`edit_file`：不论目标路径，这次运行以 `unexpected_diff` 结束。告知用户，然后先用 `git status` 与 `git diff` 检查工作区，再依赖它。
- `run_command`：命令行记进 receipt 的 `commands`；这次运行不因它失败。`commands` 不为空时，信任工作区之前先检查 `git status` 与 `git diff`，因为命令可以写文件。
- 读工具以外的其他工具：工具名记进 `unknown_tools`。

runner 不取工作区快照。不发事件的写入，或落在工作区之外的写入，检测不到；被覆盖的未提交文件，runner 无法恢复。receipt 的 `changed_files` 恒为空。

## 环境

子进程拿到父进程的环境，但去掉名字以 `CLAUDE`、`CODEX_` 或 `ANTIGRAVITY_` 开头的变量。其他变量，包括机密，对 `agy` 运行的命令仍然可见：绝不要求 Gemini 读取或打印环境变量。在车道内（`FABLE_LANE_ACTIVE=1`），`run-agy.mjs` 与 `dispatch.mjs` 拒绝启动。

## Receipt

runner 打印 receipt，并写入 `.fable-advisor/receipts/<spec_hash>.json`。除公共键（`error_class`、`reason`、`next_action`、`report`、`model`、`effort`、时间戳）之外，它还带 `producer` 与 `lane`（`agy`）、`agy_conversation_id`、`resumed_from`、`commands` 与 `unknown_tools`。完整的运行删除它的 pending spec。

按 `next_action` 行事；车道不可用而又要评审时，下一位读者按路由档案的「advisor 映射」取。`account_blocked` 与 `not_logged_in` 必须停下：不要重试，不要换候选；立即告知用户，并删除 pending spec。

一次已经启动、并以 `complete` 或 `interrupted` 以外任何错误类结束的运行，为该车道开启 300 秒冷却，记录在 `~/.fable-advisor/cooldown/` 下。

## 续接

把 `resume_session_id` 设为 receipt 的 `agy_conversation_id`，在同一个 `--cwd` 里运行。续用窗口从该会话最后一份 receipt 算起。经 `dispatch.mjs` 时传 `--resume <id>`。

## 界面文案与交互评审

它没有专用场景。spec 写明：页面服务的人群；它帮他们完成的任务；当前文案与交互流程，原文照录；要评判的内容。采纳每条建议之前，先对照真实行为核验它。
