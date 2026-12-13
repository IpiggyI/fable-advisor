# 07 — 精简 `agy` 运行器：去掉副本隔离、降级备份、内容哈希快照与机密变量黑名单

Status: resolved

依据：椰椰 2026-12-12 的两次决定（见本文「决定」一节）；修订 [ADR 0045](../../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 2 的 A1、第 3 项与第 4 项、「未采纳」、「已知缺口」第 4、5 项、复盘条件 4；连带修订 [ADR 0041](../../../../docs/adr/0041-telemetry-and-audit.md)。前置：[工单 02](02-agy-runner-and-profile-plumbing.md) 已验收的 `run-agy.mjs`；[工单 04](04-codex-finding-count-and-audit-prefilter.md) 的修正契约已交付、第 3 层未派。

## 决定（2026-12-12）

- **背景：** 椰椰审视 02b1 的执行过程后指出，环境变量剥离与「临时副本隔离与路径还原、大仓库原目录降级与开跑前备份」都是为极端情况加的。实测依据：
  - 提示词要求「只评估不动手」时，`agy` 零写入。依据是工单 01 的只读探针，以及 02b1 两侧 6 次真实运行（`copy_writes`、`commands` 都为空）。
  - ADR 0045 记的「`--mode plan`、`--sandbox` 挡不住写入」，是在提示词**明确要求** `touch` 时测的。
  - 剥离机密变量的理由是 `agy` 的 shell 能读到机密。但 codex 车道继承完整环境，同样能执行命令，这个风险在 codex 车道早已接受。
- **第一次选择：** 精简（AskUserQuestion 选项「精简 (Recommended)」）。主代理当时咨询过宿主 `advisor`，属「推翻既定方案」。
- **第二次指示（新会话开始时，覆盖本工单原先的范围）：**
  - 内容哈希快照也删掉，连同回执键 `real_tree_changed`。写入只按 `stream-json` 的工具事件判定。
  - 环境变量保留宿主前缀剥离，只删机密变量黑名单。
  - 07 与 04 合并做**一次**第 3 层验收，拨盘 `gpt-6.3-astra[medium]`，只拦真实功能与口径缺陷。
  - 原工单里「只有快照变化时怎么判」的冲突因此不存在，不再核对。
- **决策门：** 新会话开始时主代理就上面的差异咨询了一次宿主 `advisor`，结论是按第二次指示推进；记入 ADR 0045「决策门核对」。

## 范围

**保留：**
- 在原工作区目录运行 `agy`，提示词约束只读（现有 `access_policy`）。
- `stream-json` 工具事件检测（`step_update` 的 `step_type: "tool"`、`tool_name`、`tool_info.parameters`）：
  - `write_file`、`edit_file`：不论目标路径，判 `unexpected_diff`，`reason` 写工具名与目标。只做分类，不中止 `agy`。
  - `run_command`：命令行记入回执 `commands`。
  - 读工具以外的其他工具：记入 `unknown_tools`。
- 防递归：子进程环境里设 `FABLE_LANE_ACTIVE=1`；`run-agy.mjs` 与 `dispatch.mjs` 见到它就拒跑。
- 子进程环境：父进程环境去掉名字以 `CLAUDE`、`CODEX_`、`ANTIGRAVITY_` 开头的变量（不分大小写），另加 `FABLE_LANE_ACTIVE=1`；Windows 下补 `PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8`。
- 账号风控与未登录的硬停：只匹配 stderr、非 JSON 行与 `event: "error"`。
- 冷却（300 秒，无锁独立记录）。
- 长提示词的临时 UTF-8 文件。
- 流式心跳、运行中标记。
- 真实事件结构的解析：顶层 `event`、`step_update`、`result.response`。
- 回执写盘失败时保留 pending spec。
- `--conversation` 续用（同一 cwd，1 小时窗口）。
- `runner_receipt` 台账。

**去掉：**
- 机密变量黑名单（名字含 `API_KEY`、`APIKEY`、`TOKEN`、`SECRET`、`PASSWORD`、`PASSWD`、`CREDENTIAL`、`PRIVATE_KEY`）。
- 临时副本隔离、报告里副本路径还原、续用时传新副本路径。
- 超阈值的原目录降级与开跑前备份，以及 `FABLE_AGY_COPY_MAX_FILES`、`FABLE_AGY_COPY_MAX_BYTES`。
- Git 与非 Git 的内容哈希快照。
- 回执键 `isolation_mode`、`backup_dir`、`copy_writes`、`real_tree_changed`。保留 `commands`、`unknown_tools`；`agy` 回执的 `changed_files` 恒为 `[]`。
- 工单 04 加的台账字段 `isolation_mode`、`real_tree_overlap`，以及 `real_tree_overlap` 在两端写入器 `LIST_FIELDS` 里的项。
- `scripts/audit-telemetry.py` 的 `isolation_mode` 分布与重合路径输出。`agy` 统计只留派发次数、`error_class` 分布与 `unexpected_diff`；0045-4 改为「`lane` 为 `agy` 且 `error_class` 为 `unexpected_diff` 的回执」。

## 契约要点（写进契约，不明显的几条）

- `recordTool` 现在只在副本模式下记 `run_command`（`copy &&` 条件）。删副本逻辑时要连这个条件一起删，并有一个在条件还在时会失败的用例。
- `git_status_failed` 这个错误类保留名字，只剩准备阶段的错误（`realpath`、提示词临时文件、读前言）会落到它；`GUIDANCE` 的说明改成与之相符。
- `unexpected_diff` 的 `next_action` 不再提备份，改为让主代理用 `git status` / `git diff` 检查工作区并告诉用户。
- `renderPrompt` 只写原工作区一句，不写「不再复制」之类的来历（AGENTS.md「Wording of shipped text」）。
- `runner-common.mjs` 的 `recordReceipt` 删掉 `agy` 专属块；`specFiles` 参数若再无调用方使用，连同传参一起删。
- 测试：
  - 删掉被去掉的行为的用例（快照、副本、备份、阈值、索引变化、非 Git 遍历）。只改磁盘不发事件的夹具不再能被检测，不留钉住这个缺口的用例。
  - 写入事件的用例改为原目录语义（`inside` 也判 `unexpected_diff`）；「写入优先于中断」「账号失败保留写入证据」改用事件夹具。
  - 补：`run_command` 进 `commands`；未知工具进 `unknown_tools`；`FOO_API_KEY` 传到子进程；`CLAUDE_*`、小写 `codex_*`、`ANTIGRAVITY_*` 不传；预设的小写 `fable_lane_active=0` 被换成 `FABLE_LANE_ACTIVE=1`；续用在同一 cwd。
  - 保留：Windows 夹具 `PATH` 加 System32、事件解析、硬停的匹配范围、冷却、长提示词临时文件。
  - `test_telemetry.py` 的截断用例改用 `LIST_FIELDS` 里的另一个列表字段代替 `real_tree_overlap`，仍检查多个字段的截断。
- **同类搜索：** `temp_copy|inplace_threshold|isolation_mode|backup_dir|copy_writes|real_tree_overlap|real_tree_changed|FABLE_AGY_COPY|restorePaths|snapshot`，范围 `plugin/`、`scripts/`、`tests/`。每个命中要么改，要么写进契约的 Constraints 并说明理由。

## Files

- 交付物（经 codex `worker`，新开会话，`gpt-6.2-sol[medium]`）：
  - `plugin/scripts/run-agy.mjs`、`plugin/scripts/runner-common.mjs`、`plugin/scripts/telemetry.mjs`、`plugin/hooks/telemetry.py`、`scripts/audit-telemetry.py`
  - `tests/test_agy_runner.py`、`tests/test_telemetry.py`、`tests/test_audit_telemetry.py`
- 协调件（主代理先改，源先于派生）：ADR 0045、ADR 0041、工单 02、04、05、`spec.md`。`review-handoff-agy.md` 是当时的审阅交接记录，保持原样。

## 剩余风险（写进 ADR，告诉椰椰一次，不再问）

- `agy` 经 `run_command` 改文件时，运行器只记下命令行，不判失败；改动要靠主代理事后 `git status` / `git diff` 发现。不发事件的写入同样只能事后发现。
- `agy` 覆盖了未提交的文件时无法恢复。以后想要几乎零成本的恢复点，可以在运行前 `git stash create`。这只作为选项提出，本工单不做。
- `agy` 与 codex 车道一样继承完整环境（宿主前缀除外）；提示词若引导 Gemini 去读环境变量，它能看到变量的值。

## Verification

- 契约内：`node --check` 改过的 `.mjs`；`python3 tests/test_agy_runner.py`、`tests/test_telemetry.py`、`tests/test_audit_telemetry.py`、`tests/test_runner_contract.py`、`tests/test_dispatch.py`、`tests/test_shipped_wording.py`。
- 主代理：
  - Windows 原生跑 `test_agy_runner`、`test_telemetry`、`test_audit_telemetry`、`test_dispatch`。
  - WSL 与 Windows 各跑一次**脏仓**真实 `run-agy.mjs`，预期 `complete`，`commands` 为空。`real-agy.sh` 的 `summarize` 用前去掉已删除的键。
  - 不做新探针，也不做环境变量预检。
- 第 3 层：与工单 04 合并一次，拨盘见「决定」。凡是重新争论上文已接受的剩余风险、或被去掉功能的边角情况的发现，引用 ADR 对应行驳回。只做一轮。

## Comments

### 2026-12-12 交付与第 1 层

- **协调件：** 主代理先改 ADR 0045（决策 2 的 A1、第 3、4 项，「未采纳」，「已知缺口」第 4、5 项，复盘条件 4，「决策门核对」，Status）、ADR 0041（截断列表、`runner_receipt` 一行、0045-4、「另外输出」）、工单 02、04、05 与 `spec.md`。`review-handoff-agy.md` 是当时的审阅交接记录，保持原样。
- **执行：** codex 车道 `worker`，`gpt-6.2-sol[medium]`，新会话 `01a26abd`，`complete`，契约 9 项检查全部通过（`test_agy_runner` 23、`test_telemetry` 18、`test_audit_telemetry` 16、`test_runner_contract` 27/27、`test_dispatch` 17、`test_shipped_wording` 64/64）。worker 报告另做了五项反向检查（命令、未知工具、`FOO_API_KEY`、小写防递归标记、旧回执键），各在旧行为下失败一次。契约、回执与各文件差异存档在 `.fable-advisor/review/07/`，改前副本在 `.fable-advisor/review/07/pre/`。
- **第 1 层（主代理）：** 逐条对照契约读了 8 个文件的差异。
  - `run-agy.mjs`：副本、备份、快照、路径还原的代码全部删去；写入工具不论路径判 `unexpected_diff`，账号风控与未登录仍优先，写入仍优先于中断；`run_command` 不再受副本条件限制；环境只去宿主前缀。
  - `runner-common.mjs` 删 `agy` 专属块与 `specFiles` 参数；两端 `LIST_FIELDS` 删 `real_tree_overlap`；复盘脚本 0045-4 只按 `unexpected_diff` 计，删 `isolation_mode` 分布。
  - `test_telemetry` 少一个用例：被删的是 `real_tree_overlap` 相对路径比较，属被去掉的功能；截断用例改用 `blocked_specs`，仍查两个列表字段的截断顺序。
- **Windows 原生（主代理）：** `test_agy_runner` 23（2 个跳过，都是 Windows 不能投递可捕获信号）、`test_telemetry` 18、`test_audit_telemetry` 16（1 个跳过）、`test_dispatch` 17（1 个跳过），全部通过。
- **真实运行（主代理，两侧各一次脏仓，`.fable-advisor/review/tools/real-agy-07.sh`）：** 两侧都是 `complete`，报告读到未提交的第 4 行，`commands` 与 `unknown_tools` 为空，pending 已清；运行后 `git status` 只有脚本自己造的改动（脏改 `notes.md`、并发写入 `other.txt`、未跟踪 `extra.md`、输出文件）；两侧都没有残留临时目录。
- **未做：** 第 3 层。按椰椰指示与工单 04 合并做一次，拨盘 `gpt-6.3-astra[medium]`。椰椰同时决定把路由档案的 GPT 模型全部换成 `gpt-6.3-astra`（ADR 0045 决策 5），这项改动落地后才能用这个拨盘派发。

### 2026-12-12 第 3 层

- 与工单 04 合并验收，记录见[工单 04](04-codex-finding-count-and-audit-prefilter.md)最后一条 Comment。本工单与 GPT 迁移没有阻断项。工单状态改为 `resolved`。
