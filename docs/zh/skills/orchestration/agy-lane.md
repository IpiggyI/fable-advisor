# agy lane

`agy lane` 经 Antigravity 命令行 `agy` 运行 Gemini，只用只读的 `advisor` 报告模式。它只服务两种用途：盲双轨方案的 Gemini 一方，以及界面文案与交互顾问（[plan-gate.md](plan-gate.md)）。代码验收与跨厂商交付物审阅留在 `codex lane`，`agy lane` 不跑任何 `worker`。

## Spec

`.fable-advisor/pending/<slug>.json`，一个 JSON 对象：

```json
{
  "title": "…", "objective": "…", "files": ["…"], "interfaces": "…", "constraints": "…",
  "role": "advisor", "mode": "report", "tier": "mainstay", "lane": "agy",
  "model": "gemini-4-neon", "effort": "high"
}
```

- `role` 必须是 `advisor`，`mode` 必须是 `report`。型号以 `gemini-` 开头时 `lane` 默认为 `agy`；仍然写上它。
- 拨盘必须落在路由档案该 `tier` 的 `advisor` 格内：`mainstay` 为 `gemini-4-neon[high]`，极复杂的架构用 `crux` 的 `gemini-4-neon[xhigh]`。型号标识可以带强度后缀（`-high`）；此时 `effort` 与后缀一致，或省略。
- `basis` 遵循路由规则：`mainstay` 省略，`crux` 写 `{"kind": "low-confidence" | "user-declaration", "ref": "…"}`。
- 可选：`title`（规则与 codex runner 相同）、`idle_timeout_sec`（默认 600）、`timeout_sec`、`resume_session_id`、`allow_stale_reuse_reason`、`force`。`verification` 省略或写 `[]`。其他任何键都是 `spec_invalid`。

把它单独放在一次后台 Bash 调用里运行：

```
node "<plugin root>/scripts/run-agy.mjs" --spec .fable-advisor/pending/<slug>.json --cwd <repo> [--force]
```

`dispatch.mjs --scene plan` 与 `--scene ui-copy` 替你写出 spec 并运行这条命令。

## 只读运行与写入检测

runner 在 `--cwd` 工作区里启动 `agy`，带报告前言与只读指令。它读取 stream-json 事件，对每次工具调用分类一次：

- `write_file`、`edit_file`：不论目标路径，这次运行以 `unexpected_diff` 结束。告知用户，然后先用 `git status` 与 `git diff` 检查工作区，再依赖它。
- `run_command`：命令行记进 receipt 的 `commands`；这次运行不因它失败。`commands` 不为空时，信任工作区之前先检查 `git status` 与 `git diff`，因为命令可以写文件。
- 读工具以外的其他工具：工具名记进 `unknown_tools`。

runner 不取工作区快照。不发事件的写入，或落在工作区之外的写入，检测不到；被覆盖的未提交文件，runner 无法恢复。receipt 的 `changed_files` 恒为空。

## 环境

子进程拿到父进程的环境，但去掉名字以 `CLAUDE`、`CODEX_` 或 `ANTIGRAVITY_` 开头的变量（不分大小写），并加上 `FABLE_LANE_ACTIVE=1`；在 Windows 上，未设置时还补上 `PYTHONUTF8=1` 与 `PYTHONIOENCODING=utf-8`。`FABLE_LANE_ACTIVE=1` 时，`run-agy.mjs` 与 `dispatch.mjs` 拒绝启动。其他变量，包括机密，对 `agy` 运行的命令仍然可见，与 `codex lane` 相同：绝不要求 Gemini 读取或打印环境变量。

超过 100,000 字节的提示词（Windows 上为 20,000 字节，或经 `.cmd` 包装脚本传入且含 shell 元字符的提示词）经一个临时 UTF-8 文件传入，runner 事后删除它。

## Receipt

runner 打印 receipt，并写入 `.fable-advisor/receipts/<spec_hash>.json`。除公共键（`error_class`、`reason`、`next_action`、`report`、`model`、`effort`、时间戳）之外，它还带 `producer` 与 `lane`（`agy`）、`agy_conversation_id`、`resumed_from`、`commands` 与 `unknown_tools`。完整的运行删除它的 pending spec。

| `error_class` | 处理 |
|---|---|
| `complete` | 读 `report`。 |
| `unexpected_diff` | 同上：告知用户并检查工作区。 |
| `account_blocked` | 停止。不要重试，不要换候选；立即告知用户，并删除 pending spec。 |
| `not_logged_in` | 不要重试；告诉用户登录 `agy`，并删除 pending spec。 |
| `cooldown` | 等冷却结束，或带 `--force` 或 `"force": true` 重新运行。 |
| `spec_invalid` | 按 `reason` 修正 spec。 |
| `empty_report`、`idle_timeout`、`agy_failed`、`agy_unavailable`、`git_status_failed`、`interrupted` | 按 `next_action` 处理。 |

一次已经启动、并以 `complete` 或 `interrupted` 以外任何错误类结束的运行，为该车道开启 300 秒冷却，记录在 `~/.fable-advisor/cooldown/` 下。

## 续接

把 `resume_session_id` 设为 receipt 的 `agy_conversation_id`，在同一个 `--cwd` 里运行。路由档案的 agy 续用窗口（1 小时）从该会话最后一份 receipt 算起；超过窗口时 runner 拒绝运行，除非 `allow_stale_reuse_reason` 说明为什么需要旧会话。经 `dispatch.mjs` 时传 `--resume <id>`；场景的 `max_rounds` 限定轮数。

## 请求模板

- **盲双轨方案：** 用户原话、需求、硬约束，以及要读的文件或目录。不放你自己草稿里的任何内容。`plan` 场景要求给出结论、标为 `[checked]` 或 `[inferred]` 的建议、风险、留给用户的决定，以及没查到的内容。
- **界面文案与交互：** 页面服务的人群；它帮他们完成的任务；当前文案与交互流程，原文照录；要评判的内容。采纳每条建议之前，先对照真实行为核验它。
