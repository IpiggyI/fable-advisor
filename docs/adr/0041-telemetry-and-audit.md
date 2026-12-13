# 0041 — 制度化追溯：家目录台账、命令行打点与入库的复盘脚本

- **Status**: accepted（2026-12-06 椰椰确认；未发布，并入 7.0.0；台账新增 `edit_gate` 事件与 `runner_receipt.lane` 值 `"agy"`，复盘脚本删去宿主 `advisor` 一栏，见 [ADR 0045](./0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 6、9、13；整篇已被 [ADR 0047](./0047-remove-telemetry-on-demand-review.md) 取代：台账、打点与复盘脚本删除，复盘改为当场挖掘会话记录、codex 会话记录与回执；「会话记录的读法」与「复盘口径表」作为当场复盘的参考保留）
- **Date**: 2026-12-06
- **影响范围**:
  - 写台账：`plugin/hooks/session-start.py`、`route-gate.py`、`receipt-gate.py`，`plugin/scripts/run-codex.mjs`、`run-batch.mjs`，各加一个共用写入模块；`plugin/hooks/hooks.json` 的 `description`。
  - 打点：新增 `plugin/scripts/flag.py`。
  - 复盘：新增 `scripts/audit-telemetry.py`。
  - 测试：新增 `tests/test_telemetry.py`、`tests/test_flag.py`、`tests/test_audit_telemetry.py` 与 `tests/fixtures/telemetry/`；现有钩子、runner 与调度器测试的子进程环境改为临时家目录。
  - 说明：`README.md`、`plugin/skills/orchestration/runners.md` 及孪生；协调件 `AGENTS.md`、`CONTEXT.md`。
- **关联**: 为 [ADR 0038](./0038-per-unit-delegation-judgment.md) 复盘条件 1–8 与 [ADR 0039](./0039-review-severity-and-mechanical-checks.md) 复盘条件 1–4 提供数据与判定规则（见「复盘口径表」）。同版的文字委派边界见 [ADR 0040](./0040-prose-delegation-by-on-disk-reference.md)。任务件：[工单 09](../../.scratch/audit/261205-review-6-x-postures/issues/09-prose-delegation-and-traceability.md)，探针结果在该工单「探针结果」一节。设计记录 `.scratch/audit/261205-review-6-x-postures/traceability-plan.md` 本机保留，未入库。

## 背景

- runner 与调度器只把回执写进目标仓库的 `.fable-advisor/receipts/`。业务仓库结案时按自己的规则删掉这个目录，契约哈希、`error_class`、返工链、裁决与耗时随之丢失。
- runner 回执不记发起它的主会话；三个钩子的放行、拒绝与跳过都不留持久记录。
- 历次复盘都临时写一次性脚本扫两侧会话记录，脚本含本机路径，不能入库，口径每次不同。ADR 0038、0039 的 12 条复盘条件还没有入库的对账工具。
- 「建议项后来出了缺陷」「同类漏改」这类情况，工具调用记录定不了性，事后靠回忆。

## 决策

1. **台账。** 三个钩子、codex runner 与批次调度器，把事件追加写入各侧家目录的 `~/.fable-advisor/telemetry.jsonl`。家目录取 Python 的 `Path.home()` 与 Node 的 `os.homedir()`；目录不存在时创建。

2. **写台账不改变原有行为。** 写台账放在原有判定算出之后，并有独立的异常处理。任何台账错误都不改变钩子的判定、输出与退出码，也不改变 runner 与调度器的错误类和回执。路由门照旧失败即拒绝，回执门与开场钩子照旧失败即放行。台账自己的错误最多向 stderr 写一行诊断。

3. **会话关联。** runner、调度器与 `flag.py` 读环境变量 `CLAUDE_CODE_SESSION_ID`，记为 `main_session_id`；钩子用 stdin 里的 `session_id`。读不到时记 `null`，不按工作目录推测，因为同一检出目录可以同时开多个会话。实测依据（2026-12-06，Claude Code 2.1.337，WSL 与 Windows Git Bash 两侧）：
   - Bash 工具与 `!` 前缀的子进程里有这个变量，值等于会话记录的文件名。
   - `/clear` 之后换成新会话的 id；`--resume` 与会话内 `/resume` 之后是被续接的 id。三种情况都没有归属误差。
   - 父进程已有这个变量时，嵌套启动的交互 `claude` 与 `claude -p` 都改写成自己的 id。所以定时任务（`-p`）里跑的 runner 归属那个 `-p` 会话。
   - 调度器启动的 runner 继承调度器的环境，`main_session_id` 与调度器相同。
   - 未测：claude 车道 `worker` 在自己的 Bash 里启动 runner 时读到哪个 id。
   失效检查：每次 Claude Code 大版本更新后，在两侧各跑一次 `! printenv CLAUDE_CODE_SESSION_ID`，对照会话记录文件名。

4. **钩子不挖会话记录。** 判断行、写文件工具、技能加载、`Agent` 派发、自带 `advisor` 调用，由复盘脚本直接解析会话记录得到；台账只记会话记录里没有的内容（见「事件格式」）。理由：会话记录本身就是数据源，钩子再抽一份会形成第二个数据源，而且解析有误的数据补不回来；脚本解析有误可以修好重跑。前提：会话记录的保留期不短于复盘窗口。2026-12-06 核对 6 个配置目录（WSL 的 `.claude`、`.claude-b`，Windows 的 `.claude`、`.claude-a`、`.claude-b`、`.claude-l`），`cleanupPeriodDays` 都是 1800。失效检查见「复盘条件」第 1 条。

5. **现场打点只有命令行脚本。** `plugin/scripts/flag.py` 接收备注原文，追加写入 `~/.fable-advisor/flags.jsonl`，打印一行确认。在 Claude Code 里用 `!` 前缀运行时能读到 `CLAUDE_CODE_SESSION_ID`；在独立终端里运行时 `main_session_id` 记 `null`。不做插件斜杠入口（2026-12-06 椰椰选定），因为实测的三种形态各有代价：`commands/flag.md` 只认带命名空间的名字，一次打点会执行两次；`skills/flag/SKILL.md` 每次打点花一次模型回合，备注按文本替换进 shell 命令，带引号或反引号就失败，也能注入命令；`UserPromptSubmit` 钩子不花模型回合，但要新增一个每次输入都运行的钩子。

6. **复盘脚本入库。** `scripts/audit-telemetry.py`，只用 Python 标准库；`--home <dir>` 可重复（同时传 WSL 与 Windows 家目录），`--since <日期>` 过滤，`--plan <配置目录名>=<套餐>` 可重复，`--redact` 输出脱敏结果；不写死任何本机路径。判定规则以本文「复盘口径表」为准。

7. **隐私。** 台账与打点文件只存在于各侧家目录，永不入库：它们含工作目录与 `changed_files`，会带出客户项目路径。复盘脚本的 `--redact` 把路径换成稳定别名（同一路径在一次输出里始终是同一个别名）；写进仓库的复盘结果一律用脱敏输出。台账不记路由行的 `ref`、契约正文、命令输出与 `advisor` 报告正文，因为它们可能含客户代码与用户原话。

## 事件格式

格式版本 `v` 的初值为 `1`。

**每条记录都有的字段**：`v`；`event`；`ts`（UTC 的 ISO 8601，到毫秒，以 `Z` 结尾）；`plugin_version`（读插件根目录 `.claude-plugin/plugin.json` 的 `version`，读不到记 `null`）。

**写入规则**：一条记录序列化为一行 JSON，以一次追加写入整行（含换行）。单行按 UTF-8 不超过 4,096 字节。超长时从列表字段的末尾截断（`changed_files`、`blocked_specs`、`contracts`、`wide_checks`），再截断长字符串（先 `reason`、`note`，仍超长时按长度从长到短截断其余字符串字段，`event` 与 `ts` 除外），并在 `truncated` 里列出被截断的字段名；不拆成多行。

| 事件 | 写入方 | 写入时机 | 字段 |
|---|---|---|---|
| `session_start` | `session-start.py` | 每次运行 | `session_id`；`cwd`；`source`（stdin 的 `source`：`startup`、`clear`、`compact`）；`entrypoint`（环境变量 `CLAUDE_CODE_ENTRYPOINT`，没有时 `null`）；`config_dir`（`CLAUDE_CONFIG_DIR` 的目录名，未设时 `default`）；`card`（`injected`、`skipped` 或 `error`） |
| `route_gate` | `route-gate.py` | 只在路由门实际校验的调用上：`subagent_type` 以 `fable-advisor:` 开头的 `Agent`，以及发给这类子代理的 `SendMessage` | `session_id`；`tool_name`；`subagent_type`（`SendMessage` 时为解析出的目标代理类型，解析不到记 `null`）；`role`、`tier`、`dial`（从路由行解析，解析不到记 `null`）；`basis`（只记种类，如 `key-difficulty`，不记 `ref`）；`decision`（`allow` 或 `deny`）；`reason`（拒绝原因，放行时 `null`） |
| `receipt_gate` | `receipt-gate.py` | 只在存在待处理契约时；没有待处理契约时不记 | `session_id`；`cwd`；`decision`（`allow` 或 `block`）；`blocked_specs`（被拦下的契约哈希列表，放行时为空列表） |
| `runner_receipt` | `run-codex.mjs`、`run-agy.mjs` | 每次写出回执时，与回执的错误类无关 | `main_session_id`；`spec_hash`；`cwd`；`lane`（`codex` 或 `agy`）；`lane_session_id`（回执的 `codex_session_id` 或 `agy_conversation_id`）；`resumed_from`；`role`；`tier`；`basis`（只记种类）；`model_used`；`effort`；`mode`；`error_class`；`started_at`；`finished_at`；`changed_files`；`verification_passed`（回执的 `verification` 非空且每项 `exit_code` 为 0 时 `true`，有一项非 0 时 `false`，没跑验证时 `null`）。`mode` 为 `report` 且 `role` 为 `advisor` 时另记 `verdict`（报告里第一个出现的 `ACCEPT-WITH-REWORK`、`REJECT` 或 `ACCEPT`，找不到记 `null`）、`blocking_count` 与 `suggestion_count`（发现条数：一条发现按自己的标签计一次，标签是条目开头的 `blocking`、`suggestion` 一词，或条目开头粗体、方括号标签里的这两个词，或以「阻断」「建议」开头的粗体、方括号标签；不在标签里的「阻断」「建议」不算标签；没有自己标签的列表条目按它上方的分组标题计，分组标题是标题行或整行粗体，含这两个词或以「阻断」「建议」开头，管到下一个缩进不深于它的非列表行为止；缩进比所在列表第一条更深的行属于上一条，不另计；同一条不重复计）。`lane` 为 `agy` 时另记 `producer` |
| `edit_gate` | `edit-gate.py` | 拒绝时；同一条用户消息里被拒后的第一次后续写入，仍不满足放行条件或被拒的那条消息里已有编程阶段判断行时（每次拒绝至多一条） | `session_id`；`cwd`；`tool_name`；`decision`（`deny` 或 `allow_after_deny`）；`reason_code`（`missing_unit`、`readonly_unit`、`unrejudged_after_gate`；满足放行条件的 `allow_after_deny` 记 `null`）；`allow_after_deny` 另记 `false_positive`（被拒调用所在的那条助手消息里已有编程阶段判断行时 `true`）。不记目标路径 |
| `batch_receipt` | `run-batch.mjs` | 每次写出批次回执时 | `main_session_id`；`batch`（批次名）；`status`；`contracts`（每项 `id` 与 `error_class`）；`wide_checks`（每项 `name` 与 `status`） |
| `flag`（写入 `flags.jsonl`） | `flag.py` | 每次运行 | `main_session_id`；`cwd`；`note`（备注原文）；`last_spec_hash`（台账里 `main_session_id` 相同的最近一条 `runner_receipt` 的 `spec_hash`；`main_session_id` 为 `null` 或查不到时记 `null`） |

`flag.py` 不记「最近一条判断行」：台账不从会话记录抽判断行（决策 4），复盘脚本按 `main_session_id` 与时间在会话记录里找打点前后的判断行。

## 会话记录的读法

复盘脚本按以下事实解析会话记录（实测依据与脱敏样例见工单 09「探针结果」第 5 条）。

- 位置：`<配置目录>/projects/<转义后的工作目录>/<session_id>.jsonl`；子代理在 `<session_id>/subagents/agent-<agentId>.jsonl`，旁边的 `agent-<agentId>.meta.json` 带 `agentType` 与 `toolUseId`。
- 配置目录之间可以共享 `projects/`：本机 WSL 的 `~/.claude-b/projects` 是指向 `~/.claude/projects` 的符号链接。所以复盘脚本按真实路径去重，会话的配置目录与套餐只从台账的 `session_start.config_dir` 取，不从会话记录所在的目录推断。
- 判断行：主线程 `assistant` 记录里 `text` 项中匹配 `^Unit: .+ who=(self|explorer|worker|advisor) basis=` 的行（按行匹配，允许行首空白）。
- 写文件：`tool_use` 的 `name` 为 `Edit`、`Write`、`MultiEdit`、`NotebookEdit`，路径取 `input.file_path` 或 `input.notebook_path`；写入行数取 `Edit` 的 `new_string`、`Write` 的 `content` 的行数，`MultiEdit` 取各项 `new_string` 行数之和。`MultiEdit` 与 `NotebookEdit` 没有真实样例，按参数定义推断。
- 经 Bash 改的文件不产生这些记录，按写文件工具统计会漏算。`edited_text_file` 附件只说明读过的文件在磁盘上变了，不说明谁改的，只作候选。
- 派发：主线程 `tool_use` 的 `name` 为 `Agent` 且 `input.subagent_type` 以 `fable-advisor:` 开头；`SendMessage` 发给这类子代理（按 `input.to` 对上之前 `Agent` 结果里的 `agentId`）；或 Bash `tool_use` 的命令里含 `run-codex.mjs` 或 `run-batch.mjs`；或台账里 `main_session_id` 等于该会话的 `runner_receipt`、`batch_receipt`。
- 插件 `advisor` 的裁决：claude 车道取 `agentType` 以 `fable-advisor:advisor-` 开头的子代理记录里最后一条 `assistant` 文本，裁决取文本里第一个出现的 `ACCEPT-WITH-REWORK`、`REJECT` 或 `ACCEPT`；codex 车道取 `runner_receipt.verdict`。
- 宿主自带 `advisor`：`server_tool_use` 且 `name` 为 `advisor`；结果是加密的。复盘脚本不统计它，只在 0038-3 里确认它不算派发。
- `--since` 预过滤：先从台账与打点里收集 `ts` 不早于 `since` 前一天的记录的 `session_id` 与 `main_session_id`；会话记录文件的修改时间（有 `<session_id>/subagents/` 时取其中最新文件的修改时间与它的较晚者）早于 `since` 前一天、且会话编号不在收集结果里时，不打开这个文件。不传 `--since` 时全部读取。
- 交付物路径：0045-7 与「Bash 改码抽检」判断主线程写的是否交付物，与 `edit-gate.py` 的豁免规则一致；0038-1、0038-2 仍按各自一行的规则取路径（会话 `cwd` 之外、`.scratch/`、`.memory/`、`.fable-advisor/`、`.trellis/`、用户配置目录的 `memory`/`plans`、临时目录都不算）。
- 钩子拒绝：`tool_result` 的 `content` 以 `PreToolUse:` 开头、记录顶层 `permissionDecision.source` 为 `hook`。回执门拦截：`stop_hook_summary.hookErrors` 里以 `[` 开头、命令含 `receipt-gate.py`、stderr 以 `RECEIPT GATE:` 开头的项。台账已有这两类事件，会话记录只用来核对。

## 复盘口径表

**统计对象。** 条件 1、2 只统计台账里有 `session_start`、`plugin_version` 不低于 `7.0.0` 且 `card` 为 `injected` 的主会话；条件 3、4 只统计 `plugin_version` 不低于 `7.0.0` 的主会话及其子代理。7.0.0 之前的会话、还没更新的一侧、注入被跳过的 `-p` 与 sdk 会话都没有判断行，计入会误报。所有条件都按 `--since` 过滤，并按套餐分组输出（条件 8）。

| 条件 | 数据来源 | 判定规则 |
|---|---|---|
| 0038-1 有交付物编辑却没有判断行的会话 ≥3 | 会话记录：主线程写文件、判断行 | 主线程有至少一次写文件、路径在会话的 `cwd` 之内且不在 `.fable-advisor/` 下，却没有一条判断行的会话，计 1 个。输出每个会话改过的路径，由椰椰剔除协调件。另列这些会话的 `edited_text_file` 路径作为候选。经 Bash 的改动会漏算，输出里注明。 |
| 0038-2 命中后端默认却自己做、判断行没写原因 ≥3 | 会话记录：判断行、主线程写文件 | 人工判定（列候选）：列出每条 `who=self` 的判断行、它的 `basis` 原文，以及它与下一条判断行之间主线程改过的文件。 |
| 0038-3 加载编排技能却零派发 ≥2 | 会话记录：`Skill` 加载 `fable-advisor:orchestration`，或用户输入里的 `<command-name>/fable-advisor:orchestration`；派发（见「会话记录的读法」）；台账：`runner_receipt`、`batch_receipt` | 加载过技能、却没有任何派发的主会话，计 1 次。宿主自带 `advisor` 的调用不算派发。 |
| 0038-4 只改 1 个文件、写入不超过 34 行的 claude 车道 `worker` ≥3 | 会话记录：子代理 `meta.json` 的 `agentType`、子代理记录里的写文件 | `agentType` 以 `fable-advisor:worker-` 开头、写文件涉及的不同路径恰好 1 个、写入行数之和不超过 34 的子代理，计 1 个。经 Bash 改文件的 `worker` 会漏算，输出里注明。 |
| 0038-5 同一工作区并发引起一次验收误判 | 台账：`runner_receipt`；打点 | 人工判定（列候选）：`cwd` 相同、`started_at` 到 `finished_at` 时间段重叠的 `runner_receipt` 组；全部打点。 |
| 0038-6 判断卡逼近 3,000 字符 | 插件仓库的 `delegation-card.md` | 人工判定：复盘脚本不计算。7.0.0 发布时判断卡的字符数记为基线（工单 07 发布时记入 spec「Batch checks」），之后任何一次改动让字符数超过基线即命中，先删减，不上调。3,000 字符的上限由 `tests/test_session_start.py` 守着。 |
| 0038-7 Grok Build 实测不执行 `SessionStart` | 椰椰在 spec「Batch checks」加载行为对照里的实测；台账：`session_start.entrypoint` | 人工判定：以椰椰的实测为准。复盘脚本列出台账里 `entrypoint` 的全部取值与条数，供核对。 |
| 0038-8 统计按套餐分开 | 台账：`session_start.config_dir`；命令行 `--plan` | 每个条件的计数按套餐分组；配置目录没有对应套餐的会话，与台账里没有 `session_start` 的会话，归入「未标注」。另按套餐输出每会话的派发次数（`explorer` 与 `worker` 分开）。「Pro 会话的执行率明显低于 Team」为人工判定。 |
| 0039-1 两轮封顶后交给椰椰、椰椰带着阻断项接受 ≥2 | 会话记录：插件 `advisor` 的裁决；台账：`runner_receipt.verdict` | 人工判定（列候选）：同一主会话里有两次及以上不是 `ACCEPT` 的插件 `advisor` 裁决时，按时间列出这些裁决、派发的 `description` 或 `spec_hash`，以及最后一次裁决之后椰椰的第一条输入。 |
| 0039-2 被标为 `suggestion` 的问题之后造成缺陷 ≥1 | 打点；台账：`runner_receipt.suggestion_count` | 人工判定（列候选）：全部打点；`suggestion_count` 大于 0 的 `advisor` 回执。 |
| 0039-3 删减文字的规则被违反 ≥2 次、检查没拦住 | 打点 | 人工判定（列候选）：全部打点。被检查拦下的违反不算，因为条件只统计没拦住的。 |
| 0039-4 椰椰指出同类遗漏 ≥2 | 打点；会话记录：椰椰的输入 | 人工判定（列候选）：全部打点；主线程里椰椰自己的输入（`user` 记录、`content` 为字符串、不是 `isMeta`、不是工具结果）中含「漏」「同类」「也要改」「其他入口」「另一侧」「另一端」之一的条目。 |
| 0045-2 被拒后同一条用户消息里仍没补判断行就再次写入 ≥3 | 台账：`edit_gate` | `decision` 为 `allow_after_deny`、`reason_code` 不为 `null`、`false_positive` 不为 `true` 的记录，每条计 1 次。 |
| 0045-4 `agy` 触发写入检测 ≥1 | 台账：`lane` 为 `agy` 的 `runner_receipt` | `error_class` 为 `unexpected_diff` 的回执，每条计 1 次；输出 `spec_hash`。 |
| 0045-5 `agy` 账号风控 ≥1 | 台账：`lane` 为 `agy` 的 `runner_receipt` | `error_class` 为 `account_blocked` 的回执，每条计 1 次。 |
| 0045-7 主线程改了交付物却没有插件 `advisor` 回执、属正确性关键改动的会话 ≥3 | 会话记录：主线程写文件、派发；台账：`runner_receipt` | 人工判定（列候选）：`plugin_version` 不低于 `7.1.0` 的主会话里，主线程写过交付物路径，却没有 `role` 为 `advisor` 的 `runner_receipt`（按 `main_session_id`），也没有 `subagent_type` 以 `fable-advisor:advisor-` 开头的 `Agent` 派发的会话；输出改过的路径。 |
| 0045-8 `edit_gate` 误拒 ≥10 | 台账：`edit_gate` | `false_positive` 为 `true` 的记录，每条计 1 次。 |
| Bash 改码抽检 | 会话记录：主线程 `Bash` 的命令 | 人工判定（列候选）：命令里有写文件形式（`sed -i`、`perl -i`、`tee`、`>` 或 `>>` 重定向到 `/dev/null` 以外的路径、内联 Python 或 Node 脚本里的写文件调用如 `open(…, "w")`、`write_text`、`writeFile`），且解析出的目标路径是交付物路径；解析不出目标路径的也列出，标「目标未解析」。 |

另外输出：`edit_gate` 的 `deny` 与 `allow_after_deny` 次数、`deny` 的 `reason_code` 分布、被拒后转化率（同一会话里该次拒绝之后、下一次拒绝之前没有带 `reason_code` 的 `allow_after_deny`、且有一条编程阶段判断行的拒绝，除以拒绝次数）；`agy` 车道的派发次数与 `error_class` 分布；`route_gate` 拒绝原因的分布；`receipt_gate` 拦截次数；`runner_receipt.error_class` 的分布；打点清单，每条附同一会话里打点前后最近的判断行，`main_session_id` 为 `null` 的打点标为「未关联会话」。

## 核心理由

1. **台账放在家目录。** 业务仓库的结案清理删不到家目录，WSL 与 Windows 各有一份，复盘时用 `--home` 合并。
2. **台账只记会话记录里没有的内容。** 钩子与 runner 每次运行都要写台账，只写几个字段，出错的面小；会话记录的解析集中在一个可以修好重跑的脚本里。
3. **复盘口径写进 ADR。** 判定规则是决策，由主代理定；车道照表实现，不自己定口径。

## 未采纳

- **`Stop` 钩子从会话记录增量挖取判断行与写文件记录**：见核心理由 2。
- **按工作目录关联最近的会话**：同一检出目录可以同时开多个会话。
- **插件斜杠入口**：见决策 5。
- **台账入库或写进业务仓库**：会带出客户项目路径；业务仓库结案时会删。

## 复盘条件

1. 任一配置目录的 `cleanupPeriodDays` 小于复盘窗口（复盘脚本会警告）→ 决策 4 的前提不成立，重新评估钩子侧采集。
2. Claude Code 更新后 `CLAUDE_CODE_SESSION_ID` 不再等于会话记录文件名，或 `!` 前缀里读不到 → 重新探针，改决策 3。
3. 台账写入在任一侧造成一次钩子或 runner 的行为变化（输出、退出码、回执）→ 撤掉该写入方的台账，修好后再上。
4. 复盘时 `main_session_id` 为 `null` 的 `runner_receipt` 超过一成 → 查明来源（例如 claude 车道 `worker` 启动的 runner），再决定是否补关联。
5. 会话记录的格式变化让复盘脚本漏读（例如某个条件的计数在版本更新后突然归零）→ 按新格式重做探针，更新「会话记录的读法」。

## 决策门核对

本 ADR 新增一个跨模块的数据接口（钩子、runner、调度器与脚本写读同一份台账），属于决策类型门的「改变公共接口或跨模块依赖」。2026-12-06 会话内用宿主自带的 `advisor` 工具审阅，范围是工单 09 的 A、B 两部分、事件表、探针结果与复盘口径的思路。三项阻断意见均已处理：

1. 探针 5 缺少复盘口径依赖的形态（`Agent`、`SendMessage`、子代理关联、插件 `advisor` 的裁决），回执门的拦截方式也与探针不同：已补测，回执门按它实际用的退出码 2 重测。
2. 条件 1、2 需要统计对象的过滤，否则 7.0.0 之前与注入被跳过的会话会误报：已写进「复盘口径表」；经 Bash 的改动漏算已注明。
3. 打点改用常驻钩子超出工单给的范围：已交椰椰决定，椰椰选只做命令行脚本。

建议项已采纳的：条件 6 改为以 7.0.0 发布时的字符数为基线；条件 7 保留并标为人工判定；未测项写进决策 3。
