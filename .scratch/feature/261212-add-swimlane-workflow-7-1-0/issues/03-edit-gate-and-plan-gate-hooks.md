# 03 — 首次写入关口 `edit-gate.py` 与 `ExitPlanMode` 方案格式检查 `plan-gate.py`

Status: resolved

依据：[ADR 0045](../../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 6、[ADR 0038](../../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 16 与复盘条件 `0038-1`、`0038-2`；前置依赖：[工单 01](01-agy-cli-and-pretooluse-probes.md) 探针 2 与探针 3（2026-12-12 已完成，椰椰按结果定：`plan-gate.py` 只保留 `PreToolUse` 检查，接受同一条消息里的判断行导致的多拒一次；下文已按此定稿）；关联：[反馈工单 01](../../../feedback/261212-review-usage-after-7-0-0/issues/01-judgment-line-missing-and-delegation-drift.md)。

## Objective

实现必选的首次写入硬拒绝一次 `PreToolUse` 钩子 `plugin/hooks/edit-gate.py`（判断范围内既无已批准的方案、也无合法编程阶段 `Unit:` 判断行时，拒绝本条用户消息内的第一次交付物写入并写明改法，同一条用户消息内之后的写入放行以防死循环）与 `ExitPlanMode` 方案格式检查钩子 `plugin/hooks/plan-gate.py`（只用 `PreToolUse`），接入 `plugin/hooks/hooks.json` 并向台账写入 `edit_gate` 事件。

## Files

- 新增：`plugin/hooks/edit-gate.py`、`plugin/hooks/plan-gate.py`
- 修改：`plugin/hooks/hooks.json`（注册 `Edit|Write|MultiEdit|NotebookEdit` 与 `ExitPlanMode` 两个 `PreToolUse` 条目，不注册 `PostToolUse`；更新顶层 `description`；若与工单 02 并发，错开或协调合入）
- 测试：新增 `tests/test_edit_gate.py`、`tests/test_plan_gate.py`，按需更新 `tests/test_telemetry.py` 与 `tests/test_shipped_wording.py`

## 详细要求

### 1. 必选主防线：`plugin/hooks/edit-gate.py`（`PreToolUse`，matcher `Edit|Write|MultiEdit|NotebookEdit`）
- **精确豁免清单（直接输出 `{}` 放行且不写台账）：**
  1. `CLAUDE_CODE_ENTRYPOINT` 以 `sdk-` 开头；
  2. 子代理写入：负载含 `agent_id` 键（工单 01 探针 3：子代理负载多出 `agent_id` 与 `agent_type`，`transcript_path` 仍指向主会话 transcript，不含 `subagents/`；只看 `agent_id` 是否存在，不看 `agent_type`，避免误拦 `claude` 车道 `worker`）；
  3. 目标路径（`Edit`/`Write`/`MultiEdit` 取 `tool_input.file_path`，`NotebookEdit` 取 `tool_input.notebook_path`；路径为空时保守放行）属于：
     - 工作区以外的路径；
     - 仓库协调/插件状态目录：`.scratch/`、`.memory/`、`.fable-advisor/`、`.trellis/`；
     - 用户配置目录下记忆与计划目录：`*/.claude*/projects/*/memory/*`、`*/.claude*/plans/*`；
     - 系统临时目录（`*/Temp/*`、`/tmp/*`、`*/scratchpad/*`）；
     - 大小写与正反斜杠在 WSL 与 Windows 上一致。
  4. 缺少 `transcript_path` 或读取/解析失败（记录诊断到 stderr 后严格 fail-open 输出 `{}`）。
- **判断范围：** 只有判断范围内的 `Unit:` 行和批准才算数。从当前 `transcript_path` 逆向扫描，判断范围的起点是最晚的一条：真实用户消息（跳过压缩摘要与纯 `tool_result`）、`AskUserQuestion` 的回答、`ExitPlanMode` 的结果。清上下文批准后的新会话里，起点是带 `planContent` 字段的第一条用户记录。
- **放行条件（判断范围内满足任一即静默放行，不写拒绝台账）：**
  1. 有已批准的方案：原会话里 `ExitPlanMode` 的非错误 `tool_result`，且该记录的 `toolUseResult` 含 `plan`（实测还含 `isAgent`、`filePath`）；内容以 `User has approved your plan` 开头只作后备判据，因为宿主文本的措辞不受本插件控制。清上下文的新会话里，第一条带 `planContent` 的用户记录也算批准。`plan-gate.py` 保证获批方案含 `Unit:` 分工行，所以获批即视同已有判断行。被拒或取消的 `ExitPlanMode` 结果是 `is_error: true`，不算批准；**或**
  2. 存在至少一条匹配 `^Unit: .+ who=(self|explorer|worker|advisor) basis=` 的判断行，**且**其 `basis=` 不属于只读/排查/澄清阶段（例如不含「只读」「不改动」「不修改」「排查」「诊断」「澄清」「探查」「read-only」「investigat」「clarif」等词，或后续已有编码 `Unit:` 行覆盖）。
- **同一条消息里的判断行（工单 01 探针 3）：** 交互式会话里，钩子运行期间宿主不把当前助手消息写进 transcript，负载也不带消息文本，所以读不到同一条消息里先写的 `Unit:` 行。不做轮询。判断行和第一次写入在同一条消息里时，这次写入照拒；模型重试时上一条消息已写入，按放行条件 2 放行。
- **每条用户消息硬拒绝一次（deny-once，A2）：**
  - 既无已批准的方案、又未满足编码 `Unit:` 放行条件时，计算精确 `reason_code`：
    - `missing_unit`：整段会话至今或本判断范围内无 `Unit:` 行；
    - `readonly_unit`：最近一条 `Unit:` 行 `basis=` 明显属于只读/排查/澄清却直接改交付物；
    - `unrejudged_after_gate`：`AskUserQuestion` 回答或 `ExitPlanMode` 结果之后尚未写出新的 `Unit:` 行。
  - **状态载体：** 家目录 `~/.fable-advisor/edit-gate/` 下（见 Comments「契约定稿」第 4 项）以 `session_id` 与最近一条真实用户消息的 `uuid`（清上下文的新会话里用带 `planContent` 的那条记录）命名的标记文件，用排他创建（`O_EXCL`）。`AskUserQuestion` 回答和 `ExitPlanMode` 结果只重设判断范围，不重设拒绝计数：
    - 创建成功：输出 `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"..."}}`，清楚写明原因与改法：「局部几十行小改请先写出合法编程阶段 `Unit:` 判断行；新功能、跨两模块及以上或需派 GPT 车道的任务，请先发出带 `Unit:` 分工表的方案等待用户拍板后再改动交付物。」文件里记被拒调用的 `tool_use_id`。
    - 文件已存在：放行并记录台账（见下），防止死循环阻断任务。
    - 不用 `prompt_id` 作键，因为清上下文的新会话里它是空字符串；不读宿主错误文本，因为格式不受本插件控制。同一条消息里并行的两次写入只有一次能创建成功。
- **台账事件 `edit_gate`：**
  - 在发生拒绝（`decision: "deny"`）或同一条用户消息内被拒后再次带缺失状态通过（`decision: "allow_after_deny"`）时，调用 `telemetry.append_event("edit_gate", ...)`，记录 `session_id`、`cwd`、`tool_name`、`decision`、`reason_code`（按 ADR 0041 脱敏）；正常静默放行或豁免不写台账，异常不改变钩子输出。
  - **误拒：** 放行重试时，按标记文件里的 `tool_use_id` 找到被拒调用所在的助手消息（同一 `message.id` 的各条记录）；若那条消息里已有合法编程阶段 `Unit:` 行，`allow_after_deny` 事件加 `false_positive: true`。这类重试按放行条件 2 本应静默放行，此时仍写这一条台账（每条用户消息只写一次），使拒绝计数能区分合规与不合规的写入（ADR 0045 复盘条件 2、8）。

### 2. `ExitPlanMode` 方案格式检查：`plugin/hooks/plan-gate.py`（`PreToolUse`，matcher `ExitPlanMode`）
- 解析 `tool_input.plan`（方案全文；`tool_input.planFilePath` 指向 `~/.claude/plans/<名字>.md`）：
  1. 校验至少含一行合法 `Unit:` 分工行（匹配 `^Unit: .+ who=(self|explorer|worker|advisor) basis=`，且 `who != self` 时须含 `dial=`）；
  2. 若方案文本包含 `Plan: complex` 标记行，同时校验存在四栏合并标题（「一致」/「采纳」/「排除」或未采纳/「分歧」或拍板）以及 `Gemini: <spec_hash>` 行，且 `.fable-advisor/receipts/<spec_hash>.json` 存在并满足 `lane == "agy"`（或 `model` 为 `gemini-*`）与 `error_class == "complete"`；
  3. 任一项不合要求时返回 `permissionDecision: "deny"` 并写明缺少哪项及精确补救格式。
- 工单 01 探针 2 实测：`deny` 后批准框不弹出，模型收到理由、改完方案再调用；`bypassPermissions` 下计划模式照常进入，批准框照常等待用户，钩子照常生效。
- 不注册 `PostToolUse`：批准框默认项「Yes, clear context and bypass permissions」不触发 `PostToolUse`，它不能作批准标记。批准由 `edit-gate.py` 从 transcript 识别（第 1 节放行条件 1）。
- 计划模式下模型用 `Write` 写 `~/.claude/plans/<名字>.md`，这次写入也经过 `edit-gate.py`，由豁免清单的 `*/.claude*/plans/*` 放行。

### 3. 实现时核对（工单 01 未测）
- 批准框选「Yes, and switch to BYPASS PERMISSIONS」时，原会话 transcript 怎样记录批准；放行条件 1 要覆盖这一路径。
- 清上下文的新会话里，第一次 `PreToolUse` 触发时，带 `planContent` 的用户记录是否已写入 transcript。旁证：其他场景里，早于当前助手消息的记录在钩子触发时都已写入。若未写入，新会话的第一次合规写入会被拒一次，按误拒处理并记入工单 Comments。

## Constraints

- `edit-gate.py` 仅匹配 `Edit|Write|MultiEdit|NotebookEdit`，不在本工单拦截 `Bash` 内联脚本改码（`Bash` 盲区保留在 ADR 0045「已知缺口」并由工单 04 在 `audit-telemetry.py` 抽检）。
- `hooks.json` 的 shell 包装沿用已有 `py` / `python3` / `python` 探测与 fail-open 规范；更新 `description` 须通过 `test_shipped_wording.py`。

## Verification

- `tests/test_edit_gate.py` 使用独立构造的临时 `transcript.jsonl`、临时 `.fable-advisor/` 与临时家目录覆盖：
  - `sdk-` 入口跳过、带 `agent_id` 的子代理跳过、工作区外与非交付物路径（`.scratch/`、`.memory/`、`.fable-advisor/`、`memory/`、`plans/`、临时目录、Windows 反斜杠与大小写）跳过；
  - `missing_unit`、`readonly_unit`、`unrejudged_after_gate` 三类触发首次返回 `permissionDecision: "deny"` 并携带可操作改法说明；
  - 同一条用户消息内再次写入放行并记 `allow_after_deny`；被拒调用所在消息已有合法 `Unit:` 行时记 `false_positive: true`；新用户消息到达后重新恢复拒绝一次；`AskUserQuestion` 回答或 `ExitPlanMode` 结果之后，先前的 `Unit:` 行不再算数，但本条用户消息已拒过一次时不再拒绝；
  - 已批准的方案（原会话里 `toolUseResult` 含 `plan` 的非错误结果，或新会话带 `planContent` 的第一条用户记录）静默放行；被拒的 `ExitPlanMode` 结果不算批准；
  - 已有合法编码 `Unit:` 行静默放行且不写台账；
  - 两个进程同时对同一条用户消息触发时只有一个返回 `deny`；
  - 坏 JSON 或缺 `transcript_path` 严格 fail-open；
  - 正确写入 `telemetry.jsonl` `edit_gate` 事件。
- `tests/test_plan_gate.py` 覆盖：缺少 `Unit:` 拒绝、`who != self` 缺 `dial=` 拒绝、`Plan: complex` 缺四栏或无 `complete` `agy` 回执哈希拒绝、完整通过。
- 运行 `python3 tests/test_edit_gate.py`、`python3 tests/test_plan_gate.py`、`python3 tests/test_telemetry.py`、`python3 tests/test_shipped_wording.py`，全部通过。
- 在真实交互式会话里核对第 3 节两项，结果记入本工单 Comments。

## Comments

### 2026-12-12 契约定稿：transcript 记录结构与主代理补的决定

**transcript 记录结构（主代理 2026-12-12 核对，Claude Code v2.1.337，只读本机 transcript 的键与固定前缀，未读正文）。** 本节是 worker 契约的接口事实。

- 每行一条 JSON 记录，类型在顶层键 `type`。除 `user`、`assistant` 外还有 `system`、`attachment`、`file-history-snapshot`、`api-request*`、`queue-operation`、`last-prompt` 等类型，判断时一律跳过。
- **助手记录：** `type: "assistant"`，`message.id` 是 API 消息编号，`message.content` 是块列表。宿主把一条助手消息按内容块拆成多条记录（`thinking`、`text`、`tool_use` 各一条），这些记录的 `message.id` 相同（本会话 493 个消息编号里 394 个拆成多条）。判断行只在 `text` 块里找；`tool_use` 块的键是 `id`、`name`、`input`。
- **真实用户消息：** `type: "user"`，`message.content` 是字符串（或含 `text`/`image` 块的列表），`origin` 是 `{"kind": "human"}`，`promptSource` 是 `typed` 或 `suggestion_accepted`。以下 `user` 记录都不是真实用户消息：
  - 工具结果：`message.content` 只含 `tool_result` 块（块键 `tool_use_id`、`content`、`is_error`；成功时 `is_error` 可能缺省），记录带 `toolUseResult` 与 `sourceToolAssistantUUID`；
  - 压缩摘要：`isCompactSummary: true`（内容以 `This session is being continued` 开头）；
  - 技能注入等元记录：`isMeta: true`；
  - 后台任务通知：内容以 `<task-notification>` 开头，`origin` 是 `{"kind": "task-notification", ...}`；
  - 中断提示：`rowSource: "harness"`，内容是 `[Request interrupted by user]`，`origin` 为空。
- **`AskUserQuestion` 的回答：** 对应 `tool_use` 名为 `AskUserQuestion` 的 `tool_result`；`toolUseResult` 是含 `questions`、`answers`、`annotations` 的对象。
- **`ExitPlanMode` 的结果：** 对应 `tool_use` 名为 `ExitPlanMode` 的 `tool_result`。批准时 `is_error` 缺省，`content` 以 `User has approved your plan` 开头，`toolUseResult` 是含 `plan`、`filePath`、`isAgent`、`hasTaskTool`（有时还有 `planWasEdited`）的对象（三份其他项目的 transcript 一致）。拒绝、取消与钩子拒绝都是 `is_error: true`。
- **清上下文批准后的新会话：** 带 `planContent` 字段的 `user` 记录，内容以 `Implement the following plan:` 开头；四份样本都没有 `origin` 字段，`promptId` 有时缺省；它前面可能还有别的类型的记录。
- **规模：** 本仓库的 transcript 最大 52 MB；自主长回合里，最近一条真实用户消息之后的部分可达十几 MB。

**主代理补的决定（实现层，不改 ADR 0045 决策 6 的行为）：**

1. **识别工具结果按工具名：** `AskUserQuestion` 回答与 `ExitPlanMode` 结果按同一 `tool_use_id` 的 `tool_use` 块的 `name` 识别；批准按 `toolUseResult` 含 `plan` 判断，`content` 前缀只作后备。
2. **真实用户消息的判定：** `origin` 是对象时，`origin.kind == "human"` 才算；没有 `origin` 时，排除 `isMeta`、`isCompactSummary`、`rowSource == "harness"`、只含 `tool_result` 块、内容以 `<task-notification>` 或 `[Request interrupted` 开头的记录。后台任务通知不重设判断范围与拒绝计数：它不是用户的输入。
3. **判断行正则与复盘脚本一致：** 用 `scripts/audit-telemetry.py:18` 的 `JUDGMENT`（`^\s*Unit: .+ who=(self|explorer|worker|advisor) basis=(.*)$`），按行匹配助手 `text` 块。只读判定看 `basis=` 之后到行尾的文字；判断范围内**最近一条** `Unit:` 行决定放行与否。
4. **拒绝标记放在家目录：** `~/.fable-advisor/edit-gate/`。决策 6 写的是「`.fable-advisor/` 下」；标记以全局唯一的 `session_id` 与消息 `uuid` 命名，放家目录不会在每个客户项目里新建 `.fable-advisor/`（插件只要求用运行器的项目把它加进 `.gitignore`），与冷却记录、台账同处。钩子创建标记时顺带删除该目录下超过 7 天的标记。
5. **台账每条用户消息至多一条 `allow_after_deny`：** 标记存在时，同一条用户消息内第一次后续写入按下列规则写一条，之后不再写：仍不满足放行条件时记 `reason_code`；满足放行条件但被拒调用所在消息已有合法编程阶段 `Unit:` 行时记 `false_positive: true`；满足放行条件且被拒消息里没有 `Unit:` 行（模型按拒绝理由补写后重试）时不写。这样复盘条件 2 按用户消息计数，不随写入次数膨胀。
6. **四栏标题：** `Plan: complex` 方案须有四行不同的 Markdown 标题（以 `#` 开头），分别含「一致」、「采纳」（不含「未采纳」）、「排除」或「未采纳」、「分歧」或「拍板」。工单 05 的 `plan-gate.md` 模板按此写。
7. **拒绝理由用英文：** `plugin/**` 发货文字是英文，拒绝理由按第 1 节的改法意思写成英文；英文理由还写明「同一条消息里的判断行本钩子读不到，请在写入之前的消息里写」。

### 2026-12-12 执行与第一轮验收：REWORK

- **执行：** codex 车道 `worker`，`gpt-6.2-sol[medium]`，会话 `01a26a52`，回执存档 `.fable-advisor/review/03/worker-receipt.json`，`complete`，7 项检查全部通过。新增 `edit-gate.py`（267 行）、`plan-gate.py`（105 行）、`tests/test_edit_gate.py`（14 个用例）、`tests/test_plan_gate.py`（4 个用例）；`hooks.json` 加两个 `PreToolUse` 条目并补写 description；`tests/test_route_gate.py` 的 `case_hooks_json` 改为按 matcher 取条目；`tests/test_telemetry.py` 加 `edit_gate` 字段断言。差异存档 `.fable-advisor/review/03/worker.diff`。第一次派发因标题超过 12 个字判 `spec_invalid`，改短后重派。
- **第 1 层（主代理）：**
  - 范围外 155 个文件哈希不变；逐行读过两个钩子。
  - 真实 transcript：对本仓库 6 份真实 transcript 的副本（最大 52 MB，家目录用临时目录）运行钩子，决定与预期一致，单次 0.02–0.05 s；把 52 MB 那份整份当作判断范围（只留第一条真实用户消息）逆向扫描，用时 0.09 s。
  - 变异：忽略 `is_error`、后台任务通知算真实用户消息、`false_positive` 恒为假、只读判断行不拒，这 4 处改动各自让 `test_edit_gate` 失败；恢复后通过。
  - Windows 原生：`test_edit_gate` 14、`test_plan_gate` 4、`test_telemetry` 13、`test_route_gate` 51/51 通过。
- **第 3 节两项核对（主代理，tmux 交互式会话，Claude Code v2.1.337，Haiku 5.5，`--settings` 注册只记录结构并始终放行的探针钩子，已装插件停用，工作目录在会话临时目录）：**
  1. 批准框选「Yes, and switch to BYPASS PERMISSIONS」：原会话**不换** `session_id`；transcript 里记一条非错误的 `ExitPlanMode` `tool_result`，`content` 以 `User has approved your plan` 开头，`toolUseResult` 含 `filePath`、`isAgent`、`plan`；之后权限模式为 `bypassPermissions`。随后的 `Write` 交给 `edit-gate.py` 判断（transcript 副本、临时家目录）：按放行条件 1 放行。
  2. 批准框选「Yes, clear context and bypass permissions」：新会话第一次 `PreToolUse`（`Write`）触发时，transcript 里已有带 `planContent` 的用户记录（此时只有这一条用户或助手记录），负载 `prompt_id` 为空。这条记录的 `origin` 是 `{"kind": "auto-continuation"}`（契约定稿记录的四份旧样本没有 `origin`）；`edit-gate.py` 先判断 `planContent`，所以照常放行。
  - 清理：探针会话的三份 transcript 目录、`session-env` 下三个目录、`~/.claude/plans/` 下两份探针方案文件已删除。
- **第 3 层：** codex 报告模式 `advisor`，`gpt-6.2-sol[xhigh]`（`crux`，依据 spec.md 分工表的高风险文件一行），会话 `01a26a59`，回执 `e2bee6c…`（存档 `accept-r1-receipt.json`），REWORK，5 个阻断项。第二次派发也被判 `spec_invalid`（标题含数字），改标题后重派。主代理采纳 4 项：
  - 标记创建后 `expire_markers` 抛异常时，首写被放行、拒绝次数已占用、台账却记 `deny`（第 1 层也看到这一点）；
  - 工作区内路径写成 `\\?\C:\Repo\...` 或 POSIX 双斜杠开头时被当作工作区外豁免；
  - `text` 块缺 `text` 字段时整次检查放行，而不是按坏行跳过；
  - 缺「拒绝后收到 `ExitPlanMode` 结果，下一次写入仍放行」的用例。
- **不采纳 1 项：** 「四栏标题只出现在代码围栏里也能通过」。契约定稿第 6 项把标题定义为以 `#` 开头的行，实现与定义一致；围栏里的标题对拍板的读者同样可见。
- **返工 1：** 上述 4 项，同一会话 `01a26a52`，返工单存档 `.fable-advisor/review/03/rework-1.json`。
- **返工 1 结果：** 回执存档 `rework-1-receipt.json`，`complete`；差异存档 `rework-1-edit-gate.diff`、`rework-1-test.diff`。清理旧标记出错时仍输出 `deny`，只在 stderr 写一行诊断；目标路径先去掉 `\\?\` 前缀，POSIX 工作目录下把开头的多个斜杠合成一个；结构异常的记录或块按坏行跳过；新增 4 个用例（共 18 个）。第 1 层：范围外文件哈希不变，主代理逐行读过差异；返工新加的结构校验要求 `is_error` 是布尔值或缺省，主代理核对 40 份真实 transcript，`tool_result` 的 `is_error` 只有 `true`、`false` 与缺省三种；WSL 与 Windows 原生 `test_edit_gate` 18 个用例通过；真实 transcript 副本复跑，决定不变。
- **第二轮第 3 层：** 续用 `01a26a59`，`gpt-6.2-sol[xhigh]`，回执 `a223ee9…`（存档 `accept-r2-receipt.json`），确认 4 项都修好，另报 1 个阻断项：工作目录为 `/server/share` 时，`//server\share\a.py` 被判为工作区内而拦下，旧版放行。**主代理不采纳：** 工单要求正反斜杠在 WSL 与 Windows 上一致，按这条规则这个路径等于 `//server/share/a.py`，在 POSIX 上就是 `/server/share/a.py`，属工作区内，拦下符合规则；宿主给出的 POSIX 路径不会是这种写法；方向是多拒一次，不是绕过关口。记为建议项：POSIX 工作目录下 `\\server\share\a.py` 仍按 UNC 豁免，与 `//server\share\a.py` 不一致。
- **工单 03 验收通过。** 「Verification」所列检查（主代理，WSL）：`test_edit_gate` 18、`test_plan_gate` 4、`test_telemetry` 13、`test_shipped_wording` 64/64 通过，另跑 `test_route_gate` 51/51、`test_zh_mirror` 21/21；第 3 节两项已在真实交互式会话里核对（见上）。建议项（不改）：上一条的 UNC 写法不一致；`hooks.json` 给 `edit-gate` 设的 `statusMessage`「Checking first write」会在每次写入时显示。
