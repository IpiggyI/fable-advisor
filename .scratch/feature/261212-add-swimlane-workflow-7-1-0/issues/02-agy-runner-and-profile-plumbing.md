# 02 — 新增只读 `agy` 运行器与路由/门禁车道扩展

Status: resolved

依据：[ADR 0045](../../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 2、3、4、5、8、12；前置依赖：[工单 01](01-agy-cli-and-pretooluse-probes.md) 探针 1、探针 3 的 `agy` `stream-json` 事件一项与探针 4（2026-12-12 已完成，下文各处已按探针结论定稿，命令与数据见工单 01 Comments）。

## Objective

实现只读 `agy` 车道运行器 `plugin/scripts/run-agy.mjs`（含「默认临时副本 + 超阈值大仓库原目录降级并开跑前备份」混合只读隔离、工具事件写入检测与真实工作区快照）、共用内核 `plugin/scripts/runner-common.mjs`（从 `run-codex.mjs` 原样搬出共用能力，`run-codex.mjs` 行为不变）以及统一单命令快捷派发入口 `plugin/scripts/dispatch.mjs`，将 `gemini-4-neon`（含 `Price` 排序与末位 `advisor` 排布）纳入 `routing-profile.md`（与孪生），并同步扩展 `routing-profile.mjs`、`route-gate.py`、`receipt-gate.py` 与 `hooks.json`。

## Files

- 新增：`plugin/scripts/run-agy.mjs`、`plugin/scripts/runner-common.mjs`、`plugin/scripts/dispatch.mjs`
- 重构共用：`plugin/scripts/run-codex.mjs`（切向 `runner-common.mjs`，原样搬移；第 1243–1246 行报告模式脏基线跳过逻辑保持不变；既有 CLI、行为、错误类与回执不变）
- 修改：`plugin/scripts/routing-profile.mjs`
- 修改：`plugin/hooks/route-gate.py`、`plugin/hooks/receipt-gate.py`、`plugin/hooks/hooks.json`（其中 `hooks.json` 与工单 03 错开编辑或协同合入）
- 修改：`plugin/skills/orchestration/routing-profile.md` 及孪生 `docs/zh/skills/orchestration/routing-profile.md`
- 测试：新增 `tests/test_agy_runner.py`、`tests/test_dispatch.py`，更新 `tests/test_routing_profile_parity.py`、`tests/test_route_gate.py`、`tests/test_receipt_gate.py`、`tests/test_telemetry.py`（如压缩文案后仍超 `5,200`，按需先走决策门）

## 详细要求

### 1. 共用内核 `plugin/scripts/runner-common.mjs` 与 `plugin/scripts/run-agy.mjs`
- **共用内核（`runner-common.mjs`，`run-codex.mjs` 与 `run-agy.mjs` 共用，借鉴自 `agent-cast` 的代码/提示片段在文件头注明出处与 MIT 许可）：**
  - 规格哈希、运行标记（60 秒心跳、`MARKER_STALE_MS = 180_000`、`FABLE_BATCH_PID` 交接边界）、台账追加与路由/续用时间窗校验；
  - **中止：** `run-codex.mjs:421-470` 的 `killProcessTree` 原样搬入（Windows `taskkill /pid <pid> /T /F`；POSIX 对进程组发 `SIGINT`，超时再发 `SIGKILL`，`spawn` 时设 `detached`）。工单 01 探针 1 实测：`agy` 运行 shell 命令时中止，两侧 CLI 与 shell 子进程都退出，无新增残留进程；
  - **子进程环境净化与防递归（只由 `run-agy.mjs` 使用，ADR 0045 决策 2 第 3 项）：** 启动 `agy` 前按名字剥离两类变量，不分大小写：名字以 `CLAUDE`、`CODEX_`、`ANTIGRAVITY_` 开头的；名字含 `API_KEY`、`APIKEY`、`TOKEN`、`SECRET`、`PASSWORD`、`PASSWD`、`CREDENTIAL`、`PRIVATE_KEY` 的。然后注入 `FABLE_LANE_ACTIVE=1`（runner 入口检测到 `FABLE_LANE_ACTIVE=1` 时拒跑以防递归嵌套），Windows 下默认补齐 `PYTHONUTF8=1` 与 `PYTHONIOENCODING=utf-8`。工单 01 探针 1 实测按这套规则剥离后 `agy` 两侧照常登录运行。`run-codex.mjs` 的子进程环境保持原样（现为继承完整环境），因为 Windows 侧 `codex` 靠配置里 `env_key` 指定的环境变量认证；因此 `codex` 子进程也拿不到 `FABLE_LANE_ACTIVE=1`，这一缺口记在 ADR 0045「已知缺口」第 5 项；
  - **长提示词与 Windows `.cmd`/`.bat` 截断防线：** Windows 上超 `20,000` 字节（POSIX `100,000` 字节）或经 `.cmd`/`.bat` 启动且含 `[\r\n&|<>^%]` 时写临时 UTF-8 文件并传短引导句，运行结束后清理。阈值按字节判断，不改：Windows 命令行上限按 UTF-16 单元计，字节数总不少于单元数。工单 01 探针 1 实测 `39,789` 字节的中文提示词经两种方式在两侧都零乱码；
  - **搬移顺序：** 先把共用能力原样搬入 `runner-common.mjs`，`tests/test_runner_contract.py`、`tests/test_runner_lifecycle.py` 与两份 Windows 生命周期测试全部通过，再写 `run-agy.mjs`。测试只允许在 `tests/test_runner_contract.py` 的 `copy_runner` 与 `tests/test_runner_lifecycle_windows.cjs` 搭临时插件目录处各加一行复制 `runner-common.mjs`，任何断言不改（2026-12-12 椰椰确认，原因见 ADR 0045 决策 2）；
  - **失败冷却（`~/.fable-advisor/cooldown/`，每次失败一个记录文件，读取取最新，不用锁；2026-12-12 改，见 ADR 0045 决策 2 第 5 项）：** 记录各外部车道最近失败时间戳，默认 `300` 秒冷却期内阻止自动连环重试（支持 `--force` 或 spec `force: true` 覆盖）；
  - **审查自动附 diff（含新建未跟踪文件）：** 当审查场景或 `--diff` 未自带 diff 且存在工作区未提交改动时，自动导出 `git diff HEAD` 加未跟踪新建文件 diff（`≤ 60KB` 内联，超出写入临时 `.diff` 文件供审查者读取并由 finally 清理）。
- **`run-agy.mjs` 混合只读隔离（A1）与 CLI 调用：**
  - **混合只读隔离：**
    1. 启动前统计当前工作区待参与文件总体积与文件数（仅计已跟踪及未忽略未跟踪文件，排除 `.git`、`node_modules`、`__pycache__`、`.venv` 等忽略目录）；
    2. **未超阈值（默认 `20,000` 个文件或 `200 MB`，任一超过即降级；可由环境变量覆盖，变量名写进 `agy-lane.md`）时走临时副本隔离：** Git 仓库用 `git ls-files -co --exclude-standard -z` 列文件，非 Git 目录遍历；工单 01 探针 4 实测 Windows 上 `20,000` 个文件、`200 MB` 的复制加删除约 `16 s`，本仓 `403` 个文件约 `55 ms`。 将上述文件复制到临时目录，让 `agy` 在副本路径下运行；提示词写明临时工作区路径；报告返回后把文本中的临时副本路径还原为仓库相对路径，并在 `finally` 中删除临时副本；若传 `resume_session_id`（`--conversation` 续用），每轮新建副本并在提示词中交代新副本路径；
    3. **超出阈值时降级为原目录执行：** 在真实工作区配合只读前言约束（`access_policy`）执行，并在回执记录 `isolation_mode: "inplace_threshold"`（相对 `"temp_copy"`）；开跑前把已修改与未跟踪（非忽略）文件复制到临时备份目录，判 `unexpected_diff` 时保留备份并在回执写 `backup_dir`，正常完成时删除；
    4. **工具事件写入检测（工单 01 探针 3 定稿）：** 读 `step_update` 事件的 `tool_name` 与 `tool_info.parameters`，按事件里的工具名分类，不按 `init` 事件列出的工具名（二者不一致：`init` 列 `view_file`、`write_to_file`、`replace_file_content`，事件里是 `read_file`、`write_file`、`edit_file`）。
       - 带 `Path` 参数（绝对路径）的写入工具，实测为 `write_file`、`edit_file`：目标在临时副本以外，或原目录模式下有任何写入，判 `error_class: "unexpected_diff"`；只写在副本里的，回执列出路径。
       - `run_command` 只带 `CommandLine`：副本模式下回执记下命令行；原目录模式下由第 5 项快照判定。
       - 事件里出现既非已知读取工具、也非上述写入工具的名字时，回执列出工具名作记录。
    5. **真实工作区快照（只用于 `agy`）：** 两种模式都在开工前与完工后取快照。Git 仓库用 `git --no-optional-locks -C <cwd> -c core.quotePath=false status --porcelain -uall -z` + `rev-parse HEAD`，并对每项已修改与未跟踪（非忽略）文件计算 SHA-256 内容哈希；非 Git 目录遍历文件计算 `size`、`mtime_ns` 与内容哈希（跳过 `.git`、`node_modules`、`__pycache__`、`.venv` 等）；开工时工作区不净也照常比对；排除 `.fable-advisor/`。副本模式下有变化只在回执 `real_tree_changed` 列出路径，不判失败（主代理、椰椰或其他会话可能同时在写）；原目录模式下有变化判 `unexpected_diff`。
  - **CLI 入口与参数：** `node "<plugin-root>/scripts/run-agy.mjs" --spec .fable-advisor/pending/<slug>.json [--cwd <repo>] [--force]`。
    - 因为已实测 `--mode plan` 与 `--sandbox` 均不阻止写入，CLI 参数**不依赖** `--mode plan` 或 `--sandbox` 作只读承诺，固定传 `--model <id>`、`[--effort <effort>]`（若型号名已含 `-(low|medium|high|xhigh|max)` 则省略 `--effort`）、`--output-format stream-json`、`--print-timeout <sec>`，不传 `--dangerously-skip-permissions` 与 `--disable-slash-commands`，提示词 `-p` 置末或使用 `-p=<text>`。
  - **Spec 校验与风控/登录错误处理：**
    - 仅接受 `role: "advisor"`、`mode: "report"` 与 `lane: "agy"`（缺省且 `model` 以 `gemini-` 开头时推断 `"agy"`；其他组合一律启动前报 `spec_invalid`）；
    - 检测输出含 `"violation of Terms"` 或 `"PERMISSION_DENIED"` 时记为不可重试账号风控停用（不重试、不换候选循环，回执写明「不要重试，立即告知用户」）；检测未登录提示时直接提示交椰椰自己登录；报告为空判 `empty_report`。
  - **流式进度、心跳、回执与续用：**
    - 解析 `stream-json`：`init` 捕获 `conversation_id` 即时写 `.fable-advisor/running/<spec_hash>.json`，`step_update` 刷新活动与空闲超时计时，`result` 提取报告正文；
    - 每 60 秒刷新标记并写 stderr 进度；`complete` 写回执并删除 `pending/<slug>.json`；
    - 按 `routing-profile.md` `- agy lane: 1 hour` 校验 `resume_session_id` 窗口并映射 `agy --conversation <id>`；写入 `runner_receipt`（`lane: "agy"`、`producer: "agy"`、`lane_session_id`）。

### 2. 统一单命令快捷派发入口 `plugin/scripts/dispatch.mjs`
- **命令行入口：** `node "<plugin-root>/scripts/dispatch.mjs" --scene <plan|check|ui-copy|work|review> --cwd <repo> --objective <text|--objective-file path> [--slug <name>] [--files a,b] [--interfaces ...] [--constraints ...] [--verification cmd1,cmd2] [--diff <base|HEAD>] [--resume <session_id>] [--tier <tier>] [--model <id>] [--effort <effort>] [--basis-kind <kind>] [--basis-ref <ref>] [--force]`。
- **职责：**
  1. 解析并校验场景文件 `plugin/skills/orchestration/scenes/<scene>.md` 元数据与正文前言；
  2. 未显式指定 `--tier`/`--model`/`--effort` 时，从 `routing-profile.md` 选取该场景默认拨盘；
  3. 自动拼装标准五部 JSON 契约写入 `.fable-advisor/pending/<slug>.json`（`review`/`check` 场景在 `--diff` 或 `auto_diff` 下自动附带未提交 diff 与未跟踪新建文件 diff；`--resume` 超 `max_rounds` 提示交椰椰裁决）；
  4. 调用对应 `run-agy.mjs` 或 `run-codex.mjs`，透传运行进度、打印回执摘要，并在末尾附加 `[Next] <scene.after>` 后置核验指引。
  5. 100% 兼容直接手写 pending JSON 调 `run-codex.mjs`、`run-agy.mjs` 与 `run-batch.mjs`。

### 3. 路由档案与脚本/钩子联动
- **`plugin/skills/orchestration/routing-profile.md`（与 `docs/zh/skills/orchestration/routing-profile.md`）：**
  - 锚点列表新增 `gemini-4-neon`，日期更新为落地日期；
  - 模型定位表新增 `Google` / `Gemini` 行：`flagship` 为 `gemini-4-neon`，擅长点 `planning divergence, UI copy & interaction`；
  - **`Price` 顺序：** 更新价格序列，将 **`gemini-4-neon` 排在最便宜首位（`gpt-6.2-sol` 之前）**；
  - **`advisor` 行与 `Advisor mapping`：** 将 `gemini-4-neon[high]` 置于 `advisor/mainstay` **末位**、将 `gemini-4-neon[xhigh]` 置于 `advisor/crux` **末位**；`Advisor mapping` 明确写清：复杂方案盲双轨与界面文案交互顾问走 `agy`（默认 `gemini-4-neon[high]`，极复杂架构 `gemini-4-neon[xhigh]`），代码验收仍走 `codex`（常规 `gpt-6.2-sol[medium]`，高危 `gpt-6.2-sol[xhigh]`）；
  - `Session reuse windows` 新增 `- agy lane: 1 hour`；
  - **字符预算注意：** 当前实测 `4,992 / 5,200`（余 `208` 字符）。先压缩冗余说明句争取守住 `5,200`；若仍超限，必须先走决策门请椰椰确认后才可调整 `tests/test_context_budget.py` 上限。
- **`plugin/scripts/routing-profile.mjs`：**
  - 新增 `parseAgyReuseWindow(markdown)`（保留 `parseCodexReuseWindow` 兼容导出）；升级 `validateRoute(role, tier, dial, basis, tables, lane = "codex")` 按车道校验家族（`codex` 仅收 `gpt-*`，`agy` 仅收 `gemini-*` 且限 `advisor` 报告模式）。
- **`plugin/hooks/route-gate.py` 与 `plugin/hooks/hooks.json`：**
  - 第 441 行（`route_fix`）改为正向判定 Claude 家族（`haiku-`、`sonnet-`、`opus-`、`fable-`）或排除 `("gpt-", "gemini-")`，防止误推 `gemini-4-neon`；
  - `RUNNER_SCRIPTS` 加入 `"run-agy.mjs"` 与 `"dispatch.mjs"`；`hooks.json` `Bash` `PreToolUse` 快速 `case` 条件改为 `*run-codex.mjs*|*run-agy.mjs*|*dispatch.mjs*|*run-batch.mjs*`。
- **`plugin/hooks/receipt-gate.py`：**
  - `runner_command` 读取 pending spec JSON（异常时回退 `run-codex.mjs`），当 spec 为 `agy` 车道（`lane == "agy"` 或 `model` 以 `"gemini-"` 开头）时输出 `run-agy.mjs` 命令。

## Interfaces & Constraints

- 保持 `run-codex.mjs` 既有 CLI 参数、行为、错误类、回执键、台账结构与子进程环境不变（含第 1243–1246 行报告模式脏基线跳过逻辑）；`run-batch.mjs` 在 7.1.0 保持 `codex`-only。
- `routing-profile.md` 与孪生同步改动，全部 ID 与拨盘符合 `tests/test_shipped_wording.py`；不得破坏 `test_zh_mirror.py`。

## Verification

- 使用伪 `agy` 与伪 `codex` 夹具在 `tests/test_agy_runner.py` 与 `tests/test_dispatch.py` 覆盖：
  - `spec_invalid`、`stream-json` 正常回执、工具事件写入检测（写入工具判 `unexpected_diff`）、`empty_report`、风控停用词与未登录提示硬停、长提示临时 UTF-8 清理、去掉宿主前缀变量（`run-codex.mjs` 环境不变）与 `FABLE_LANE_ACTIVE` 防递归、`run_command` 命令行记录与按事件工具名分类、`300` 秒冷却与 `--force`、`collect_diff` 含未跟踪文件、同一 cwd 的 `--conversation` 续用、`runner_receipt` 台账写入、`dispatch.mjs` 五场景与 `[Next]` 指引（2026-12-12 按工单 07 修订：副本隔离、降级备份、内容哈希快照与机密变量剥离的用例随功能删去）；
- 运行 `tests/test_routing_profile_parity.py`、`tests/test_route_gate.py`、`tests/test_receipt_gate.py`、`tests/test_runner_contract.py`、`tests/test_runner_lifecycle.py`、`tests/test_telemetry.py`、`tests/test_zh_mirror.py`、`tests/test_shipped_wording.py`、`tests/test_context_budget.py`，全部通过；
- 在干净临时仓库、有未提交改动的脏临时仓库及临时非 Git 目录上分别实跑真实 `run-agy.mjs` 验证完整回执与零工作区污染；运行期间另由测试进程写一个跟踪文件，确认副本模式只出提醒、不判失败。（工单 07 精简后改为两侧各跑一次脏仓，在原工作区运行，预期 `complete`，见工单 07。）

## Comments

### 2026-12-12 02a 共用内核搬移：验收通过

- **执行：** codex 车道 `worker`，`gpt-6.2-sol[medium]`（提交值），会话 `01a269ef`，回执 `12b1113f…`，`error_class: complete`，在主工作区运行（工作区原有未提交改动，`dirty_baseline: true`）。
- **改动：** 新增 `plugin/scripts/runner-common.mjs`（485 行）；`plugin/scripts/run-codex.mjs` 从 1,302 行减到 843 行，改为导入共用模块；共用函数的 `diagnostic`、运行器名、`FABLE_BATCH_PID`、心跳间隔与 `forcedCleanup` 改由 `runtime` 对象传入；`tests/test_runner_contract.py` 与 `tests/test_runner_lifecycle_windows.cjs` 各加一行复制 `runner-common.mjs`，断言未改。
- **契约检查（车道跑）：** 11 项全部退出码 0，包括 `test_runner_contract.py` 27/27、`test_runner_lifecycle.py`、`test_telemetry.py`、`test_batch_scheduler.py`。开工前主代理在原代码上跑过这 4 个测试，全部通过。
- **第 1 层（主代理）：** 工作区其余 120 个未提交文件的哈希前后一致；测试改动正好两行；搬走的 486 行里，除参数化改写的 56 行外，其余逐字出现在 `runner-common.mjs`；参数化处核对等价：回执路径的 `receipt.spec_hash`、`receipt.cwd` 与原 `state.specHash`、`state.cwd` 同值，台账 `lane_session_id` 同为 codex 会话编号，`takeBatchPid` 仍在模块加载时读取并删除 `FABLE_BATCH_PID`，测试改写的常量 `SESSION_TIMEOUT_MS` 仍在 `run-codex.mjs`。
- **Windows 原生（主代理跑）：** `test_runner_lifecycle_windows.cjs` 3 项、`test_batch_lifecycle_windows.cjs` 1 项通过。02b 会再改共用内核，这两项在 02b 之后的批次检查里重跑。
- **第 3 层：** codex 报告模式 `advisor`，`gpt-6.2-sol[xhigh]`（`crux`，依据 spec 分工表的高风险文件一句），会话 `01a269f5`，结论 ACCEPT，无阻断项。
- **主代理自修：** `plugin/hooks/receipt-gate.py:22` 注释仍指向 `run-codex.mjs` 里的 `MARKER_STALE_MS`，改为指向 `runner-common.mjs`；`test_receipt_gate.py` 12/12、`test_shipped_wording.py` 60/60 通过。这是契约漏列的关联文件。

### 2026-12-12 02c 路由档案登记 Gemini：验收通过

- **执行：** claude 车道 `worker-h`，`sonnet-5-5[high]`（提交值），在主工作区运行；契约存档 `.fable-advisor/review/02c/contract.md`。
- **改动：** 英文档案、中文孪生按契约第 1–7 条登记 `gemini-4-neon`；`tests/test_routing_profile_parity.py` 只在 advisor 的 `mainstay`、`crux` 两格加 Gemini 拨盘。新增内容让英文档案到 5,619 字符，worker 把三条「每个 Claude 拨盘对应的 agent 文件」清单换成一条命名规则（`<role>-<effort 缩写>` 加拨盘型号的 `model` 别名），并收紧几句措辞，降到 5,137 字符。
- **worker 跑的检查：** `test_routing_profile_parity` 21/21、`test_context_budget` 5/5、`test_shipped_wording` 60/60、`test_zh_mirror` 21/21、`test_route_gate` 48/48；`gemini-4-neon` 出现 5 次；`- agy lane: 1 hour` 行存在。
- **第 1 层（主代理）：** 工作区其余未提交文件哈希前后一致；命名规则对表内每个 Claude 拨盘推出的文件与别名，和旧清单逐对相同，`plugin/agents/` 的 10 个文件也正好是这套命名；中文孪生逐条对应。
- **第 3 层：** codex 报告模式 `advisor`，`gpt-6.2-sol[medium]`，会话 `01a269fb`，回执 `bf260156…`，结论 REWORK，阻断项 1 条：旧文「`advisor-l` 配 `opus` 或 `fable`」一句里「`advisor-l` 配 `opus`」这层信息丢了。
  - **主代理不采纳，理由：** `plugin/agents/advisor-l.md` 只声明 `model: fable`；候选表没有 `opus-5-5[low]`，`plugin/hooks/route-gate.py:556` 拒绝格外拨盘，所以这种组合不可能是合法派发。旧文的「配 `opus` 或 `fable`」是对四个 advisor 文件的总括；新规则对表内每个拨盘都给出确定的文件与别名，没有丢失路由信息。advisor 自己的报告也写了「路由闸门原本就拒绝表外拨盘」。
- **主代理自修（升级梯 R1，措辞出自主代理写的契约第 5 条）：** Advisor mapping 第一条原写「stay on the codex lane」，会被读成 codex 不可用时也不许按车道顺序换到 claude 车道；决定的本意只是不走 agy 车道。英文改为「never use the agy lane, so one code acceptance never goes to both GPT and Gemini」，中文孪生同步。重跑上面五项检查全部通过，英文档案 5,144 字符。

### 2026-12-12 02b 拆为 02b1 与 02b2，接口定稿

- **拆分：** 02b1 是 `run-agy.mjs`、`runner-common.mjs` 增补、`routing-profile.mjs`、`route-gate.py`、`receipt-gate.py`、`hooks.json` 及对应测试；02b2 是 `dispatch.mjs`、审查 diff 收集与 `tests/test_dispatch.py`。理由与顺序见 spec「并发与隔离」；场景文件格式见 ADR 0045 决策 12「场景文件格式」。主代理拟定后咨询宿主 `advisor`，按它的意见补了下面的回执关口与测试项。
- **02b1 契约里定的接口**（契约存档 `.fable-advisor/review/02b1/contract.json`，验收时对照）：
  - `run-agy.mjs` 回执沿用 codex 回执的公共键，另有 `producer: "agy"`、`lane: "agy"`、会话键 `agy_conversation_id`、`isolation_mode`、`backup_dir`、`real_tree_changed`、`copy_writes`、`commands`、`unknown_tools`。
  - 新错误类：`agy_unavailable`、`agy_failed`、`account_blocked`（不可重试）、`not_logged_in`、`cooldown`。
  - `receipt-gate.py`：`account_blocked`、`not_logged_in` 不让主代理重跑，改为告知用户并删 pending spec；`cooldown` 提示等待或 `--force`。
  - 冷却：`~/.fable-advisor/cooldown.json` 按车道键记录（返工 2 改为 `~/.fable-advisor/cooldown/` 目录、无锁，见下文）；`run-agy.mjs` 管 `agy` 键，`dispatch.mjs`（02b2）管 `codex` 键；直接调 `run-codex.mjs` 不受约束，记入 ADR 0045「已知缺口」第 5 项。
  - 防递归：只在 `run-agy.mjs` 与 `dispatch.mjs` 入口检查 `FABLE_LANE_ACTIVE=1`，同样记入已知缺口。
  - 复制阈值环境变量：`FABLE_AGY_COPY_MAX_FILES`、`FABLE_AGY_COPY_MAX_BYTES`（工单 05 写进 `agy-lane.md`）。
  - `not_logged_in` 的匹配文本未经实测：工单 01 没有记录 `agy` 未登录时的输出，匹配文本放在一个具名常量里，见到真实输出后再校准。
- **02b1 之后主代理的批次检查：** Windows 原生 `test_runner_lifecycle_windows.cjs`、`test_batch_lifecycle_windows.cjs` 重跑；真实 `agy` 在干净仓、脏仓、非 Git 目录各实跑一次。实跑前先不启动 `agy`，用本机 shell 环境算出子进程环境，只列保留的变量名、不列值，确认机密类名字都已剥离；实跑提示词不得要求 `agy` 打印或使用环境变量。

### 2026-12-12 02b1 第一轮验收：REWORK

- **执行：** codex 车道 `worker`，`gpt-6.2-sol[medium]`，会话 `01a26a02`，回执 `7eab17d4…`，`complete`；契约 13 项检查全部退出码 0。新增 `run-agy.mjs`（684 行）、`tests/test_agy_runner.py`（13 个用例）；`runner-common.mjs` 新增冷却读写，`recordReceipt` 加可选参数 `includeProducer`，心跳刷新改写成 `refresh` 函数（codex 路径等价，主代理从 codex 会话日志取出两次补丁核对）。
- **第 1 层（主代理）：** 契约外文件哈希不变，`run-codex.mjs` 哈希不变。发现两个阻断项：
  - 账号受限与未登录的匹配作用于 stdout 每一行，含 `step_update` 内容与 `result` 报告，本仓文件与登录页文案都会触发误判。
  - `--print-timeout` 传不带单位的数字，并默认取空闲时限。主代理实测 `agy --print-timeout 600 models` 退出码 2（`missing unit in duration`），`600s` 可用；`agy --help` 写明它是总时长上限、0 为不限。契约里「`--print-timeout <sec>`」的写法是这条缺陷的部分来源。
- **环境预检（WSL，未启动 `agy`）：** 按运行器的剥离规则，本机 shell 122 个变量保留 96 个；已知的三个机密变量都被剥离；保留名里像机密的 `DBUS_SESSION_BUS_ADDRESS`、`ORCA_PANE_KEY`、`POSH_SESSION_ID` 经核对不是凭据；代理变量与 Orca 钩子变量不含嵌入凭据。只看名字与布尔结果，未打印任何值。
- **第 3 层：** codex 报告模式 `advisor`，`gpt-6.2-sol[xhigh]`（`crux`），会话 `01a26a0e`，回执 `209cf087…`，REWORK，7 个阻断项，主代理逐条对照代码核实后全部采纳：原目录模式末次快照失败删备份；检测到的写入被 `interrupted` 掩盖；暂存区变化漏检；回执写失败仍删 pending spec（codex 运行器原有同样行为，只在 `run-agy.mjs` 修）；带 `name` 的派发仍推荐 Gemini 拨盘；嵌套过深的 spec 让回执钩子崩溃；冷却锁残留。
- **返工 1：** 9 条合成一张返工单（`.fable-advisor/review/02b1/rework-1.json`），同一会话 `01a26a02`，8 分钟内续用。

### 2026-12-12 02b1 返工 1 与第二轮验收：剩 1 个阻断项，交椰椰裁决

- **返工 1：** 同一会话 `01a26a02`，回执 `a9e746ae…`，`verification_failed`：唯一失败是 `tests/test_agy_runner.py:239` 的旧断言仍期望 `--print-timeout 600`。worker 按原契约约束第 3 条「已有测试的断言不改」没有改它；那条约束本意只针对 02b1 之前已有的测试，这个文件是本契约新建的，歧义出在契约。主代理按升级梯 R1 把期望值改为 `0s`，删除 pending spec，自跑返工单与原契约的检查全部通过（`test_agy_runner` 21 个用例、`test_receipt_gate` 17/17、`test_route_gate` 51/51、`test_runner_contract` 27/27、`test_runner_lifecycle`、`test_telemetry`、`test_routing_profile_parity` 22/22、`test_batch_scheduler`、`test_shipped_wording` 61/61）。
- **第 1 层（主代理）：** 契约外文件哈希不变；从会话日志取出返工补丁 7–14（存档 `.fable-advisor/review/02b1/rework-1.patches.txt`）逐条核对 9 个缺陷，改法都对；`emitReceipt` 对 codex 的返回值不变，只新增 `emitReceiptWithStatus`。
- **第二轮第 3 层：** 续用验收会话 `01a26a0e`，`gpt-6.2-sol[xhigh]`，回执 `5dd8108c…`，REWORK：前 8 条确认修好；第 9 条仍是阻断项。两个失败的运行器同时清理残留锁时，甲读到旧锁时间后暂停，乙删旧锁并建新锁，甲恢复后删掉乙的新锁，较早的失败记录可能盖掉较新的，冷却提前结束（验收员用内存探针复现提前 55 秒）。现有测试只覆盖顺序场景（`tests/test_agy_runner.py:497`）。
- **按 spec「独立验收」一条，两轮阻断未清零，停下交椰椰裁决。**
- **椰椰裁决（2026-12-12）：** 改成无锁设计再返工。冷却改为 `~/.fable-advisor/cooldown/` 目录，每次失败原子写入一个独立记录文件，读取取该车道最新一条；ADR 0045 决策 2 第 5 项已同步。返工 2 在同一会话 `01a26a02`，是该会话按返工上限的最后一次。

### 2026-12-12 02b1 返工 2（无锁冷却）、Windows 原生测试与主代理修补

- **返工 2：** 同一会话 `01a26a02`（该会话最后一次），回执 `baf1f9f0…`，`complete`，5 项检查全部通过（`test_agy_runner` 24 个用例）。冷却改为 `~/.fable-advisor/cooldown/` 下每次失败一个独立记录文件，临时文件加 `rename` 原子写入，读取取最新 `failed_at`，写入后清理本车道过期记录与过期临时文件；锁相关代码全部删除。主代理对照返工前副本核对差异（存档 `.fable-advisor/review/02b1/rework-2.diff`），范围外文件哈希不变。
- **第三轮第 3 层（只审冷却改动）：** 续用验收会话 `01a26a0e`，回执 `8b8f7a60…`，REWORK，2 个阻断项：远在将来的 `failed_at`（如 `+275760-09-13T00:00:00.000Z`）让冷却结束时间溢出，运行器抛 `RangeError`、写不出回执；并发用例在写入进程退出后才检查，分不出有锁与无锁实现。
- **Windows 原生批次检查（主代理在 `<win-temp>\fa-02b1` 跑）：** 两个生命周期测试、`test_receipt_gate` 通过；`test_agy_runner` 3 个用例不过，都是被强制结束的运行留下临时副本目录（WinError 32）。主代理探针定位原因：测试夹具的 `PATH` 只有伪 `agy` 目录、`os.defpath`（Windows 上是 `.;C:\bin`）、git 与 Python 目录，没有 System32，运行器报 `spawn taskkill ENOENT`，挂起的伪 `agy` 没被杀掉、一直占着副本目录。拉长删除重试的探针无效，在夹具 `PATH` 补上 System32 后 24 个用例通过（3 个按设计跳过），无残留目录。这是测试夹具的缺陷；实际使用时用户的 `PATH` 含 System32。
- **主代理修补（升级梯 R1，worker 会话已达返工上限，上下文在主线程；差异存档 `.fable-advisor/review/02b1/main-agent-repair.diff`）：**
  - `runner-common.mjs` 的记录解析拒绝晚于「现在 + 冷却时长」的 `failed_at`，按格式不对的记录处理：判 `cooldown` 并在 reason 写明文件名，`--force` 可绕过。
  - `tests/test_agy_runner.py`：Windows 上夹具 `PATH` 加 System32；新增两个用例：远在将来的记录判 `cooldown` 且写明原因；崩溃写入方留下的锁文件（含旧的 `cooldown.json.lock`）不阻挡记录。两个用例都先在缺陷状态下确认会失败（去掉日期检查、换回返工 2 之前的有锁实现）。
  - 检查：WSL 上 `test_agy_runner`、`test_runner_contract` 27/27、`test_runner_lifecycle`、`test_shipped_wording` 61/61 通过；Windows 原生 `test_runner_lifecycle_windows`、`test_batch_lifecycle_windows`、`test_agy_runner`（OK，3 个跳过）、`test_receipt_gate` 17/17、`test_route_gate` 51/51、`test_routing_profile_parity` 22/22 通过。
- **建议项（不改）：** `killProcessTree` 按 `PATH` 找 `taskkill`，`PATH` 缺 System32 时杀不掉进程树、临时副本留在临时目录。改成按 `SystemRoot` 定位会改变 `run-codex.mjs` 共用的代码，留待以后。
- **第四轮第 3 层（只审主代理修补）：** 续用 `01a26a0e`，回执 `9ef38188…`，REWORK：日期上限确认修好；仍报 1 个阻断项，称用自定锁名的有锁实现也能通过两个测试。**主代理不采纳：** 实现里没有锁（第 1 层逐行读过返工 2 的差异与现文件）；测试覆盖的是用户可见的行为（崩溃写入方留下的锁不阻挡记录、并发下取最新时间），测试无法证明「任何锁都不存在」，这条属于测试强度的建议项，不是验收标准未达。02b1 至此验收通过。
- **Windows 环境预检（未启动 `agy`）：** 72 个变量保留 66 个；`OC_CLAUDE_API_KEY`、`S2A_API_KEY` 被剥离；保留名里有 `CRS_OAI_KEY`（名字像密钥，未读值），现行规则不匹配以 `_KEY` 结尾的名字。Windows 上的真实 `agy` 运行等椰椰决定规则后再做。
- **椰椰决定（2026-12-12）：** 剥离规则不变，接受 `CRS_OAI_KEY` 这类剩余风险（已记入 ADR 0045「已知缺口」第 5 项），不再逐个预检变量名，直接真实运行。

### 2026-12-12 02b1 真实 agy 运行失败：事件结构与契约不符

- **真实运行（主代理，WSL 与 Windows 各三个临时目录：干净仓、脏仓、非 Git 目录）：** 两侧干净仓都判 `empty_report`，回执没有 `agy_conversation_id`；其余四次被这次失败写下的冷却拦截（`cooldown`，冷却按设计生效）。两侧都没有残留临时副本。
- **原因（主代理抓一次真实输出确认，样本存档 `.fable-advisor/review/02b1/agy-stream-sample.jsonl`）：** 真实事件的类型在顶层键 `event`（不是 `type`）；`step_update` 的字段都嵌在 `step_update` 对象里（`step_type`、`state`、`tool_name`、`tool_info.parameters`，同一工具步骤先 `ACTIVE` 后 `DONE`）；报告在 `result.response`，另有 `result.status`。运行器按猜测的结构解析，一个事件都没认出，写入检测也从未生效；伪 `agy` 用同一猜测结构，所以测试全部通过。
- **归因：** 契约缺口。工单 01 只记录了事件名与 `tool_name`、`tool_info.parameters` 两个字段，没有记录事件外层结构；主代理写 02b1 契约时没有补上。
- **处理：** 原 worker 会话已达返工上限，按修正契约开新 codex 会话（同档同拨盘 `gpt-6.2-sol[medium]`），契约存档 `.fable-advisor/review/02b1/corrected-contract.json`，只改 `run-agy.mjs` 与 `tests/test_agy_runner.py`，伪 `agy` 改为真实结构并内联一份缩短的真实样本做回归用例。完成后两侧重跑真实运行。
- **修正契约结果：** 新 codex 会话 `01a26a36`，回执 `corrected-receipt.json`（存档于 `.fable-advisor/review/02b1/`），`complete`；`run-agy.mjs` 按顶层 `event` 分派，工具信息取自 `step_update` 对象，同一工具步骤按会话编号与 `step_index` 只记一次，报告取 `result.response`，`result.status` 不是 `SUCCESS` 判 `agy_failed`；伪 `agy` 改为真实结构，内联 8 行真实样本，新增 4 个用例（共 30 个）。主代理逐行读过差异；范围外文件哈希不变；WSL 与 Windows 原生 `test_agy_runner` 都通过（Windows 3 个按设计跳过）。
- **真实运行重跑（两侧各三个目录）：** 6 次全部 `complete`，`isolation_mode: temp_copy`；脏仓报告读到未提交的第 4 行，运行中外部写入的 `other.txt` 只进 `real_tree_changed`、不判失败；报告里的副本路径已还原为相对路径；无残留临时副本，pending spec 均已清除。上一次失败运行写下的两条冷却记录（WSL、Windows 家目录各一条）由主代理删除。
- **02b1 验收通过。** 修正契约的改动由主代理读过（作者是 GPT），并有两侧真实运行作证，不再追加第 3 层轮次。

### 2026-12-12 02b2 dispatch.mjs：第一轮验收 REWORK

- **执行：** codex 车道 `worker`，`gpt-6.2-sol[medium]`，会话 `01a26a3b`，`complete`，8 项检查全部通过；新增 `dispatch.mjs`（295 行）、`tests/test_dispatch.py`（15 个用例）；`runner-common.mjs` 只新增 `collectReviewDiff`（差异存档 `.fable-advisor/review/02b2/runner-common.diff`）。
- **第 1 层（主代理）：** 范围外文件哈希不变；轮次计数、codex 冷却拦截与记录、同名不覆盖、防递归、codex spec 不带 `lane` 与 `force`、信号转发与 `[Next]` 行符合契约。Windows 原生 `test_dispatch.py` 15 个用例 3 个失败，都是测试夹具问题：`NODE_OPTIONS` 的 `--require` 路径没加引号；测试用文本模式写文件，换行变成 `\r\n`。`git diff --no-index -- /dev/null` 在 Windows 上可用。
- **第 3 层：** codex 报告模式 `advisor`，`gpt-6.2-sol[medium]`，会话 `01a26a43`，回执 `92e9b6cb…`，REWORK，4 个阻断项。主代理采纳 2 项：同名 spec 已存在时先写了临时 diff 文件；拒绝路径与 `idle_timeout` 冷却分支的测试不够强。不采纳 2 项：
  - `--resume` 指向未知或过期会话时由运行器判 `spec_invalid`：续用窗口由运行器校验，是现有职责划分，`dispatch.mjs` 再查会造成两份规则。
  - 非 UTF-8 字节在 diff 里被替换：spec 是 JSON 文本，内联内容装不下原始字节，契约也没要求按字节保真；记为建议项。
- **返工 1：** 上述 2 项加 Windows 夹具 3 处，同一会话 `01a26a3b`，返工单存档 `.fable-advisor/review/02b2/rework-1.json`。
- **返工 1 结果：** 回执存档 `.fable-advisor/review/02b2/rework-1-receipt.json`，`complete`。`dispatch.mjs` 在读冷却之后、收集 diff 之前检查同名 pending spec（`requireFreePendingPath`），落盘仍用 `wx`；拒绝路径的用例同时核对回执、pending 文件、临时 diff 文件与运行器是否启动，新增同名 spec 与超限 diff 并存的用例；`idle_timeout` 用例检查冷却记录并验证再次派发被拒；Windows 夹具改为给 `--require` 路径加引号、按 LF 写文件。差异存档 `rework-1-dispatch.diff`。第 1 层：主代理逐行读过差异，范围外文件哈希不变；WSL `test_dispatch` 17/17 通过，Windows 原生 17 个用例通过（1 个仅 POSIX 的信号用例按设计跳过）。
- **第二轮第 3 层：** 续用 `01a26a43`，`gpt-6.2-sol[medium]`，回执 `dd9efd30…`，**ACCEPT**：四项都确认修好，未采纳的两项维持关闭。
- **02b2 验收通过。** 建议项（不改）：非 UTF-8 diff 的字节保真。

### 2026-12-12 工单 02 收口

- 「Verification」第 2 项的批次检查（主代理，WSL）：`test_agy_runner` 30/30、`test_dispatch` 17/17、`test_routing_profile_parity` 22/22、`test_route_gate` 51/51、`test_receipt_gate` 17/17、`test_runner_contract` 27/27、`test_runner_lifecycle`、`test_telemetry` 12/12、`test_zh_mirror` 21/21、`test_shipped_wording` 62/62、`test_context_budget` 5/5 全部通过。第 1、3 项分别见 02b1、02b2 记录与真实运行重跑。
- 02a、02c、02b1、02b2 均验收通过，工单状态改为 `resolved`。

### 2026-12-12 椰椰决定精简 `agy` 运行器（转工单 07）

- 椰椰审视 02b1 后选「精简」：去掉环境变量剥离、临时副本隔离与路径还原、超阈值原目录降级与开跑前备份，以及回执键 `isolation_mode`、`backup_dir`、`copy_writes`。改为在原工作区运行，前后快照对比判 `unexpected_diff`。
- 同日新会话开始时椰椰再次收窄：快照与 `real_tree_changed` 也删掉，写入只按工具事件判定；环境变量保留宿主前缀剥离，只删机密变量黑名单。上面「02b1 契约里定的接口」中的回执键与复制阈值环境变量随之失效。
- 实施见 [工单 07](07-simplify-agy-runner.md)。本工单保持 `resolved`。上文 02b1 的验收记录描述的是精简前的实现，保留原样作历史。
- 工单 07 实施时，主代理修订本工单「Verification」里副本与备份的描述，并在这里补一条结果。
