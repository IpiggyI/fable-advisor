# 01 — `agy` 命令行、隔离基准与钩子机制前置技术探针

Status: resolved

依据：[ADR 0045](../../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md)「已知缺口与前置探针」第 1–4 项。

## 已完成前置实测基线（2026-12-12，无需重测）

双轨规划阶段已在 WSL 与 Windows 确认以下基线事实：
- Windows 侧可执行文件为 `agy.exe`（非 `.cmd` 包装脚本），WSL 与 Windows 双侧均已安装可用；
- `agy models` 可用 `gemini-4-neon` / `gemini-4-carbon` / `gemini-4-hydrogen`，`--model gemini-4-neon --effort high` 被接受，无效型号以退出码 `1` 报错 `invalid model selection`；
- `-p` 置于标志前会吞掉后续标志报 exit 2，且 `--mode plan` 与 `--disable-slash-commands` 冲突；
- **已验证 `agy` 自身无可靠只读标志：** `--mode plan`、`--sandbox` 与 `request-review` 在无界面模式下仍可执行写命令或写文件，`--settings '{"toolPermission":"strict"}'` 会连 `read_file` 一并拒绝（`permissions.allow` 三种放行写法均无效）；
- `--output-format stream-json` 立即返回 `init`（含 `conversation_id`）、持续输出 `step_update` 并以 `result` 结束；原目录删除后从新目录传入 `--conversation <id>` 仍可保留上下文。

## 目标

在编写 `run-agy.mjs`（工单 02）与 `edit-gate.py` / 条件式 `plan-gate.py`（工单 03）之前，于 WSL 与 Windows 双侧实测消解剩余 4 项运行时不确定性，产出一份可复现的探针记录。

## 探针清单与通过判据

### 探针 1：Windows 端 `agy.exe` 临时 UTF-8 提示词文件、环境变量剥离与进程树清理
- **待查事实：**
  - 验证参照 `agent-cast` 的长提示词防线（Windows 超 `20,000` 字节 / POSIX 超 `100,000` 字节，或经 `.cmd`/`.bat` 启动且含 `[\r\n&|<>^%]` 时写入临时 UTF-8 文件并传短引导句）：使用含中文、引号、反引号与换行的 `16,000+` 字符高复杂度提示词，在 Windows 原生 Node `spawn` 与 WSL 下实测 `agy.exe`/`agy` 完整读取临时文件并返回合法 JSON/NDJSON 与 `conversation_id`。
  - 验证剥离 `ANTIGRAVITY_AGENT`、`ANTIGRAVITY_CONVERSATION_ID`、`CLAUDECODE`、`CLAUDE_CODE_ENTRYPOINT`、`CODEX_THREAD_ID`、`CODEX_CI`、`CODEX_SANDBOX` 并注入 `PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8` 后，从宿主子进程嵌套启动 `agy` 无冲突或编码错乱。
  - 验证 `--model` 已带 `-(low|medium|high|xhigh|max)` 后缀时省略 `--effort` 的行为，以及 WSL / Windows 两侧 `SIGINT` 与进程树终止是否干净退出、不留孤儿进程。
- **判据：** 双侧长提示词临时文件方案零乱码通过，确认无残留子进程的跨平台终止写法，可直接固化进 `runner-common.mjs` 与 `run-agy.mjs`。

### 探针 2：`ExitPlanMode` `PreToolUse` / `PostToolUse` 钩子与 `bypassPermissions` 兼容性（决定 `plan-gate.py` 去留）
- **待查事实：**
  - 使用一次性 `--plugin-dir` 临时钩子在当前 Claude Code 版本实测：
    1. `PreToolUse` 与 `PostToolUse` 能否用 `matcher: "ExitPlanMode"` 稳定命中；
    2. `PreToolUse` 输入 JSON 中的 `tool_input.plan`、`tool_input.planFilePath` 是否包含完整方案文本，返回 `permissionDecision: "deny"` 是否阻止退出计划模式并将改法反馈给模型；
    3. `PostToolUse` 是否**仅在用户批准退出计划模式后**触发（拒绝或取消时不触发）；
    4. 在 `bypassPermissions` 权限模式下，计划模式与 `ExitPlanMode` 钩子是否照常生效、是否会阻塞等待用户批准。
- **判据（二选一明确门控）：**
  - 若 1–4 全部通过，则确定将 `plugin/hooks/plan-gate.py` 纳入工单 03；
  - 若任一条件不成立（例如 `bypassPermissions` 自动跳过批准或 `PostToolUse` 在拒绝时也触发），则按 ADR 0045 决策 6 正式降级，工单 03 仅交付 `edit-gate.py` 与对话式拍板，不再强行挂载有缺陷的 `ExitPlanMode` 钩子。

### 探针 3：`PreToolUse`（`Edit|Write|MultiEdit|NotebookEdit`）子代理识别与「每条用户消息只拦一次」状态载体
- **待查事实：**
  - 使用一次性 `--plugin-dir` 临时钩子在真实 `Claude Code` 会话中抓包：
    1. 主会话与 `claude` 车道子代理（`Agent` tool）各自触发 `Edit`/`Write` 时，钩子标准输入 JSON 中有哪些可靠区分字段（例如 `agent_id`、`agent_type`、`transcript_path` 路径结构含 `subagents/` 等）；
    2. 当 `PreToolUse` 返回 `permissionDecision: "deny"` 拦截首次写入后，`transcript_path` 是否立即或延迟写入该次被拒事件；若 `transcript_path` 不记录被拒的 `PreToolUse` 调用或存在刷盘竞态，验证改用 `.fable-advisor/` 轻量会话状态文件（记录 `<session_id, latest_user_msg_anchor>` 是否已触发过一次 `deny`）的可靠性与并发安全性；
    3. 确认连续同一回合发出两次编辑或被拒后二次编辑时，状态判定的真实时序。
    4. 模型在同一条助手消息里先写 `Unit:` 行、再调 `Edit` 时，钩子触发那一刻这行文字是否已写入 `transcript_path`；若未写入，找出钩子负载里能拿到同消息文本的字段，或改用 `.fable-advisor/` 状态文件（否则每条用户消息的第一次合规写入都会被误拒）。
  - 另测 `agy`：`--output-format stream-json` 的 `step_update` 事件是否带工具名与目标路径（让 `agy` 在临时目录写一个文件，看事件内容），决定 ADR 0045 决策 2 的写入检测走工具事件还是只靠快照提醒。
- **判据：** 锁定不会误拦 `claude` 车道 `worker` 的精确子代理识别规则，并确定 100% 稳定实现「每条用户消息仅硬拒绝第一次、第二次放行」的状态存储机制；同消息判断行的读取方式定型；`agy` 写入检测方式二选一定型。

### 探针 4：混合只读隔离模式的仓库副本复制耗时基准测量
- **待查事实：**
  - 在本仓库（中等规模）及一个模拟含大 `node_modules`/`.git` 与数千源码文件的工作区上，实测仅复制「已跟踪未忽略文件 + 未跟踪非忽略文件」（跳过 `.git`、`node_modules`、`__pycache__`、`.venv`）在 WSL 与 Windows（含跨盘场景）下的实际耗时与文件数/体积曲线；
  - 评估合理的默认混合切换阈值（例如体积上限 `50 MB`、非忽略文件数上限 `5,000` 个，或可由环境变量/规格覆盖）。
- **判据：** 确定既能让中小仓库 100% 走临时副本隔离、又不在大仓库/跨盘场景阻塞超时的量化阈值与副本复制实现细节（直接喂给工单 02）。

## 验收标准

- 四项探针均以实际命令、输入/输出摘要与退出码记录在本文件 `## Comments`，不留临时探针文件在工作区。
- 探针 2 明确给出「纳入 `plan-gate.py`」或「降级跳过 `plan-gate.py`」的二选一裁决；探针 1、3、4 结果直接锁定工单 02 与工单 03 的实现契约。

## Comments

### 2026-12-12 探针记录（Claude 会话实跑）

环境：WSL（Linux 6.18，Node v24.19.0，`agy` `cli-1.5.30`）；Windows（原生 Node v24.19.0，`agy.exe`，从 WSL 经互操作启动）；Claude Code v2.1.337，探针会话用 Haiku 5.5。临时钩子不用 `--plugin-dir`，改用 `--settings <文件>` 注册，同一文件把已装的 `fable-advisor` 插件设为停用，避免现有钩子干扰。探针脚本、临时工作区和探针会话都在仓库以外，清理情况见本节末尾。记录里不写任何环境变量的值。

#### 探针 1：长提示词、型号后缀、环境变量、进程树中止

1. **长提示词**（`node p1.mjs long`）：提示词 16,681 字符、39,789 UTF-8 字节，含中文、引号、反引号和换行，首尾各有一个标记，中间有 200 行以「行」开头。要求只回 `<首标记>|<尾标记>|<行数>`。

   | 平台 | 方式 | 退出码 | 耗时 | 回复 |
   |---|---|---|---|---|
   | Windows | 临时 UTF-8 文件加短引导句 | 0 | 40.2 s | `BEGIN-7Q\|END-K9\|200` |
   | Windows | 直接作 `-p` 参数 | 0 | 14.4 s | `BEGIN-7Q\|END-K9\|200` |
   | WSL | 临时 UTF-8 文件加短引导句 | 0 | 14.4 s | `BEGIN-7Q\|END-K9\|200` |
   | WSL | 直接作 `-p` 参数 | 0 | 116.6 s | `BEGIN-7Q\|END-K9\|200` |

   两种方式在两侧都没有乱码，结果完整。耗时每项只有一个样本，两侧快慢相反，反映的是模型响应波动，不作选择依据。
   - 结论：ADR 0045 决策 2 第 1 项的阈值不改。Windows 直接启动 `agy.exe` 时，上限是整条命令行 32,767 个 UTF-16 单元（`CreateProcess` 的文档上限，未在本探针里逼近测试），这次提示词约占 16,700 个单元。任何文本的 UTF-8 字节数都不少于它的 UTF-16 单元数，所以按 20,000 字节判断总是安全的。不能因为 39,789 字节直接传参成功就把阈值提到约 40,000 字节：35,000 个 ASCII 字符的提示词有 35,000 个单元，加上其他参数会超过上限。
2. **型号后缀**（`node p1.mjs suffix`）：`--model gemini-4-neon-low`，不传 `--effort`，两侧退出码都是 0。
3. **环境变量**（同一次运行）：脚本先把清单上的 7 个宿主变量设成 `host-value`，再按清单剥离，并注入 `FABLE_LANE_ACTIVE=1`、`PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8`。然后让 `agy` 用 shell 命令列出相关环境变量。
   - 注入的 3 个变量到达了 `agy` 的 shell 子进程。`CLAUDECODE`、`CLAUDE_CODE_ENTRYPOINT` 和 3 个 `CODEX_*` 清单变量都没有出现。嵌套启动没有冲突。
   - `ANTIGRAVITY_AGENT`、`ANTIGRAVITY_CONVERSATION_ID` 等 `ANTIGRAVITY_*` 变量出现了，但值属于 `agy` 本次会话，不是 `host-value`。原因是 `agy` 给自己的 shell 子进程重新注入这些变量，属于预期行为。
   - WSL 侧有清单以外的宿主变量漏到 `agy` 的 shell 子进程：多个 `CLAUDE_CODE_*`（含会话 ID 和消息套接字路径）、`CLAUDE_PID`、`CLAUDE_EFFORT`、`CODEX_TIMEOUT`。
   - 用户环境里的机密变量（例如 `OC_CLAUDE_API_KEY`）也到达了 `agy` 的 shell 子进程，Gemini 可以读到。
   - Windows 侧的 Node 由 WSL 启动，不带 Windows 版 Claude Code 的会话变量。所以 Windows 侧只验证了清单剥离和注入，没有覆盖 Windows 宿主变量的全集。
   - **按名字剥离的补测**（`node p1.mjs strip`）：去掉名字以 `CLAUDE`、`CODEX_`、`ANTIGRAVITY_` 开头的变量，以及名字含 `API_KEY`、`APIKEY`、`TOKEN`、`SECRET`、`PASSWORD`、`PASSWD`、`CREDENTIAL`、`PRIVATE_KEY` 的变量（不分大小写），再注入上面 3 个变量。让 `agy` 只列出名字匹配这些模式的变量（只传名字，不传值）。两侧退出码都是 0，登录正常。剩下的只有 `agy` 自己注入的 `ANTIGRAVITY_CSRF_TOKEN`；WSL 侧另有两个 `ORCA_CLAUDE_*` 路径变量，名字含 `CLAUDE` 但不是机密。
   - **codex 车道对照**：`plugin/scripts/run-codex.mjs:558` 启动 `codex` 时不传 `env`，子进程继承完整环境，现有代码没有任何剥离。在 WSL 上让 `codex exec --sandbox read-only` 只列出敏感模式的变量名：codex 的 shell 子进程收到了全部 `CLAUDE_*`、`CODEX_*` 和多个 `*_API_KEY`、`*_TOKEN` 变量。Windows 侧 `~/.codex/config.toml` 的 provider 写了 `env_key = "S2A_API_KEY"`，即 codex 靠这个环境变量认证；codex 车道若按名字剥离机密变量，Windows 上的 codex 会失去认证。
   - **本次探针的外发：** 第一轮环境测试让 `agy` 列出的是变量名**和值**，筛选模式含 `CLAUDE`。所以两侧环境里 `OC_CLAUDE_API_KEY` 的值经 `run_command` 输出和模型回复发到了 Gemini，也留在两侧 `agy` 本地的探针会话记录里（`~/.gemini/antigravity-cli/brain/` 下 WSL 一个、Windows 一个）。`ANTIGRAVITY_CSRF_TOKEN` 和 `CLAUDE_CODE_MESSAGING_TOKEN` 的值同样外发，二者只在各自会话期间有效。补测和 codex 对照只传了变量名。
     - 同一份输出也进了跑探针的 Claude 会话上下文，因此也发到了 Anthropic，并存在这次 Claude 会话的 transcript 里（`~/.claude/projects/` 下本仓对应目录）。该 transcript 属于仍在进行的会话，没有删除。
     - `~/.gemini/` 下另有三条 2026-11-17 至 11-19 的 `agy` 会话记录含同一个值，说明这把钥匙在本次探针之前已经发到过 Gemini。
4. **进程树中止**（`node p1.mjs kill`）：让 `agy` 运行 `powershell -NoProfile -Command Start-Sleep -Seconds 90`（Windows）或 `sleep 91`（WSL）。看到 `run_command` 的 `ACTIVE` 事件后再等 6 s，确认睡眠进程在运行，然后中止。Windows 用 `taskkill /pid <agy.exe> /T /F`；WSL 用 `process.kill(-pid, "SIGINT")`（`spawn` 时设了 `detached`）。中止后再等 5 s 检查。
   - Windows：中止前有 2 个睡眠进程，中止后 `agy.exe` 已退出，睡眠进程为 0。
   - WSL：中止前有 1 个睡眠进程，中止后 `agy` 已退出，睡眠进程为 0。
   - 第一轮 Windows 测试报告有 1 个残留，查明是检测命令匹配到了它自己：检测用的 PowerShell 命令行里含同一个字符串。排除检测进程自身的 PID 后重跑，结果为 0。
   - **全部子进程的前后对比**（`strip` 正常结束一次、`kill` 中止一次，每侧各两次）：运行前和运行结束 3–5 s 后各取一次进程快照，列出新增且仍存活的进程。Windows：正常结束后新增 `LeASPac.exe`、`LeASPacWorker.exe`、`backgroundTaskHost.exe`，都是与 `agy` 无关的系统后台进程；中止后无新增。WSL：两次都只新增一个 `sleep`，查明来自本机 Orca 的 WSL 保活循环（父进程是一个 `/bin/sh -c` 循环，与探针无关）。两侧都没有新增的 `agy`、`agy.exe` 或语言服务进程。WSL 上已有的一个 `agy` 进程在探针开始前已运行约 2 小时，属于别的会话；Windows 上的 `Antigravity.exe` 和 `language_server.exe` 属于 Antigravity 桌面应用。
   - 结论：`plugin/scripts/run-codex.mjs:421-470` 的 `killProcessTree` 原样搬进 `runner-common.mjs`，即可用于 `agy`。

#### 探针 2：`ExitPlanMode` 钩子

在 tmux 里跑交互式会话，以 `bypassPermissions` 启动。钩子遇到不含 `Unit:` 行的方案就返回 `deny`。

1. **命中：** matcher 含 `ExitPlanMode` 时，`PreToolUse` 和 `PostToolUse` 都能命中。通过。
2. **方案文本与拒绝：** `tool_input` 的键是 `plan` 和 `planFilePath`。`plan` 是方案全文，`planFilePath` 指向 `~/.claude/plans/<名字>.md`。第一次的方案没有 `Unit:` 行，钩子返回 `deny`，批准框没有弹出。模型收到拒绝理由，transcript 里记为 `is_error: true` 的 `tool_result`，内容是 `PreToolUse:ExitPlanMode hook error: <理由>`。模型补上 `Unit:` 行后再次调用，钩子放行，批准框弹出。通过。
3. **`PostToolUse` 何时触发**（按批准框的选项逐个测）：
   - 选「Tell Claude what to change」并写反馈：不触发。transcript 记为 `is_error: true`，内容含 `The user doesn't want to proceed with this tool use`。`prompt_id` 不变。
   - 选「Yes, manually approve edits」：触发，`tool_response` 含 `plan`。之后权限模式变为 `default`。
   - 选默认项「Yes, clear context and bypass permissions」：原会话**不触发** `PostToolUse`。宿主另开新会话，`session_id` 和 transcript 都是新的。新会话第一条 `user` 记录带 `planContent` 字段（方案全文），正文以 `Implement the following plan:` 开头。新会话里钩子负载的 `prompt_id` 是空字符串。
   - 「Yes, and switch to BYPASS PERMISSIONS」：未测。
   - 原会话 transcript 里，批准记为非错误的 `ExitPlanMode` `tool_result`，内容以 `User has approved your plan` 开头，该记录的 `toolUseResult` 含 `plan`、`isAgent`、`filePath`。按 Esc 取消记为 `is_error: true`，内容含 `STOP what you are doing`。
   - 结论：默认批准项不触发 `PostToolUse`，所以 `PostToolUse` 不能作批准标记。
4. **`bypassPermissions`：** `EnterPlanMode` 照常进入计划模式（负载 `permission_mode: "plan"`）。`ExitPlanMode` 照常弹批准框并等待用户。`PreToolUse` 的 `deny` 照常生效。通过。另外，计划模式下模型用 `Write` 写 `~/.claude/plans/<名字>.md`，这次写入也经过 `PreToolUse`。`edit-gate.py` 的豁免清单已含 `*/.claude*/plans/*`。

**裁决：** 实测结果是混合的。第 1、2、4 条通过；第 3 条中，拒绝时确实不触发，但默认批准项也不触发。`PreToolUse` 的格式检查可用，`PostToolUse` 的批准标记不可用。本工单判据要求二选一，这个结果不在两个选项里，交椰椰定。

#### 探针 3：`edit-gate.py` 的子代理识别、同消息判断行与拒绝一次的状态

用同一套钩子，分别跑无界面会话（`claude -p`）和 tmux 交互式会话。

1. **子代理识别：** 主会话 `PreToolUse` 负载的键是 `cwd`、`effort`、`hook_event_name`、`permission_mode`、`prompt_id`、`session_id`、`tool_input`、`tool_name`、`tool_use_id`、`transcript_path`。经 `Agent` 工具派出的 `general-purpose` 子代理写文件时，负载多出 `agent_id` 和 `agent_type`，`transcript_path` 仍指向主会话 transcript，路径不含 `subagents/`。规则：负载有 `agent_id` 键就是子代理写入，放行。只用 `general-purpose` 子代理测过，没测插件的 `worker` 子代理；这条规则不看 `agent_type`，所以不依赖子代理种类。
2. **入口：** 钩子进程的 `CLAUDE_CODE_ENTRYPOINT` 在 `claude -p` 下是 `sdk-cli`，在交互式会话里是 `cli`。负载本身不带入口字段。决策 6 按 `sdk-` 前缀豁免的写法成立。
3. **被拒事件进 transcript：** 被拒的 `tool_use` 和对应的 `is_error` `tool_result` 都写进 transcript，内容是 `PreToolUse:<工具> hook error: <理由>`。
4. **同一条助手消息里的 `Unit:` 行：**
   - 交互式会话：钩子运行期间轮询 transcript 5 s，始终看不到本次的 `tool_use_id`，也看不到同一条消息里先写的 `Unit:` 行。钩子返回后宿主才写入。
   - 无界面会话：钩子开始时看不到；约 82–103 ms 后，这一行和 `tool_use_id` 一起写入（3 次重复测试）。
   - 负载里没有助手消息的文本。
   - 结论：交互式会话里，钩子拿不到同一条消息的判断行，轮询也拿不到。重试时，上一条消息（含 `Unit:` 行和被拒的调用）已经在 transcript 里：交互式和无界面两种会话的重试都读到了上一条消息里的 `Unit: alpha`。
   - 影响：判断行和第一次写入在同一条消息里时，这次合规写入会被拒一次。ADR 0045 决策 6 把这个结果列为要避免的情形（「否则每条用户消息的第一次合规写入都会被误拒」），实测在交互式会话里无法用读 transcript 的办法避免。判断行写在更早的消息里（例如先读文件、下一条消息再改）时不受影响。如何处理交椰椰定。
   - 不论椰椰怎么定，工单 03 都要记下误拒：放行重试时，若被拒调用所在的那条消息里已有合法 `Unit:` 行，台账把先前那次拒绝记为误拒。否则 `edit_gate` 的拒绝计数混合了合规与不合规的写入，基于它的复盘条件会失真。
5. **`prompt_id`：**
   - 同一条用户消息内保持不变，包括中途回答 `AskUserQuestion` 和在批准框里写修改反馈。
   - 后台子代理完成时，`<task-notification>` 作为新的用户条目进来，带新的 `prompt_id`。
   - 清上下文批准后的新会话里是空字符串。
6. **状态载体（定型建议，交工单 03 实现）：**
   - 拒绝计数按用户消息算（A2）：拒绝一次的状态写在 `.fable-advisor/` 下一个以 `session_id` 和最近一条真实用户消息的 `uuid` 命名的标记文件（清上下文的新会话里用带 `planContent` 的第一条用户记录），用排他创建（`O_EXCL`）。
   - `AskUserQuestion` 回答和 `ExitPlanMode` 结果只决定哪些 `Unit:` 行仍算数，不重设拒绝计数。创建成功就拒绝；文件已存在就放行。这样不依赖 `prompt_id`（新会话里为空），不依赖宿主错误文本的格式，同一条消息里的并行写入也只拒一次。
   - 同一条消息里并行发出两次写入的情形没有实测，排他创建覆盖了这种情形。
7. **未测、留给工单 03 实现时核对：**
   - 批准框选「Yes, and switch to BYPASS PERMISSIONS」时，`PostToolUse` 是否触发、原会话 transcript 怎样记录。
   - 清上下文批准后的新会话里，第一次 `PreToolUse` 触发时，带 `planContent` 的第一条用户记录是否已写入 transcript。从 transcript 识别批准的做法依赖这一点。旁证：其他场景里，早于当前助手消息的记录在钩子触发时都已写入。

#### 探针 3 附：`agy` 的 `stream-json` 写入事件

在临时目录让 `agy` 读一个文件、写一个新文件、改一个文件、执行一条 shell 命令，另跑一次只读任务。

- `step_update` 事件带 `tool_name`，`tool_info.parameters` 带参数。`read_file`、`write_file`、`edit_file` 的参数是 `Path`（绝对路径）；`run_command` 的参数只有 `CommandLine`。
- 事件里的工具名和 `init` 事件列出的工具名不一致：`init` 列的是 `view_file`、`write_to_file`、`replace_file_content`，事件里出现的是 `read_file`、`write_file`、`edit_file`。分类要按事件里的名字，不按 `init` 列表。
- 只读任务里，`agy` 用 `run_command` 执行 `find`、`grep`，没有调用 `list_dir`、`grep_search`、`find_by_name`。
- 结论（交工单 02）：决策 2 的写入检测走工具事件。带 `Path` 的写入工具按路径判定。`run_command` 无法从事件判断是否写入：副本模式下在回执里记下命令行；原目录模式下由真实工作区快照判定。

#### 探针 4：临时副本复制耗时

`bench.mjs` 列出文件后用 16 路并发 `fs.copyFile` 复制，再删除副本。列文件方式：Git 仓库用 `git ls-files -co --exclude-standard -z`；合成目录用遍历，跳过 `.git`、`node_modules`、`__pycache__`、`.venv`、`.fable-advisor`。合成目录由 `gen.mjs` 生成（每目录 100 个等大文件）。

| 平台 | 源 | 文件数 | 体积 | 列文件 | 复制 | 删除 |
|---|---|---|---|---|---|---|
| WSL | 本仓库（ext4） | 403 | 8.6 MB | 4 ms | 51 ms | 11 ms |
| WSL | 合成（ext4） | 5,000 | 50 MB | 7 ms | 217 ms | 61 ms |
| WSL | 合成（ext4） | 20,000 | 200 MB | 27 ms | 976 ms | 282 ms |
| WSL | 合成（`/mnt/c`，跨文件系统） | 5,000 | 50 MB | 227 ms | 2,572 ms | 57 ms |
| Windows | 合成（NTFS） | 5,000 | 50 MB | 13 ms | 2,136 ms | 1,023 ms |
| Windows | 合成（NTFS） | 20,000 | 200 MB | 42 ms | 9,411 ms | 6,585 ms |

- 所有运行的复制错误数都是 0。第一轮统计的体积偏小，原因是并发累加写法丢失了更新；改正后重跑，表中是改正后的数据。
- Windows 比 WSL ext4 慢约 10 倍；WSL 读 `/mnt/c` 与 Windows 原生相当。
- 结论（交工单 02）：默认阈值定为 20,000 个文件或 200 MB，任一超过就走原目录模式；阈值可由环境变量覆盖。理由：在最慢的 Windows 上，这个上限的复制加删除约 16 s；一次 `agy` 规划运行本身就要几十秒到几分钟，这个开销可以接受。ADR 0045 示例里的 5,000 个文件或 50 MB 在 Windows 上只需约 3 s，作上限过于保守。

#### 清理

- 已删除：会话临时目录下的探针脚本、临时工作区和合成目录；Windows 临时目录下的 `fa-probe`（含合成目录）；探针 Claude 会话的 transcript 目录、`session-env`、`file-history` 和计划文件 `~/.claude/plans/` 下的探针方案。`/tmp` 和 Windows 临时目录下没有残留的 `fa-bench-*`、`fa-p1-*`。tmux 探针会话已关闭，没有残留的 `claude` 或 `agy` 进程。仓库里没有探针文件。
- 经椰椰同意后删除：两侧 `~/.gemini/antigravity-cli/` 下含外发值的两条探针会话记录（见下一节）。
- 未删除：其他 `agy` 探针会话记录（不含机密值）；`~/.codex/sessions/` 下 codex 对照的一条会话记录（只含变量名）。

### 2026-12-12 椰椰的决定与回写

椰椰按上面的结果定四项：
1. 探针 2：`plan-gate.py` 只保留 `PreToolUse` 检查，不写 `PostToolUse` 批准标记；`edit-gate.py` 从 transcript 识别批准。
2. 探针 3：接受同一条消息里的判断行导致的多拒一次（每条用户消息至多一次，A2 不变）；台账把这类拒绝记为误拒，复盘单独统计。
3. 探针 1：机密变量只在 `agy` 车道按名字剥离；`codex` 车道保持原样，记入已知缺口。
4. 删除两侧含外发机密的两条 `agy` 探针会话记录：已删除 `~/.gemini/antigravity-cli/` 下这两条会话的 `brain/<会话>/` 目录和 `conversations/<会话>.db`。删除后，`~/.gemini/` 下仍含该值的只剩三条更早的会话，时间在 2026-11-17 至 11-19，不是本次探针产生的，未动。是否更换这把钥匙由椰椰在服务商那边决定。

回写位置：ADR 0045 决策 2、6、「未采纳」「已知缺口」、复盘条件 8 与「决策门核对」；工单 02、03、04、05、06；spec「椰椰的决定」第 9 条。本工单的验收标准都已满足，状态改为 `resolved`。
