# 01 — 判断卡、开场注入钩子、回执门提示语

Status: resolved

上游：[spec](../spec.md)；[ADR 0038](../../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 1–10、15、19、20 有约束力。

## 第一步：探针（主代理，写契约 B 之前）

1. **插件钩子能否注入。** 用临时插件目录声明一个 `SessionStart` 钩子：它把 stdin 与环境变量写进转储文件，并以 `additionalContext` 注入一段标记文本。在交互会话里确认模型能看到这段标记。加载方式用 `claude --plugin-dir <临时目录>`（参数已确认存在）。交互会话用 `tmux` 启动并发送输入（本机已安装 `tmux`），不需要椰椰操作。
2. **`claude -p` 下是否触发。** 对比交互与非交互两种会话的钩子输入（`source` 等字段）和环境变量（候选：`CLAUDE_CODE_ENTRYPOINT`），找出能区分两者的字段。
3. **定时任务怎么启动 claude。** 读 Windows 侧 `claude-scheduler` 仓库（在 Windows 用户主目录下）里调用 claude 的脚本，确认它走 `-p` 还是 SDK，以及第 2 步找到的字段能否覆盖它。
4. **子代理开场是否触发。** 在探针会话里派一个子代理，看转储文件有没有新增记录。
5. **恢复会话后判断卡还在不在。** 匹配条件不含 `resume`。用 `--resume` 和 `--continue` 恢复一个注入过判断卡的会话，确认判断卡仍在上下文里；不在的话，在匹配条件里加上 `resume`。
6. WSL 与 Windows（Git Bash）各跑一次。

结论写进下方「探针结果」，并按 ADR 0038 决策 15 定出跳过条件。区分不了时照常注入（spec「椰椰的决定」第 3 项）。探针结束后删除临时插件目录和转储文件。

## 契约 A：判断卡（同模派发）

**Objective**：新建判断卡。验收标准：

1. 内容覆盖 ADR 0038 决策 5 列出的全部条目：
   - 逐单元判断，以及什么算一个工作单元（决策 1）。
   - 三条委派默认，第一条用接口定死、和页面无关的判据；前端没有默认；命中默认却自己做时必须写原因（决策 2）。
   - 判断行格式逐字为 `Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`（决策 3）。
   - 重新判断的时点（决策 4）。
   - `explorer` 判据：取 `SKILL.md`「Cost discipline」现有的三条。
   - 决策类型门五项（逐字取自 `SKILL.md`「Decision-type gate」）加排除项（决策 10）。
   - 自写改动的 Tier 3 审查（决策 8）；收尾修补只写一句（决策 9），改道的具体步骤写在 `SKILL.md`（工单 02 第 5 条），因为只有派过 runner 契约才会用到，那时技能已经加载。
   - 声明的三种来源，以及「工作流技能与任务件不声明姿态，工作流技能决定怎么做，本卡决定谁来做」（决策 7）。
   - `mainstay` 档 `explorer` 的完整派发写法（决策 19）：`fable-advisor:explorer-md` 加 `model: haiku`；第一行路由行 `Route: role=explorer tier=mainstay dial=haiku-5-5[medium]`；第二行指示先读 `{plugin_root}/skills/orchestration/lane-preamble-report.md`，`{plugin_root}` 由钩子替换。
   - 决策咨询用宿主自带的 `advisor` 工具，验收与跨厂商意见用插件 `advisor`；宿主没有自带工具时都派插件 `advisor`（决策 20）。
   - 其余派发、续派、验收与派插件 `advisor` 时才加载 `fable-advisor:orchestration`（决策 6）。
2. 英文文件不超过 3,000 个字符，按 `len(text)` 计。写不下时先压缩措辞，再把只在技能已加载时才用得到的内容改为指向 `SKILL.md` 的一句；三类清单、判断行格式、`explorer` 派发写法不能移出。
3. 遵守 `AGENTS.md`「Wording of shipped text」与「Canonical notation」：不写 ADR 编号、日期、历史；型号写锚定 id。
4. 中文孪生与英文逐段语义一致，术语按 `CONTEXT.md`「委派判断」一节。

**Files**：新建 `plugin/skills/orchestration/delegation-card.md`、`docs/zh/skills/orchestration/delegation-card.md`。

**Interfaces**：路径固定，契约 B 的钩子按相对路径读取它。

**Constraints**：不改 `SKILL.md`，也不改其他文件；对 `SKILL.md` 的改动属于工单 02。

**Verification**：`python3 -c "print(len(open('plugin/skills/orchestration/delegation-card.md',encoding='utf-8').read()))"` 输出不超过 3000；`python3 tests/test_zh_mirror.py`；`python3 tests/test_shipped_wording.py`。

## 契约 B：钩子、回执门提示语与测试（`codex` 车道 `worker`，在契约 A 验收与探针之后）

派发前先提交契约 A 的判断卡及其孪生，工作树从这次提交建（spec「开工前置」）。探针结果写进本契约正文。

**Objective**：验收标准：

1. **新建 `plugin/hooks/session-start.py`：**
   - stdin 按字节读入，以 UTF-8 解码为 JSON。
   - 命中探针定下的跳过条件时，输出 `{}`。
   - 否则读取脚本目录上一级的 `skills/orchestration/delegation-card.md`，把其中的 `{plugin_root}` 替换为插件根目录的绝对路径，输出 `{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": <判断卡全文>}}`。用 `json.dumps` 序列化，保持默认的 `ensure_ascii=True`。
   - 解析失败、找不到判断卡或出现任何异常时，stdout 输出 `{}`，退出码 0，stderr 写一行诊断。
2. **`plugin/hooks/hooks.json` 加 `SessionStart`：**
   - 匹配 `startup|clear|compact`。
   - 命令沿用 `Stop` 条目里探测 python 运行时的写法，找不到 python 时放行。
   - `timeout` 设为 10。
   - 顶层 `description` 加一句说明这个钩子。
3. **`plugin/hooks/receipt-gate.py` 的 stderr 提示加一条路径：** 主代理自己收尾时，删除待处理契约、告知用户、自己跑该契约的 Verification。退出码与判定逻辑不变。
4. **新建 `tests/test_session_start.py`**，风格与 `tests/test_receipt_gate.py` 相同（`CASES` 列表，子进程调用）。覆盖以下情况：
   - 正常输出且内容等于判断卡；
   - stdin 带中文、设置 `PYTHONIOENCODING=gbk:surrogateescape` 时，stdout 只含 ASCII 且能被解析；
   - stdin 不是 JSON 时输出 `{}`，退出码 0；
   - 判断卡缺失时（用临时复制的插件树）输出 `{}`，退出码 0；
   - 每个跳过条件都输出 `{}`；
   - 判断卡超过 3,000 字符时测试失败；
   - 输出里 `lane-preamble-report.md` 的路径是绝对路径且文件存在；
   - 判断卡路由行里的拨盘等于 `routing-profile.md` Claude Code 表 `explorer` 行 `mainstay` 格第一个候选的默认拨盘（带 `*` 的强度），两者不一致时测试失败。
5. `tests/test_receipt_gate.py` 全部通过；若有用例断言了旧提示语，同步修改。

**Files**：新建 `plugin/hooks/session-start.py`、`tests/test_session_start.py`；修改 `plugin/hooks/hooks.json`、`plugin/hooks/receipt-gate.py`、`tests/test_receipt_gate.py`。

**Interfaces**：
- 钩子输出格式见第 1 条；判断卡路径见契约 A。
- 回执门的退出码、判定条件与 `stop_hook_active` 处理不变。
- 不改 `plugin/hooks/route-gate.py`。

**Constraints**：
- 只用 Python 标准库，所有失败一律放行。
- 能在 Windows 的 `py` 启动器下运行。
- 不改判断卡和 `SKILL.md`。

**Verification**：`python3 tests/test_session_start.py`；`python3 tests/test_receipt_gate.py`；`python3 tests/test_route_gate.py`；`python3 -c "import json; json.load(open('plugin/hooks/hooks.json'))"`。

## 探针结果

2026-12-05，Claude Code 2.1.337，WSL 与 Windows（Git Bash）各跑一次，结果一致。探针插件有两个 `SessionStart` 条目：一个匹配 `startup|clear|compact`，转储并注入标记；一个不带匹配条件，只转储。另有一个 `SubagentStart` 条目，只转储。插件用 `--plugin-dir` 加载。依据是转储文件和会话记录里的 `api-request` 与 `api-request-blob` 条目。

1. **注入可行。** 交互会话启动时，钩子收到 `source=startup`，`startup|clear|compact` 匹配成功。`additionalContext` 以一条 system 消息进入请求，正文为 `SessionStart hook additional context: <文本>`。它和第一条用户消息在同一轮，排在用户文字之后、`# Environment` 段之前。Sonnet 5.5 能逐字引用这段文字（两侧都试过）。Haiku 5.5 两次答「没有」，但请求记录里有这段文字，说明是模型漏看，不是没有注入。`/compact` 与 `/clear` 都以对应的 `source` 触发注入。`/clear` 之后的 `session_id` 是新的。
2. **非交互会话能区分，但只能靠环境变量。** `claude -p` 也触发 `SessionStart`，`source=startup`。它的 stdin 字段与交互会话完全相同（`session_id`、`transcript_path`、`cwd`、`scratchpad_dir`、`hook_event_name`、`source`、`model`）。环境变量有两处不同：
   - `CLAUDE_CODE_ENTRYPOINT`：交互会话是 `cli`，`-p` 会话是 `sdk-cli`；
   - `CLAUDE_CODE_SESSION_ATTENDED`：交互会话是 `1`，`-p` 会话是 `0`。

   父进程已经设了 `CLAUDE_CODE_ENTRYPOINT=cli` 与 `CLAUDE_CODE_SESSION_ATTENDED=1` 时，`-p` 照样把它们改写成 `sdk-cli` 与 `0`，所以从主会话里起的 `claude -p` 也会被识别。按 SDK 的方式启动（预设 `CLAUDE_CODE_ENTRYPOINT=sdk-ts`，用 `--input-format stream-json`）时，钩子看到的仍是 `sdk-ts`，`CLAUDE_CODE_SESSION_ATTENDED=0`。
3. **定时任务走 `-p`。** `claude-scheduler` 的 `config/harnesses.json` 用 `claude -p -n <标题> ... --output-format text` 启动，提示词经 stdin 传入。`scripts/agent-core.ps1` 的 `Invoke-AgentProcess` 用 `System.Diagnostics.ProcessStartInfo` 启动进程，不经 SDK。第 2 步的字段能覆盖它。
4. **子代理不触发 `SessionStart`。** 派出子代理时只触发 `SubagentStart`，没有新的 `SessionStart` 记录。子代理自己报告上下文里没有标记。
5. **恢复会话后判断卡仍在。** `--resume <id>` 与 `--continue` 都以 `source=resume` 触发 `SessionStart`。带匹配条件的注入条目不触发，只有不带匹配条件的条目触发。恢复后的第一个请求仍带着原来那条含标记的 system 消息（两侧都核对了同一个 blob 的 hash）。匹配条件不需要加 `resume`。
6. **Windows 差异。** 钩子在 Git Bash 下运行，`py` 启动器可用。`CLAUDE_PLUGIN_ROOT` 是正斜杠的 Windows 路径，形如 `C:/Users/<用户>/...`。

**跳过条件（ADR 0038 决策 15）：** `CLAUDE_CODE_ENTRYPOINT` 以 `sdk-` 开头时不注入，输出 `{}`。这一条覆盖 `claude -p`（`sdk-cli`）、定时任务（走 `-p`）和 SDK 启动（`sdk-ts` 等）。子代理不触发 `SessionStart`，不需要条件。变量缺失或取其他值（`cli`，以及未测的 IDE 与桌面入口）时照常注入。`CLAUDE_CODE_SESSION_ATTENDED` 也能区分这几类会话，但它的取值规则在其他入口上没有核对过，所以不作为条件。

**未覆盖：** IDE 扩展与桌面应用的 `CLAUDE_CODE_ENTRYPOINT` 取值没有测；按上面的条件，它们只要不以 `sdk-` 开头就会注入。

## Comments

- 2026-12-05 契约 A 验收通过。执行：同模派发，`opus-5-5[high]`。第 3 层验收由插件 `advisor` 做（codex 车道报告模式，`gpt-6.2-sol[medium]`，回执 `complete`）。它给出三项阻断：判断行没写明要写在回复里；缺少「全程编排」的效力和「访谈定稿」时点；返工条件缺「需要车道上下文」一支。同一会话返工一轮后三项都已修好，由主代理逐项核对。终稿 2,991 字符；`test_zh_mirror.py` 20/20、`test_shipped_wording.py` 51/51 通过。按预算删去三项，都不在验收标准里：「其余自写改动不另设审查」、委派前端时取 Claude 候选、判断行的示例原因。余量只剩 9 个字符，以后要往判断卡加内容，得先删。
- 2026-12-05 契约 B 验收通过。执行：codex 车道 `worker`，`gpt-6.2-sol[medium]`（提交值，未观测），在从 `25b1688` 建的独立工作树里跑；回执 `complete`。四项检查：`test_session_start.py` 8/8、`test_receipt_gate.py` 12/12、`test_route_gate.py` 45/45、`hooks.json` 能解析。主代理通读了钩子与全部差异（第 1 层；作者是 GPT，读者是 Claude）。主代理在 Windows `py` 启动器下复跑 `test_session_start.py`，8/8。车道用临时副本确认了两条断言会在该失败时失败：判断卡 3,001 字符时失败，拨盘与档案不一致时失败。跳过条件按探针结论实现：`CLAUDE_CODE_ENTRYPOINT` 以 `sdk-` 开头时不注入。真实会话里的注入留给 spec 的「加载行为对照」。
