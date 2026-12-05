# 01 — 判断卡、开场注入钩子、回执门提示语

Status: ready-for-agent

上游：[spec](../spec.md)；[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 1–10、15、19、20 有约束力。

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

（待填）

## Comments
