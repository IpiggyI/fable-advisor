# codex runner

第一次运行 runner 之前阅读本文。主代理通过确定性 runner 驱动 codex CLI，runner 需要 codex CLI 与 Node。runner 默认服务 `worker` 角色，并在 report mode 下服务 `advisor` 角色（见「报告模式」）。

## 0. 前言

runner 把其 `mode` 所点名的前言（`implement` 用 `lane-preamble.md`，`report` 用 `lane-preamble-report.md`）前置到车道提示，排在五个部分之前；前言缺失会使它在拉起任何东西之前以非零退出。

## 1. 撰写 spec

在 `implement` 模式下，runner 在车道运行前和核验跑完后，对 `files` 里的每个路径算 SHA-256 摘要，据此检测车道的变更；目录递归展开，跳过 `.git` 与 `.fable-advisor`，不存在的文件记为已删除。`changed_files` 列出摘要有变化的路径，相对 `--cwd`，用正斜杠；`files` 非空而没有任何变化时报 `no_diff`；路径越出 `--cwd` 或读文件失败时报 `git_status_failed`，`reason` 写明原因。implement 模式不调用 `git status`，所以在 Git 之外也能工作，`dirty_baseline` 记为 `null`。车道写到 `files` 之外的文件不会进入 receipt，所以验收对契约的 Files 运行 `git diff` 与 `git status --porcelain`，不在 Git 里时直接读 Files 里的文件（SKILL.md 第 1 层）。新契约的 Files 有未提交的改动时，先提交那些改动，或改用槽位；返工票续做的是车道自己的改动，不受此限。按 SKILL.md「并行」共用的工作目录同样不必干净。

把五部 spec 写成 JSON，写入目标仓库的 `.fable-advisor/pending/<slug>.json`：

```json
{
  "objective": "…", "files": ["…"], "interfaces": "…", "constraints": "…",
  "verification": ["…shell command…"],
  "role": "worker", "tier": "crux", "basis": {"kind": "difficulty", "ref": "…"},
  "model": "gpt-6.3-astra", "effort": "high", "service_tier": "fast", "idle_timeout_sec": 600
}
```

`objective`、`files`、`interfaces` 与 `constraints` 必填。`role`、`tier` 与 `basis` 是 receipt 原样记下的标签，从不对照路由档案核对：省略 `role` 时，implement 模式取 `worker`，report 模式取 `advisor`；省略 `tier` 时取 `mainstay`；`basis` 在任何档位都可以省略，形状是 `kind` 和 `ref` 两个字符串，种类不设固定清单。两种模式下 `verification` 都可以省略或为空；没有它的 implement 运行不记录验证，`dispatch.mjs` 会写明这次改动没有经 runner 验证。

拒绝只剩三种。`dispatch.mjs` 拒绝在活动车道里发起的派发（`FABLE_LANE_ACTIVE`）；它记下一次 codex 失败之后，冷却期内的 codex 派发也被拒绝，传 `--force` 时放行。runner 拒绝读不懂或无事可做的输入，例如未知键、类型错误的值、缺少 objective、读不了的 spec：这样的 spec 在 CLI 启动之前判为 `spec_invalid`，`reason` 写明改法。其余情况照意思执行，每处调整在标准错误里写一行：

- `files` 或 `verification` 写成一个字符串时，当作只有一项的数组；`interfaces` 或 `constraints` 写成字符串数组时，按行拼接。数字、对象和空项仍是 `spec_invalid`。
- 不在 runner 已知清单里的 `model`、`effort` 或 `service_tier` 原样传给 CLI。清单外的型号没带 `effort` 时不传强度，由 CLI 取自己的默认值；CLI 拒绝某个取值时，receipt 记下车道的失败。

- `model` — `gpt-6.3-astra`（默认）；已知清单里还有较旧的 `gpt-6.2-astra`、`gpt-6.2-sol`、`gpt-6-astra`、`gpt-6.1-sol` 与 `gpt-6.1-terra`。
- `effort` — `model_reasoning_effort`。省略时，runner 为已知型号提交默认值（`gpt-6.3-astra`、`gpt-6.2-astra` 与 `gpt-6-astra` 为 `medium`，其余为 `high`）；一个任务用哪个拨盘，由填充表决定。
- `title` — 可选；CLI 的会话列表在 runner 的 `[车道] ` 标识之后显示的会话名，省略时用 slug（spec 文件的基名）。数字、括号和其他标点、符号都允许。runner 把换行连同两侧的空白合并成一个空格；超过 80 个字符（按 Unicode 码点计）时，取前 79 个字符加 `…`；空白时改用 slug；做了其中任一处理，就在 stderr 写一行说明。runner 不因标题拒绝派发。它的读者是用户。每次派发都写标题：用用户的语言，中文 6 到 14 个字；写明对象和动作，顺序不限；不带文件路径，不带「Independently review」这类英文样板词；例子是「说明书事实与结构复核」「页面补丁移植与适配」「排查侧边栏吸顶失效」。其余信息都写进五个部分。runner 不检查这条写法建议。
- `service_tier` — 省略则用 Codex 自己的默认；`"fast"` 是 Codex 的速度模式：大约快 1.5 倍，ChatGPT credit 消耗大约为 2.5 倍，智力不损失。不适用于 API-key 计费。
- `profile` — 只在用户明确要求使用某个 Codex profile 时填写；新会话与续接会话，runner 都传入 `--profile <name>`。
- `idle_timeout_sec` — 最后一个事件之后的静默截止（默认 600 秒）。被切断的只有静默，而该路径会跳过核验，因此在这里被切断的车道没有核验证据。
- `timeout_sec` — 对 CLI 运行的可选绝对上限，无默认值；它不覆盖核验命令。只在当前请求给出时限时才写；项目记忆或笔记里的取值不算。
- `resume_session_id` — 见「返工票」。
- `mode` — `implement`（默认）或 `report`；见「报告模式」。

## 2. 运行 runner

本技能的基目录是 `<plugin-root>/skills/orchestration`，因此 runner 在上两级：

```bash
node "<plugin-root>/scripts/run-codex.mjs" --spec .fable-advisor/pending/<slug>.json --cwd "$(pwd)"
```

`run-codex.mjs --help` 打印参数说明，以 0 退出，不运行任何 spec。

## 3. 等待 runner

车道完成于 **runner 进程退出**，不是事件流出现 `end` 事件时，也不是一次 sleep 到期时。证据是 pending 文件消失，或 receipt 出现在 `.fable-advisor/receipts/` 下。

runner 工作期间，在 `.fable-advisor/running/<spec_hash>.json` 维护一个运行中标记，里面有它的 `pid` 和 CLI 的 `session_id`；它每 60 秒刷新一次标记，每次同时向 stderr 写一行进度；180 秒未刷新的标记属于已死的 runner。同一份 spec 同一时间最多只有一个 runner。

绝不对 runner 发 SIGKILL：CLI 子进程以 detached 方式运行，会继续改动仓库，且没有 receipt。CLI 车道运行期间不接收消息。要纠偏，用 `kill <pid>`（标记里的 pid）停止它的 runner。CLI 运行期间，runner 停止 CLI，并在七秒之内写下一份 `interrupted` receipt；CLI 已经退出时，runner 先跑完核验命令，再写下核验结果所对应的 receipt。对它的后台任务调用 `TaskStop` 会随后很快强制结束，可能截断 receipt。然后删除旧的 pending spec（如果它还在），用 `resume_session_id` 指向那份 receipt 的 session id，排入修正后的契约。

静默截止只切断静默；不设 `timeout_sec` 时，没有别的东西限制这次运行。长车道在后台运行期间，在做其他工作的间隙，按它最新的一行进度和工作树的改动检查它；长时间没有文件改动本身不算失控。按失控停止一条车道之前，先在 CLI 的会话记录里读它最新的输出，记录取运行中标记的 `session_id` 对应的那一份：`$CODEX_HOME/sessions/<YYYY>/<MM>/<DD>/rollout-<timestamp>-<session id>.jsonl`（`$CODEX_HOME` 默认为 `~/.codex`）。`session_id` 为 `null` 时，不按猜测的记录停止车道。只有那份输出表明车道在原地重复、没有进展时，才停止它。

### 经 Bash 等待

等待方式只有两种，没有第三种：

- 在前台运行 runner，让 Bash 在退出时返回，适合预计远在 Bash `timeout` 之内完成的票据。
- 把 runner 本身作为一次后台 Bash 调用（`run_in_background: true`）运行，然后结束本轮，或继续做互不依赖的工作；它退出时，宿主会唤醒会话。runner 运行期间，收尾提醒不出现。

只有主会话以结束本轮的方式等待。子代理的结束会交还它的报告，所以子代理在前台运行 runner。

不要自己写等待循环（`sleep`、`while`、`until` 或 `pgrep`）。反复读取输出文件不是等待，`TaskOutput` 也不是。

对于并行车道，在同一条消息里把每个 runner 各作为一次后台调用启动，或在同一条消息里前台运行各 runner。

Bash `timeout`（默认 10 分钟，最多 60 分钟）会杀掉前台调用，不留 receipt，并留下一份过期的 pending spec：前台跑长票据时调大它；可能超过 60 分钟的票据放到后台运行，后台调用自身没有截止。

## 4. 裁决 receipt

runner 把 receipt 打印到 stdout，并写入 `.fable-advisor/receipts/<spec_hash>.json`。按它的 `next_action` 行事；`reason` 用一句话给出原因，`complete` 时两者都为 null。除 `error_class` 之外，它还记录 `codex_session_id`、`role`、`tier` 与 `basis` 三个标签、`model_used` 与 `effort`（runner 提交的值，不是观测值：引用时照此说明）、`dirty_baseline`（只用于报告模式，implement 模式恒为 `null`）、`lane_finished_at`（续用窗口的时间来源）、`changed_files`，以及每条核验命令的 `exit_code`、`output_tail` 与 `output_log`（存有完整输出的文件）。一旦 `complete`，runner 删除 pending spec；其他任何错误类下，pending spec 保留。

CLI 退出之后，runner 自己跑契约的 `verification` 列表；那次输出就是这张契约的证据。`complete` receipt 是它自己那张契约的证据，既不是对该契约的验收，也不是对整个任务的验收。

CLI 车道验收 = `error_class: complete`、非空 session id、可对照工作树抽查的核验输出，**并且** diff 通过 [SKILL.md](SKILL.md) 中的分层验收。缺失或非 complete 的 receipt 即未完成。

SessionStart 钩子删除 `.fable-advisor/` 下超过 30 天的 receipt、日志和标记，仍在 pending 的 spec 的 receipt 与核验日志除外；要更久保存某份 receipt，把它另存到别处。把 `.fable-advisor/` 加入目标仓库的 `.gitignore`：receipt 内嵌命令输出。不同的 pending 文件名不是隔离（SKILL.md「并行」）。隔离的契约以 `--cwd` 指向一个槽位运行：槽位是名为 `wt-1`、`wt-2`……的 `git worktree add` 目录，槽位数等于同时运行的写入者数，不按工单号或日期起名。同一任务内，槽位里没有待合入的改动后复用它：先另存它的 receipt 与日志，删除遗留的 pending spec，再 `git reset --hard <基线>` 与 `git clean -fd`（不带 `-x`：被忽略的构建缓存保留）；不删除重建。任务结束时，另存后删除槽位。为隔离而建的每个工作树都用槽位名，包括主代理的试合并。

### 收尾提醒

收尾时，插件的一个钩子（**收尾提醒**）列出 `.fable-advisor/pending/` 下缺少 `complete` receipt、且没有新鲜运行中标记的每份 spec，并给出运行它的命令。同一会话里，同一份 spec 的同一种状态只提醒一次，从不阻止结束。若你放弃或改道一项 pending 任务，删除其 pending 文件并告诉用户；列出的 spec 不是本会话排出的，就原样留着，并告诉用户。receipt 的内容仍由你裁决。

## 返工票

返工票是一份新的五部 pending spec，其 `resume_session_id` 是被返工那次运行的 `codex_session_id`；排入它时，删除被返工那次运行的 pending spec。runner 续接那个会话，因此车道保留它的上下文，receipt 记录 `resumed_from`。返工票的形态与归因按 SKILL.md「返工票」与「升级」；升档开启新会话，所以接管 spec 省略 `resume_session_id`。返工在原来的工作树里续做；原工作树已删除、又没有其他写入者时，作为短小修补在主工作目录里做。

runner 不检查续用窗口（路由档案的「会话续用窗口」）；按 SKILL.md「会话续用」，这由主代理判断，从该会话各份 receipt 中最晚的 `lane_finished_at` 算起。

## 报告模式

`mode: "report"` 把 `advisor` 角色派到 GPT 家族，且不期望 diff；`role` 默认取 `advisor`，写了其他角色就原样记下。CLI 以只读工具集和报告前言运行；`files` 是读取范围，`verification` 可为空。receipt 增加 `mode` 与 `report`，后者是车道的答案。报告模式的运行弄脏了原本干净的树（`unexpected_diff`）或返回空答案（`empty_report`）时，绝不是 `complete`。pending spec、收尾提醒、等待和 `resume_session_id` 与 implement 模式相同。

## agy runner

`run-agy.mjs` 经 `agy` 在 `--cwd` 工作区里以只读的 `advisor` 报告模式运行 Gemini，并从它的工具事件检测写入。它经 `runner-common.mjs` 与本 runner 共用 spec 检查、运行中标记与失败冷却。第一次运行它之前，先读 [agy-lane.md](agy-lane.md)。

## 可用性检查

切勿预先探测 CLI 的认证状态：CLI 可能只在真正运行时刷新登录，且用户侧的提供商配置可以绕过认证。预检最多可检查安装（`which codex`）；可用性由 receipt 决定，`codex_unavailable` 触发 SKILL.md「改道」。
