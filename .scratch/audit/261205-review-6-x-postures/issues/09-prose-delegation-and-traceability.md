# 09 — 文字类改动的委派边界与制度化追溯（并入 7.0.0）

Status: resolved

上游：[spec](../spec.md)。设计记录：[prose-delegation-plan.md](../prose-delegation-plan.md)、[traceability-plan.md](../traceability-plan.md)（含第四节「评审修订」）。两份设计记录尚未入库，工作树和别的克隆里没有它们，所以本工单内联全部有约束力的内容；设计记录只作背景，两者冲突时以本工单为准。本工单基于提交 `262a06c`：[ADR 0042](../../../../docs/adr/0042-drop-grok-cursor-prune-codex-window.md) 已删除 grok 车道，runner 只剩 `run-codex.mjs`。工单 07（发布）依赖本工单验收通过。

## 椰椰的决定（2026-12-06）

1. A、B 两项改动都并入 7.0.0，同版发布。
2. 本工单按下文「执行规则与单元」逐单元指定执行者，不适用 spec「计划」里按 6.7.0 写的执行者规则。理由：本仓库 `AGENTS.md` 自提交 `3049202` 起不保留常设姿态；A 部分就是椰椰确认要交付的规则，而工单 01–03 的同模派发累计返工 4 轮，正是这些规则要避免的情况。决策咨询用宿主自带的 `advisor` 工具；验收仍用插件 `advisor`。
3. 打点只做命令行脚本 `flag.py`，不做插件斜杠入口（2026-12-06，看过探针 4 的结果后选定）。探针 4 测过的三种斜杠入口：`commands/flag.md`、`skills/flag/SKILL.md` 每次打点都要一次模型回合，备注按文本替换进 shell 命令；`UserPromptSubmit` 钩子不花模型回合，但要新增一个每次输入都运行的钩子。

## A. 文字类改动的委派边界（有约束力）

1. **判据：磁盘上有没有独立参照源。** 车道从空白上下文启动，只能读到契约和磁盘文件。磁盘上已有独立参照源（代码库与测试断言、固定接口、已落盘的正典原文）的工作可以委派。真值只在主会话里的工作不委派：新规则、系统与技能提示词、代理定义、未定的契约与接口、决策记录、领域词表、没有源稿的对外行为说明。
2. **无源文字由主代理自己写。** 没有声明「全程编排」时，这类文字是 `who=self` 的单元；与代码模块同批出现、命中委派默认第 3 条时也不拆给 `worker`。关键行为规则的自写改动走第 3 层，由跨厂商的插件 `advisor` 验收。声明「全程编排」时，这类文字中属于交付物的走同模派发，或不低于 `crux` 档，不落入 `mainstay`；属于协调件的仍由主代理直接写。
3. **先立源，再委派衍生。** 一项任务同时含「确立新规则或新接口」与「镜像同步、说明书汇编或模块实现」时，主代理先写定并落盘正典源文件或接口定义，再把衍生部分作为有源单元委派。
4. **有源文字的档位。** 一对一的有源同步（单文件镜像翻译、固定格式转换）按路由档案的常规档。跨多份代码、差异与文档综合的有源长文（如版本说明书）以 `basis=key-difficulty` 走 `crux`，或走同模派发，不用 `mainstay`；契约要求每条行为陈述带来源锚点，交回后主代理逐条核对。
5. **本仓库的同模派发范围。** `AGENTS.md`「Delegation boundary by artifact class」里委派时走同模派发的范围，从 `plugin/skills/**`（`routing-profile.md` 除外）与 `plugin/agents/**`，扩到 `README.md`、`docs/manuals/**` 与 `docs/zh/**`（`routing-profile.md` 的孪生除外）。在本仓库，这一条压过第 4 条的常规档。

## B. 制度化追溯（有约束力）

1. **台账。** 三个钩子、codex runner 与批次调度器，把事件追加写入各侧家目录的 `~/.fable-advisor/telemetry.jsonl`。
2. **写台账不改变原有行为。** 写台账放在原有判定算出之后，并有独立的异常处理；任何台账错误都不改变钩子的判定、输出与退出码，也不改变 runner 与调度器的错误类和回执。路由门照旧失败即拒绝，回执门与开场钩子照旧失败即放行；台账自己的错误最多向 stderr 写一行诊断。
3. **会话关联。** runner、调度器与 `flag.py` 读环境变量 `CLAUDE_CODE_SESSION_ID`，记为 `main_session_id`；钩子用 stdin 里的 `session_id`。读不到时记 `null`，不按工作目录推测，因为同一检出目录可以同时开多个会话。依据：2026-12-06 在 WSL 侧实测，Bash 工具子进程的环境里有这个变量，值等于该会话的 id。
4. **钩子不挖会话记录。** 判断行、写文件工具、技能加载、自带 `advisor` 调用，由复盘脚本直接解析会话记录得到；台账只记会话记录里没有的内容（见「事件」）。理由：会话记录本身就是数据源，钩子再抽一份会形成第二个数据源，而且解析有误的数据补不回来。前提：会话记录的保留期不短于复盘窗口；2026-12-06 核对 6 个配置目录（WSL 的 `.claude`、`.claude-b`，Windows 的 `.claude`、`.claude-a`、`.claude-b`、`.claude-l`），`cleanupPeriodDays` 都是 1800。
5. **现场打点。** 命令行脚本 `plugin/scripts/flag.py`，在终端或 Claude Code 的 `!` 前缀里运行，追加写入 `~/.fable-advisor/flags.jsonl`。不做插件斜杠入口（见「椰椰的决定」第 3 项）。在独立终端里运行时读不到 `CLAUDE_CODE_SESSION_ID`，`main_session_id` 记 `null`。
6. **复盘脚本。** `scripts/audit-telemetry.py`，只用 Python 标准库；`--home <dir>` 可重复（同时传 WSL 与 Windows 家目录），`--since <日期>` 过滤；不写死任何本机路径。
7. **隐私与格式。**
   - 台账与打点文件只存在于各侧家目录，永不入库：它们含工作目录与 `changed_files`，会带出客户项目路径。
   - 复盘脚本提供脱敏输出（路径换成稳定别名）；写进仓库的复盘结果一律用脱敏输出。
   - 每条记录带 `event`、格式版本号 `v` 与插件版本；每条记录一次写入一整行，单行不超过 4 KB。

### 事件（最低字段；ADR 0041 定稿）

| 事件 | 写入方 | 字段 |
|---|---|---|
| `session_start` | `session-start.py` | `ts`、`session_id`、`cwd`、`source`、`entrypoint`、配置目录标识（`CLAUDE_CONFIG_DIR` 的目录名，未设时记 `default`）、`card`（`injected`、`skipped` 或 `error`） |
| `route_gate` | `route-gate.py` | `ts`、`session_id`、`tool_name`、`subagent_type`、解析出的 `role`、`tier`、`dial`、`basis` 种类、`decision`（`allow` 或 `deny`）、拒绝原因 |
| `receipt_gate` | `receipt-gate.py` | `ts`、`session_id`、`cwd`、`decision`（`allow` 或 `block`）、被拦下的 spec 哈希 |
| `runner_receipt` | `run-codex.mjs` | `ts`、`main_session_id`、`spec_hash`、`cwd`、车道与车道会话 id、`resumed_from`、`role`、`tier`、`basis` 种类、`model_used`、`effort`、`mode`、`error_class`、起止时间、`changed_files`、验证是否全部通过；报告模式的 `advisor` 另记裁决（`ACCEPT`、`ACCEPT-WITH-REWORK`、`REJECT`）与 `blocking`、`suggestion` 的计数 |
| `batch_receipt` | `run-batch.mjs` | `ts`、`main_session_id`、批次名、`status`、每份契约的 `id` 与 `error_class`、每项宽检查的状态 |
| `flag`（写入 `flags.jsonl`） | `flag.py` | `ts`、`main_session_id`、`cwd`、备注原文、该会话最近一份回执的 `spec_hash`（按 `main_session_id` 在台账里查，查不到记 `null`） |

`flag.py` 不记「最近一条判断行」：台账不从会话记录抽判断行（B4），复盘脚本按 `main_session_id` 与时间在会话记录里找打点前后的判断行。

## 执行规则与单元

| 单元 | 内容 | 执行者 | 依赖 |
|---|---|---|---|
| 1 | 探针 | 主代理；探针 5 可派 `mainstay` 档 `explorer` | 无 |
| 2 | 决策咨询；ADR 0040、0041；反向指针；`CONTEXT.md` | 主代理（协调件）；咨询用宿主自带的 `advisor` 工具 | 1 |
| 3 | 判断卡与 `SKILL.md` 的规则段落，及孪生 | 主代理自己写（A2）；第 3 层：插件 `advisor`，`codex` 车道报告模式 | 2 |
| 4 | 台账写入：三个钩子、codex runner、调度器 | `codex` 车道 `worker`；第 3 层：claude 车道 `advisor`（跨厂商），因为钩子在每个会话里运行 | 2 |
| 5 | 打点：`flag.py` | 主代理自己写（几十行） | 1、2 |
| 6 | 复盘脚本 `scripts/audit-telemetry.py` | `codex` 车道 `worker` | 1、2 |
| 7 | `README.md`、`runners.md`、`AGENTS.md`，及孪生 | 主代理自己写（有源的少量段落；`AGENTS.md` 是协调件） | 3–6 |

- 单元 4 与 6 改的文件不相交，可以并行，各在独立工作树里跑。派发之前，先提交本工单与 ADR 0040、0041（spec「椰椰的决定」第 6 项授权），工作树从这次提交建；契约正文内联事件格式，不依赖未入库的设计记录。
- 每个单元的审查最多两轮（ADR 0039 决策 3）。
- 说明书不在本工单：工单 07 定稿说明书时覆盖 A、B 两项，说明书的执行者按 A4。

## 单元 1：探针

1. **`!` 前缀。** 用 `tmux` 驱动一个交互会话，执行 `! printenv CLAUDE_CODE_SESSION_ID`，确认有值且等于该会话 id。探针会话用 `env -u CLAUDE_CODE_SESSION_ID -u CLAUDE_CODE_CHILD_SESSION claude …` 启动，因为从主代理的 Bash 起的进程会继承主会话的这两个变量，测到的就不是用户自己启动的会话。
   另测一项：父进程已有 `CLAUDE_CODE_SESSION_ID` 时，嵌套启动的 `claude`（交互与 `-p` 各一次）是否改写成自己的 id。定时任务走 `-p`，它的 runner 记录归属取决于这一项。
2. **`/clear` 与 `--resume` 之后。** 确认 Bash 工具环境里的 `CLAUDE_CODE_SESSION_ID` 是否换成新的会话 id（`/clear` 会产生新 id，见工单 01 探针第 1 条）。不换时，由单元 2 在 ADR 0041 里写明归属误差与处理办法。
3. **Windows 侧。** 在 Git Bash 下的 Claude Code 里重复第 1、2 条。
4. **斜杠入口的形态。** 用 `claude --plugin-dir <临时目录>` 分别试 `commands/flag.md` 与 `skills/flag/SKILL.md`：哪种能把备注原文原样传给 `flag.py`；执行一次是否触发模型回合，以及消耗多少 token。
5. **会话记录的形态。** 复盘脚本要解析以下内容，每种返回一条脱敏样例：`Edit`、`Write`、`MultiEdit`、`NotebookEdit` 的 `tool_use`；`Skill` 工具加载 `fable-advisor:orchestration`；自带 `advisor` 的 `server_tool_use`（`name == "advisor"`）与 `advisor_tool_result`；`PreToolUse` 拒绝与 `Stop` 钩子拦截在记录里的样子。判断行尚未上线，按格式 `Unit: <name> who=<…> basis=<…>` 在助手文本里匹配，不需要样例。
6. 结果写进下方「探针结果」。

## 单元 2：决策与协调件

1. **决策咨询。** 这两项改动修订委派默认，并新增一个跨模块的数据接口（钩子与脚本写同一份台账），属于决策类型门。把 A、B 两部分与事件表交给宿主自带的 `advisor` 工具；发现按 ADR 0039 分阻断与建议。
2. **ADR 0040：文字类改动的委派边界。** 内容为 A 部分；修订 ADR 0038 决策 2 与 ADR 0013 决策 5；写明复盘条件。
3. **ADR 0041：制度化追溯。** 内容为 B 部分；定稿事件格式与 `v` 的初值、会话关联、隐私规则，写入探针结果；B4 的前提与它的失效检查写进复盘条件。另写一张复盘口径表：ADR 0038 复盘条件 1–8、ADR 0039 复盘条件 1–4 各占一行，写明数据来源（台账事件、会话记录的哪种形态、打点）与判定规则，规则写不出来的写「人工判定（列候选）」。这张表是立源工作（A1），由主代理定，单元 6 照表实现。
4. **反向指针。** ADR 0013、ADR 0038 的状态行。
5. **`CONTEXT.md`。** 更新「委派默认」与同模派发的词条；新增「台账」「打点」词条，只写定义，不写实现。

## 单元 3：判断卡与 `SKILL.md`（主代理自己写）

验收标准：

1. 判断卡委派默认第 3 条带上 A1 的例外：没有磁盘参照源的工作（新规则、提示词、未定的契约）主代理自己做。判断卡只放这一句。
2. `SKILL.md` 写明 A2 的后半（声明全程编排时的档位）、A3、A4，位置在「The delegation boundary」、「Routing — two stages」的 Stage 1 与「Parallelism」里各自合适的地方。
3. 判断卡不超过 3,000 字符，以 `tests/test_session_start.py` 为准。设计记录第三节的删减候选与「2,979 字符」只是参考。三类清单、判断行格式、`explorer` 派发写法不能移出判断卡。
4. 中文孪生逐段同步。
5. 遵守 `AGENTS.md`「Wording of shipped text」与「Canonical notation」。

检查：`python3 tests/test_session_start.py`；`python3 tests/test_gate_list_parity.py`；`python3 tests/test_zh_mirror.py`；`python3 tests/test_shipped_wording.py`；`python3 tests/test_route_gate.py`。

## 单元 4：台账写入（`codex` 车道契约要点）

**Objective**：

1. 事件表的前五种事件，在各自写入方追加一行，字段按 ADR 0041。
2. B2 成立：台账目录不存在且无法创建、或不可写时，现有测试断言的输出、退出码与回执全部照旧成立。
3. `main_session_id` 读 `CLAUDE_CODE_SESSION_ID`，缺失时记 `null`。
4. 单行不超过 4 KB：超长时截断 `changed_files` 等列表并标记截断，不拆成多行。

**Files**：`plugin/hooks/session-start.py`、`plugin/hooks/route-gate.py`、`plugin/hooks/receipt-gate.py`、`plugin/scripts/run-codex.mjs`、`plugin/scripts/run-batch.mjs`、`plugin/hooks/hooks.json`（只改 `description`）；新建文件限于 `plugin/hooks/` 与 `plugin/scripts/` 下各一个共用写入模块，以及 `tests/test_telemetry.py`。另含现有测试 `tests/test_route_gate.py`、`tests/test_receipt_gate.py`、`tests/test_session_start.py`、`tests/test_runner_contract.py`、`tests/test_runner_lifecycle.py`、`tests/test_batch_scheduler.py`、`tests/test_runner_lifecycle_windows.cjs`、`tests/test_batch_lifecycle_windows.cjs`，只改它们启动子进程时的环境隔离（`HOME` 与 `USERPROFILE` 指向临时目录），因为写入方落地后，这些测试会往真实台账里写假事件，污染复盘统计。

**Interfaces**：ADR 0041 的事件格式；钩子的 stdout 与退出码、回执格式、批次回执格式不变。

**Constraints**：只用 Python 标准库与 Node 内置模块；能在 Windows 的 `py` 启动器下运行；两侧都没有测试会写到真实家目录的台账（Windows 上 Python 的 `Path.home()` 与 Node 的 `os.homedir()` 都读 `USERPROFILE`，只设 `HOME` 不够）；现有测试只改环境隔离，不改断言。

**Verification**：`python3 tests/test_telemetry.py`，覆盖每种事件的字段、`main_session_id` 有值与缺失、台账不可写、单行上限；另跑 `test_route_gate.py`、`test_receipt_gate.py`、`test_session_start.py`、`test_runner_contract.py`、`test_runner_lifecycle.py`、`test_batch_scheduler.py`。

## 单元 5：打点（主代理自己写）

1. `flag.py` 接收备注原文，写一条 `flag` 记录，打印一行确认，退出码 0；`CLAUDE_CODE_SESSION_ID` 缺失或台账缺失时，对应字段记 `null`。
2. 不做斜杠入口（「椰椰的决定」第 3 项）。
3. 测试 `tests/test_flag.py`，只用临时家目录；两侧都不写真实家目录（Windows 上同时设 `USERPROFILE`）。

## 单元 6：复盘脚本（`codex` 车道契约要点）

**Objective**：

1. 读取每个 `--home` 下的台账、打点文件，以及其下含 `projects/` 的 `.claude`、`.claude-*` 配置目录里的会话记录。
2. 按 ADR 0041 的复盘口径表，输出 ADR 0038 复盘条件 1–8 与 ADR 0039 复盘条件 1–4 各自的计数和证据位置；表里标「人工判定」的条件列出候选，并标明需人工判定。契约内联这张表，车道不自定判定规则。另外输出钩子拒绝、runner 异常的分布，以及打点清单（每条附打点前后最近的判断行）。
3. 统计按套餐分开（ADR 0038 复盘条件 8）：台账只知道配置目录名，配置目录与套餐（Pro、Team）的对应由椰椰在命令行给出，例如 `--plan .claude-b=Pro`；没有给出对应的目录归入「未标注」。
4. `--redact` 把路径换成稳定别名。
5. 某个配置目录的 `cleanupPeriodDays` 小于 `--since` 覆盖的天数时，输出警告。

**Files**：新建 `scripts/audit-telemetry.py`、`tests/test_audit_telemetry.py`、`tests/fixtures/telemetry/`。

**Interfaces**：ADR 0041 的事件格式；会话记录的形态以「探针结果」第 5 条为准，契约内联样例。

**Constraints**：只用 Python 标准库；不写死任何本机路径；夹具不含真实路径与项目名。

**Verification**：`python3 tests/test_audit_telemetry.py`，至少覆盖：每个能自动计算的复盘条件各有一个命中与一个不命中的夹具；`--redact` 的输出里没有夹具中的绝对路径；`cleanupPeriodDays` 过小时有警告。

## 单元 7：对外说明（主代理自己写）

1. `README.md`：A 部分一段，指向判断卡与 `SKILL.md`；B 部分一节，写台账位置、打点用法、复盘脚本用法与隐私规则；升级说明的 7.0.0 段加一句。
2. `plugin/skills/orchestration/runners.md` 及孪生：runner 与调度器写台账摘要，以及 `main_session_id` 的来源。
3. `AGENTS.md`：按 A5 改同模派发范围；新增一节，写复盘脚本的位置与隐私规则。

检查：`python3 tests/test_shipped_wording.py`；`python3 tests/test_zh_mirror.py`。

## 批次检查

已登记到 spec「Batch checks」：

- 单元 4–6 落地后重跑全量测试，以及 Windows 侧的两份 `.cjs` 测试。
- 加载行为对照加一项：发布并完成两侧更新后，两侧台账出现 `session_start` 记录；跑一次 runner 后出现 `runner_receipt`，它的 `main_session_id` 等于主会话 id。

## 探针结果

2026-12-06 由主代理执行，Claude Code 2.1.337。探针会话的目录与会话记录已在结束后删除，下文样例已脱敏。

1. **`!` 前缀（WSL）。** 交互会话按第 1 条的方式启动，另外去掉了 `CLAUDECODE`、`CLAUDE_PID`、`CLAUDE_CODE_MESSAGING_*` 等继承变量。`! printenv CLAUDE_CODE_SESSION_ID` 输出的值等于该会话记录的文件名（会话 id）。用户自己启动的会话里，`CLAUDE_CODE_CHILD_SESSION` 也是 `1`，所以这个变量不能用来判断是否嵌套。
   - 嵌套启动：父进程已有 `CLAUDE_CODE_SESSION_ID` 时，嵌套的交互 `claude` 与 `claude -p` 都改写成自己的 id；`-p` 的值等于它 JSON 输出里的 `session_id`。所以定时任务（`-p`）里跑的 runner，记录归属那个 `-p` 会话，不归属启动它的父会话。
   - 另见：本机配置下，`!` 命令的输出会触发一次模型回合（看到模型对输出作了回复）。
2. **`/clear` 与续接。** `/clear` 之后，`!` 与 Bash 工具读到的都是新会话 id，与新会话记录的文件名一致。`claude --resume <id>` 之后读到的是被续接的 id，并写回原会话记录文件；会话内 `/resume <id>` 切换后读到的也是切换到的 id。所以三种情况都没有归属误差，ADR 0041 不需要写补救办法。
3. **Windows 侧。** 在 Windows 的 Claude Code（Bash 工具是 Git Bash：`uname -s` 为 `MINGW64_NT-10.0-26200`，`SHELL=/bin/bash.exe`，配置目录为默认的 `.claude`）里重复第 1、2 条，结果与 WSL 相同：`!` 的值等于会话记录文件名；`/clear` 换新 id；`--resume` 保持原 id；父进程预设一个假 id 时，嵌套的交互会话与 `-p` 都改写成自己的 id。
4. **斜杠入口的形态。** 用 `--plugin-dir` 加载临时插件，`flag.py` 桩脚本把 `argv` 与会话 id 写进日志。测试备注为 `` 判断错了 "quoted" it's $HOME `id` & echo pwned; 第二句 ``。
   - `commands/flag.md`：裸名 `/flag` 报「Unknown command」，只认带命名空间的 `/<插件名>:flag`。正文里的 `` !`…` `` 执行了两次，记下两条：命令展开时执行一次，模型随后又调用 Skill 工具加载同一入口，再执行一次。每次调用触发一次模型回合。
   - `skills/flag/SKILL.md`（`disable-model-invocation: true`）：裸名 `/flag` 可用，`` !`…` `` 只执行一次，普通备注能原样传到 `argv`。但 `$ARGUMENTS` 是按文本替换进 shell 命令行的：带引号或反引号的备注让命令解析失败（`unmatched "`），也就是备注内容可以注入 shell 命令。每次调用触发一次模型回合；在一个新会话里，这一回合用了 44,818 个输入 token（缓存写入）与 267 个输出 token（`haiku-5-5`）。在长会话里，输入是整个上下文，大部分按缓存读取计费。
   - 两种形态都不能把备注原文可靠地传给 `flag.py`，都要花一次模型回合。
   - 另测了第三种形态：插件 `UserPromptSubmit` 钩子。钩子从 stdin 拿到原始输入（字段有 `prompt`、`session_id`、`transcript_path`、`cwd`、`hook_event_name`、`permission_mode`、`prompt_id`、`scratchpad_dir`），上面那条测试备注逐字节原样到达。钩子对 `/flag …` 返回 `{"decision":"block","reason":"…"}` 后，这条输入不发给模型，花费为 0；同名技能（只为补全存在，`disable-model-invocation: true`）的正文没有执行。界面显示 `UserPromptSubmit operation blocked by hook:` 加 `reason` 与原输入。会话记录里留一条 `{"type":"system","subtype":"informational","content":"UserPromptSubmit operation blocked by hook:\n<reason>\n\nOriginal prompt: /flag <备注>"}`。代价：钩子在每次输入时都运行，钩子命令要先在 shell 里判断前缀，不是 `/flag` 就直接退出，不启动 Python。
   - 结论：推荐 `UserPromptSubmit` 钩子形态，由单元 2 的决策咨询确认。它给 `hooks.json` 增加一项钩子，与单元 4 改同一文件，单元 5 因此排在单元 4 之后。
5. **会话记录的形态。** 会话记录位于 `<配置目录>/projects/<转义后的工作目录>/<session_id>.jsonl`；子代理的记录位于 `<session_id>/subagents/agent-<agentId>.jsonl`，每条带 `"isSidechain": true` 与 `agentId`。每条记录都带 `sessionId` 与 `timestamp`。WSL `.claude` 的 `cleanupPeriodDays` 复核为 1800。
   - `Edit`、`Write`：`type` 为 `assistant` 的记录，`message.content[]` 里的一项：
     `{"type":"tool_use","id":"toolu_…","name":"Write","input":{"file_path":"<PATH>","content":"…"},"caller":{"type":"direct"}}`；`Edit` 的 `input` 为 `file_path`、`old_string`、`new_string`、`replace_all`。
   - `MultiEdit`：2.1.337 的工具集里没有这个工具，六个配置目录的会话记录里也没有它的调用。`NotebookEdit`：工具存在，但会话记录里没有调用；按它的参数定义，`input` 带 `notebook_path`。复盘脚本按同一个 `tool_use` 外形、按 `name` 匹配这四个工具，路径取 `file_path` 或 `notebook_path`。两者都是按定义推断，没有真实样例。
   - `Skill` 加载编排技能：`{"type":"tool_use","name":"Skill","input":{"skill":"fable-advisor:orchestration"}}`。用户在输入框里敲斜杠调用时，`user` 记录的 `content` 是字符串，含 `<command-name>/…</command-name>` 与 `<command-args>…</command-args>`。
   - 自带 `advisor`：同一条 `assistant` 记录的 `message.content[]` 里有 `{"type":"server_tool_use","id":"srvtoolu_…","name":"advisor","input":{}}`，结果项为 `{"type":"advisor_tool_result","tool_use_id":"srvtoolu_…","content":{"type":"advisor_redacted_result","encrypted_content":"…"}}`。结果是加密的，复盘脚本只能统计调用次数与时间，读不到意见内容。`assistant` 记录的顶层另有 `advisorModel`。
   - `PreToolUse` 拒绝（用临时插件触发，拒绝方式与 `route-gate.py:684` 相同，都输出 `permissionDecision: deny`）：`type` 为 `user` 的记录，`message.content[]` 里为 `{"type":"tool_result","content":"PreToolUse:<工具名> hook error: <拒绝原因>","is_error":true,"tool_use_id":"toolu_…"}`；顶层另有 `"toolDenialKind":"permission-rule"` 与 `"permissionDecision":{"decision":"reject","source":"hook","reasonType":"hook","reasonCode":"hook:PreToolUse"}`。
   - `Stop` 钩子拦截，记录形态取决于拦截方式。`receipt-gate.py` 用的是 stderr 加退出码 2（`receipt-gate.py:70-80`），这种方式留两条记录，没有附件：
     - `{"type":"user","isMeta":true,"rowSource":"hook","message":{"content":"Stop hook feedback:\n[<钩子命令>]: <stderr>\n\nThis hook comes from the <插件名> plugin."}}`；
     - `{"type":"system","subtype":"stop_hook_summary","hookErrors":["[<钩子命令>]: <stderr>…"],"failedHookErrorIndexes":[],"preventedContinuation":false,…}`。
     回执门的 stderr 以 `RECEIPT GATE: pending spec(s) without a complete receipt` 开头，钩子命令里含 `receipt-gate.py`。复盘脚本按这两点在 `hookErrors` 里判定回执门拦截。`hookErrors` 也收钩子自身的报错；`failedHookErrorIndexes` 的含义没有实测，复盘脚本不依赖它。
     另一种方式是输出 `{"decision":"block","reason":"…"}`，会多出一条附件 `{"type":"attachment","attachment":{"type":"hook_blocking_error","hookEvent":"Stop","blockingError":{"blockingError":"<原因>","command":"…"}}}`。本插件的钩子不用这种方式。
   - `Agent` 派发：`assistant` 记录里 `{"type":"tool_use","name":"Agent","input":{"description":"…","subagent_type":"fable-advisor:worker-h","model":"opus","run_in_background":true,"prompt":"Route: role=worker tier=… dial=… …"}}`。对应的 `user` 记录顶层有 `toolUseResult`，键为 `agentId`、`status`（后台派发为 `async_launched`）、`resolvedModel`、`outputFile` 等。
   - `SendMessage` 续派：`{"type":"tool_use","name":"SendMessage","input":{"to":"<agentId>","summary":"…","message":"Route: …"}}`；结果的 `toolUseResult` 带 `resumedAgentId`。
   - 子代理关联：`<session_id>/subagents/agent-<agentId>.meta.json` 带 `agentType`（如 `fable-advisor:advisor-md`）、`toolUseId`（等于主记录里 `Agent` 的 `tool_use.id`）、`description`、`model`。子代理记录里每条都带 `agentId` 与 `"isSidechain": true`。复盘脚本按 `agentType` 区分 `worker` 与 `advisor`，按子代理记录里的 `Edit`、`Write` 统计它改了几个文件、写了多少行。
   - 插件 `advisor` 的裁决：后台派发时，主记录里收到一条含 `<task-notification>` 的 `user` 记录，带 `<task-id>`（即 `agentId`）与 `<tool-use-id>`。裁决原文在子代理记录的最后一条 `assistant` 文本里，以 `**ACCEPT.**` 这类加粗裁决开头。
   - 经 Bash 改的文件（`sed`、heredoc 等）不产生 `Edit`、`Write` 记录，按写文件工具统计会漏算。主代理读过的文件在磁盘上被改动后，会话记录里会出现 `{"type":"attachment","attachment":{"type":"edited_text_file","filename":"<PATH>","snippet":"…"}}`，但它不区分改动来自主代理的 Bash、同一工作区的车道还是用户，只能当候选。
   - 未实测：claude 车道 `worker` 在自己的 Bash 里启动 runner 时，读到的 `CLAUDE_CODE_SESSION_ID` 是主会话的 id 还是别的值。影响小，作为未测项记入 ADR 0041。

## Comments

- 2026-12-06 单元 3 第 3 层验收（插件 `advisor`，`codex` 车道报告模式，`gpt-6.2-sol[medium]`，会话 `01a24c14`）。第 1 轮 `ACCEPT-WITH-REWORK`：已改「独立」参照源（只改 `SKILL.md`，判断卡按验收标准 1 的原句）、「全程编排」触发条件、`rescue` 不接受 `key-difficulty`、协调件仍由主代理写、关键规则须跨厂商验收；判为不阻断的：删去 `pages`（页面属于 UI），以及中英「写出计划」的重新判断时点差异（基线已有）。第 2 轮 `REJECT`，剩两项：档位应为「不低于 `crux`」；ADR 0040 决策 2 未写明协调件除外。两轮已满，椰椰选择按两项改、不再送审；已改 `SKILL.md`、孪生、ADR 0040 决策 2 与本工单 A2。
- 2026-12-06 单元 5（主代理自写）：`plugin/scripts/flag.py` 与 `tests/test_flag.py` 8 个用例，WSL 与 Windows `py` 都通过；随单元 3 提交于 `6663db0`。
- 2026-12-06 单元 6（`codex` 车道 `worker`，`gpt-6.2-sol[medium]`）：第 1 层验收通过，并用两侧真实数据加 `--redact` 跑过一次，输出无路径泄漏；提交于 `612f773`。记为 `suggestion`、未返工的两项：
  - `NotebookEdit` 不计写入行数：含它的单文件小单元不计入 0038-4，单列为「NotebookEdit 的写入行数待定」（`scripts/audit-telemetry.py:198`、`:430`）；ADR 0041 口径表没有定这一行的计法。
  - 只出现在自由文本里、带空格的路径不在脱敏范围内（`AGENTS.md`「Telemetry audit」与 `README.md` 已写明输出提交前要读一遍）。
- 2026-12-06 单元 4（`codex` 车道 `worker`，`gpt-6.2-sol[medium]`，会话 `01a24c11`）：返工 1 次，阻断项是台账模块导入失败或写入后的代码抛错时，路由门会放行（fail open）；返工后加了导入失败的回归测试。第 3 层验收（`claude` 车道插件 `advisor`，`opus-5-5[medium]`）结论 `ACCEPT`，5 项 `suggestion` 未返工：
  1. `receipt-gate.py:58-60`：spec 读不出时，照样阻断，但 `blocked_specs` 为空。
  2. 截断会波及 `reason`、`note` 以外的字符串字段；规则已写进 ADR 0041「事件格式」。
  3. `CLAUDE_CONFIG_DIR` 为空字符串时，`config_dir` 记为 `""`。
  4. `check_send` 在设置 `target` 之前抛错时，不写记录。
  5. 回执门在删除 pending 之前写台账。
- 2026-12-06 批次检查的全量测试中，`tests/test_telemetry.py` 在 Windows `py` 下 9 个用例出错。原因是 `NODE_OPTIONS` 双引号里的 Windows 路径反斜杠被 Node 当成转义符；主代理改为 `preload.as_posix()`，两侧都通过。其余 Windows `py` 失败与基线 `63719a7` 相同，详见 spec「Batch checks」。
- 2026-12-06 单元 7（主代理自写）：`README.md`、`runners.md` 与孪生、`AGENTS.md`；`test_shipped_wording.py`、`test_zh_mirror.py` 通过。本工单单元 1–7 完成。spec「Batch checks」中的「加载行为对照」台账一项和「判断卡字符数基线」随工单 07 发布执行，仍为 pending。
