# 规格：门禁的判断范围与非 Git 运行器（第一期）

Status: ready-for-agent

Plan: complex

**依据：** 椰椰在讨论区话题 `fable-gate-port` 的决定：#012 定决定单第 1 项为乙，#013 定第 2 至 7 项，其中第 7 项是「现在出第一期方案」。第一期的范围按合并单 #010「一致」第 2 条，并加上「采纳」第 1 条（复盘报告 2.3、3.4、3.5）。讨论区在仓库外，本机保留。复盘依据是 `.scratch/audit/261219-review-plugin-usage/report.md`（本机保留，未入库）。

**来源与关口：** 这份方案推翻 ADR 0045 决策 6 的「每条用户消息只拒绝一次」，也取代 ADR 0039 决策 4 的部分口径，所以按 `plan-gate.md` 属于复杂方案。盲写双轨没有走 agy 派发，所以本文件没有 `Gemini:` 行。双轨由三窗口讨论区完成：claude-2（#004）与 gemini 窗口（#005）各自盲写骨架，开题帖（#001）没有给出主代理的草案；之后两轮交叉回应，再由主代理合并（#010、#011）。椰椰 2026-12-19 决定不补派 agy 方案。

**与移植计划的关系：** 第二期把共用门禁核心移植过来，规格是 `.scratch/feature/261215-port-gate-core/spec.md`，要按 `gemini-advisor` 的 `559a1a9` 重写。第一期不碰共用核心。下面两项在本期定下，第二期沿用：工作区以启动目录为根（取代移植计划第 98 行「cwd 所在仓库的根」）；协调件清单（移植计划第 99 行）。

## 一、目标与范围

目标：
- 编辑关口按启动目录判断豁免。会话 `cd` 进子目录以后，协调件不再被误拒，交付物写入也不再漏检。
- 判断行出现之前，编辑关口一直拒绝写入。主代理不能再靠「被拒一次后直接重试」绕过判断行。
- 实现模式和审查差异在非 Git 目录里正常工作。实现模式的改动清单只含契约 Files 里的文件。
- 收尾关口按派发目录收齐待验收规格。
- GPT `worker` 的改动交 claude 车道的插件 `advisor` 验收（决定单第 2 项甲的审查方向部分）。

在范围：
- 编辑关口：以启动目录定根；补齐协调件清单；放宽判断行解析；取消首拒锁；排队消息算用户消息边界。
- 收尾关口：按派发目录收齐待验收规格（复盘报告第 5 节第 8 条）。
- 钩子启动器：不再每次启动解释器探测（复盘报告 3.5）。
- 运行器：实现模式按 `spec.files` 算摘要；带 `--files` 的审查按文件取差异；两个入口支持 `--help`；会话标题允许数字、括号和其他标点，多行时合并成一行，过长时截断，只在空白时改用 slug（复盘报告 2.3、3.4；椰椰 2026-12-19 补充）。
- 路由画像：GPT `worker` 的改动改由 claude 车道验收，并同步 ADR 0039 决策 4。
- 文档：运行时文档及中文孪生、`README.md`、`docs/manuals/7.3.0.html`、ADR 0048；版本号 7.2.0 改为 7.3.0。

不在范围：
- 共用门禁核心、编号分工表、`批准 P<n>`、获批分工表的闭环、`parse_commands()`：第二期。
- 决定单第 2 项甲的「表里每个编程单元都审」：要靠核心的闭环落地，第二期连同 ADR 0039 的第 3 层触发条件一起改。
- 决定单第 3 项（观察后怎么收紧）：第二期上线、复盘有结论之后再定。
- 复盘报告第 5 节第 5、6、7 条（全局 `CLAUDE.md`、`run-batch.mjs` 去留、ADR 0045 条件 7 抽查）：由椰椰处理或另行立项。
- 判断卡删减（复盘报告 3.1）、跨插件 `Stop` 误拦（4.3）、审查轮次计数（4.4）、回执随工作树消失（4.5）。
- 写成表格行的判断行：见第五节第 1 条风险。
- 省略标题时从目标截取标题（`gemini-advisor` 的 `deriveTitle`）：不移植。本插件靠写法建议要求每次派发都写标题，省略时用 slug。2026-12-12 以来本插件的 70 个车道会话里，56 个是中文标题，7 个是英文标题，7 个是 slug。下次复盘时，如果本插件的车道会话名仍常是 slug，再考虑移植 `gemini-advisor` 收紧后的版本。

复盘报告第 5 节第 9 条不做（椰椰 2026-12-19 决定）。这一条是：codex 车道写回执失败时保留待验收规格；派发时给规格加 `dispatch_id`。上个周期没有发生过。

## 二、分工表

```text
Unit: 钩子 who=worker dial=gpt-6.3-astra[medium] basis=钩子输入输出固定、与界面无关的成块逻辑改动（三个钩子文件和测试），委派默认第 1 条，codex 车道；改法和回归测试按第三节写进契约
Unit: 运行器 who=worker dial=gpt-6.3-astra[medium] basis=回执与规格格式固定的成块后端改动，委派默认第 1 条，codex 车道；对照 gemini-advisor 559a1a9 已过审的终版移植
Unit: 钩子的验收 who=advisor dial=opus-5-5[high] basis=决定单第 2 项甲：GPT worker 写的交 claude 车道的插件 advisor 审；用格内的 high 档，因为编辑关口作用于每个项目的每次交付物写入，判断出错会全面拦写或全面放行
Unit: 运行器的验收 who=advisor dial=opus-5-5[medium] basis=审查方向同上；改动照搬已过审的终版，用格内默认档
Unit: 决策记录与版本号 who=self basis=协调件：ADR 0048，ADR 0045 决策 6 与 ADR 0039 决策 4 的修订说明，两个版本字段
Unit: 文档与手册 who=worker dial=opus-5-5[medium] basis=运行时文档、路由画像、README 和 7.3.0 手册以验收后的差异和 ADR 0048 为依据；AGENTS.md 规定这类散文委派时走同模型派发，所以走 claude 车道的 crux 档
Unit: 文档与手册的验收 who=advisor dial=gpt-6.3-astra[medium] basis=SKILL.md 第 3 层：claude worker 写、claude 主代理验收，属于同家族的改动，交 GPT 跨厂商验收；走 dispatch.mjs --scene review
```

执行顺序：
0. 所有派发都用已安装的 7.2.0 插件目录 `~/.claude/plugins/cache/fable-advisor/fable-advisor/7.2.0/` 下的脚本，不用仓库 `plugin/scripts/` 下正在修改的脚本。
1. 钩子与运行器两个 `worker` 并行，共用仓库工作目录。`SKILL.md` 第 145 行的四个条件都满足：两边的 Files 不相交；测试都在临时目录和临时 `HOME` 里跑，没有共用的构建锁或输出目录，也没有版本控制操作；一边的验证不覆盖另一边的文件；期间不跑只读报告车道。7.2.0 的运行器按整树 `git status` 统计，所以两份回执的 `changed_files` 会混入对方的文件，这正是本期要修的缺陷。验收只看限定路径的差异。
2. 两个 `worker` 运行期间，主代理写 ADR 0048。
3. 每个 `worker` 交回后，主代理先按第 1 层核对回执和限定路径的差异，再派 `advisor` 验收。插件 `advisor` 只有 `Read`、`Grep`、`Glob` 三个工具，不能跑 `git diff`，所以主代理把限定路径的差异写成文件，放在本工作件的 `evidence/` 下交给它。
4. 两个代码单元都通过验收后，派「文档与手册」，交回后派它的验收。
5. 最后改版本号，跑「Batch checks」一节的批次检查。

## 三、各单元的契约要点

### 3.1 钩子

Files：`plugin/hooks/edit-gate.py`、`plugin/hooks/receipt-gate.py`、`plugin/hooks/hooks.json`、`tests/test_edit_gate.py`、`tests/test_receipt_gate.py`、`tests/test_hook_launcher.py`（新建）。

改动：
1. **启动目录。** 读会话记录（`transcript_path`）开头，第一条带非空字符串 `cwd` 的记录给出启动目录。不使用 `CLAUDE_PROJECT_DIR`，因为它在钩子环境里的取值没有实测过。核实结果：WSL 侧 746 个会话文件、Windows 侧 1,854 个，第一条 `cwd` 都对应会话的项目目录，其中 Windows 有 3 个只差盘符大小写；另有 2 个 Windows 文件前 400 行没有 `cwd`。所以比较一律不分大小写，沿用现有的 `windows_path` 规范化。读不到启动目录时，回落到现规则，即以钩子输入的 `cwd` 为根。
2. **定根的三种情况。** 相对路径先按钩子输入的 `cwd` 解析。目标在启动目录下时，以启动目录为根。目标在启动目录外、但在当前 `cwd` 下时，以当前 `cwd` 为根。两者之外的路径按工作区外豁免。现有的 `/tmp`、会话计划、项目记忆、`scratchpad`、`temp` 豁免不变。根因在 `edit-gate.py:222`，那一行把钩子输入的 `cwd` 直接传给 `exempt_path`（`:46-61`）。
3. **协调件清单。** 在 `.scratch/`、`.memory/`、`.fable-advisor/`、`.trellis/` 之外，加上 `.agent-discuss/`、`docs/adr/`、`docs/agents/`，以及根目录下的 `CONTEXT.md`、`AGENTS.md`、`CLAUDE.md`。根目录文件只认根下的那一个，`src/CLAUDE.md` 仍要检查。
4. **放宽判断行解析。** 照 `gemini-advisor` 提交 `e113774` 的 `unit_rules.py` 移植（`UNIT_LINE_PREFIX_RE`、`UNIT_FIELD_RE`、`_split_unit_fields`）：
   - `Unit:` 前可以有列表标记（`-`、`*`、`+`、`1.`、`1)`），整行可以用反引号包住；
   - 字段的顺序不限，各字段之间的空格数不限，每个字段取第一次出现；
   - 字段集合是 `who`、`basis`、`dial`，其他 `key=value` 写法归入前一个字段的值；
   - 成立的条件：名称非空，`who` 的第一个词是 `self`、`explorer`、`worker`、`advisor` 之一，`basis` 非空。只读判断仍按现有的 `READONLY` 正则检查 `basis`。
   代码块里的行照旧计入（`e113774` 跳过代码块，这一点不移植）。2026-12-12 以来两侧主会话的普查：严格格式 168 行；新规则另外接受 46 行，包括反引号包裹、列表标记、字段之间多个空格、中间夹 `dial=` 或 `files=` 的写法。
5. **取消首拒锁。** 删除 `create_once` 和 `~/.fable-advisor/edit-gate/` 标记文件（`edit-gate.py:190-213`、`:230-241`）。判断范围内没有合格判断行时，每次写入都拒绝。下面三条保持不变：
   - `AskUserQuestion` 的回答和 `ExitPlanMode` 的结果开始新的判断范围；
   - 和写入同在一条助手消息里的判断行，钩子看不到；
   - 拒绝信息带完整的判断行语法。
6. **排队消息算边界。** 下面三个条件同时满足的记录，按一条真人用户消息处理：`type == "attachment"`、`attachment.type == "queued_command"`、`attachment.origin.kind == "human"`。两侧各取最近 200 个会话文件核实：这样的记录 151 条，都带 `humanTurn: true`。`origin.kind` 为 `peer` 的 20 条（跨会话消息，包括讨论区的提醒）和 `task-notification` 的 453 条不算边界。现状是 `TranscriptScope` 只读 `user` 和 `assistant` 两类记录（`edit-gate.py:134`）。
7. **收尾关口按派发目录收齐。** 下面几个目录各查一遍 `.fable-advisor/pending/`，查法和现在一样，按规范化后的真实路径去重：
   - 钩子输入的 `cwd`；
   - 启动目录；
   - 会话记录里每次运行器 Bash 调用的目录。运行器调用指命令含 `dispatch.mjs`、`run-codex.mjs`、`run-agy.mjs` 或 `run-batch.mjs`。有 `--cwd` 时取它的值，相对路径按那条调用记录自己的 `cwd` 解析；没有时取那条记录的 `cwd`。
   只对含运行器脚本名的行做 JSON 解析，长会话记录也不会拖慢收尾。会话记录读不到时，只查钩子输入的 `cwd`，与现状相同。给出的续跑命令用规格所在的目录。参考 `gemini-advisor` `559a1a9` 的 `gemini_adapter.py`：`_cli_dispatch`（第 94 行）、`_dispatch`（第 109 行）、`_runner_evidence`（第 338 行）。
8. **启动器。** `hooks.json` 的 7 条命令改为用 `command -v` 依次找 `py`、`python3`、`python`，不再每次先跑 `-c 'pass'`。找到的路径在 `WindowsApps` 目录下时，先探测一次能否运行，失败就试下一个，因为 Windows 的应用商店占位程序也叫 `python3`、`python`，它能被找到，却不能运行。`py` 放在第一位。三个都不可用时，沿用现有的放行分支和提示。`hooks.json` 的 `description` 和编辑关口的 `statusMessage`（现为「Checking first write」）改为描述一直拒绝。

回归测试。每条都要在旧代码上失败，最后两条测启动器：
- `cwd` 为 `<根>/.scratch/x` 时写 `<根>/.scratch/x/a.md`，范围内没有判断行，放行。
- `cwd` 为 `<根>/a` 时写 `<根>/b/c.ts`，拒绝。
- `cwd` 为启动目录外的 `<兄弟>` 时写 `<兄弟>/src/d.ts`，拒绝。
- 会话记录没有任何 `cwd` 时按现规则判断。
- 新增的协调路径放行；`docs/zh/x.md` 和 `src/CLAUDE.md` 仍检查。
- 同一范围里连续两次没有判断行的写入，两次都拒绝。之后的消息补上判断行，放行。
- 四种宽松写法放行；`who=bogus` 和空 `basis` 仍拒绝。
- 判断行之后来了一条人工排队消息，再写入，拒绝；`peer` 和 `task-notification` 附件不切分范围。
- 问答之后没有重写判断行，拒绝（现有行为）。
- 收尾关口：`--cwd` 指向的目录里有缺回执的待验收规格，钩子输入的 `cwd` 在别处，拦住；同样情形下会话记录读不到，放行；`cwd` 漂移后，启动目录里的待验收规格也能找到。
- `tests/test_hook_launcher.py`：用 `sh -c` 逐条运行 `hooks.json` 的命令。`WindowsApps` 目录里放一个会以非零退出的 `python3` 占位程序，`python` 是真解释器时，钩子用真解释器运行；只有占位程序可用时，钩子按放行分支退出。

Verification：`python3 tests/test_edit_gate.py`、`python3 tests/test_receipt_gate.py`、`python3 tests/test_hook_launcher.py`、`python3 tests/test_shipped_wording.py`，以及 `python3 -c "import json; json.load(open('plugin/hooks/hooks.json'))"`。

约束：只用标准库；不新增钩子；`route-gate.py`、`plan-gate.py`、`session-start.py`、`subagent-start.py` 的行为不变；钩子出错时照旧放行。启动目录的读取在两个钩子里各写一份，不新建共用模块：两份没有到抽取共用代码的门槛。`edit-gate.py` 读会话记录要用内置的 `open()`，因为「Batch checks」第 2 条的回放脚本靠替换它来供给会话记录。

### 3.2 运行器

Files：`plugin/scripts/runner-common.mjs`、`plugin/scripts/run-codex.mjs`、`plugin/scripts/dispatch.mjs`、`plugin/scripts/run-agy.mjs`、`tests/test_runner_contract.py`、`tests/test_dispatch.py`、`tests/test_runner_lifecycle.py`、`tests/test_agy_runner.py`。

改动：
1. **实现模式按文件摘要判断。** 车道运行前，以及验证跑完后，对 `spec.files` 里每个文件的原始字节算 SHA-256：
   - 目录项递归展开，跳过 `.git` 和 `.fable-advisor`；
   - 不存在的文件记为 `<deleted>`；
   - 路径越出 `--cwd` 时报错。
   `changed_files` 是前后摘要不同的路径，相对 `--cwd`，用正斜杠。`spec.files` 非空、又没有任何变化时判 `no_diff`。读文件失败时判 `git_status_failed` 并写明原因；这个名称为了回执兼容而保留。实现模式不再调用 `git status`，回执里的 `dirty_baseline` 在实现模式恒为 `null`。参考 `gemini-advisor` `559a1a9` 的 `runner-common.mjs:232-302` 和 `run-codex.mjs:855-920`。现状在 `run-codex.mjs:719`、`:744`、`:764-770` 和 `runner-common.mjs:235-242`。
2. **报告模式不变。** 它仍按整树 `git status` 判 `unexpected_diff`，`dirty_baseline` 的语义不变，ADR 0018 决策 1 和 ADR 0019 继续有效。`run-codex.mjs:757` 的 `shortcut:` 注释删去涉及实现模式的触发条件。实现模式另加一条 `shortcut:` 标记：
   - 上限：车道写到 Files 之外的文件，回执看不到；
   - 替换条件：验收发现一次回执漏掉的 Files 外写入。
3. **审查差异按文件取。** 派发带 `--files` 时，`dispatch.mjs` 对每个文件向上找最近的 `.git`：
   - 文件在基准提交（`--diff` 的值，默认 `HEAD`）里被跟踪时，取 `git diff <基准> -- <文件>`；
   - 未跟踪、仓库没有 `HEAD`、不在 Git 里或在仓库外的文件，附全文；
   - 二进制文件写一行说明，非 UTF-8 的文件写编码说明；
   - 显式的 `--diff` 基准在文件所在的仓库里不存在时，派发失败，沿用现有的报错。
   不带 `--files` 时保持现状：在 Git 里取整树差异；不在 Git 里时附现有的说明，并提示可以传 `--files` 附上全文。现状只有整树一种取法，在 `dispatch.mjs:259-261` 和 `runner-common.mjs:583`。这样做是因为 2026-12-05 以来两侧 43 次审查派发里有 16 次没带 `--files`，强制要求它会改变现有用法。参考 `gemini-advisor` `559a1a9` 的 `runner-common.mjs:326-407`。大小限制和临时文件的处理沿用现有的 `DIFF_LIMIT`。
4. **`--help`。** `dispatch.mjs --help` 打印参数和场景列表，`run-codex.mjs --help` 打印参数，都以 0 退出，不写待验收规格。现状是两处都把它当未知参数报错（`dispatch.mjs:36`、`run-codex.mjs:80`）。
5. **标题规则放宽。** 椰椰 2026-12-19 补充：会话标题里有数字或括号就被拦，没有道理。之后椰椰在问答框里选定：多行合并、超长截断。标题从此不拦派发，`--title` 和规格里的 `title` 按下面的规则处理：
   - 数字、括号和其他标点、符号都允许，词数和汉字数不再限制；
   - 换行（`\r`、`\n`、U+2028、U+2029）连同两侧的空白换成一个空格；
   - 合并后超过 80 个字符（按 Unicode 码点计）时，取前 79 个字符加「…」；
   - 合并后为空白时，改用规格的 slug。
   做了后三种处理之一时，在标准错误输出写一行说明。回执字段不变。80 个字符的上限取自 `gemini-advisor` `559a1a9` 的 `validateTitle`（`runner-common.mjs:51-55`）；那边对多行、超长和空白报错，这里改为处理后照常派发。涉及 `dispatch.mjs:68`、`run-codex.mjs:182`、`run-agy.mjs:81` 和 `runner-common.mjs:55-68`。

回归测试。每条都要在旧代码上失败，最后一条守住现有行为：
- 非 Git 临时目录里的实现模式，车道改了 Files 里的文件：判 `complete`，`changed_files` 只有这个文件。旧代码判 `git_status_failed`。
- Git 仓库里，Files 外已有未提交改动，车道什么也没改：判 `no_diff`，`changed_files` 为空。
- 车道在 Files 列出的目录里新建文件：它出现在 `changed_files` 里。
- 非 Git 目录里带 `--files` 的审查派发：每个文件的全文都附上。
- Git 仓库里带 `--files` 的审查派发，一个已跟踪的改动加一个未跟踪的新文件：前者是差异，后者是全文。
- `dispatch.mjs --help` 与 `run-codex.mjs --help`：退出码 0，标准输出有用法，没有写待验收规格。
- 含数字和括号的 `--title`（例如「修复登录 (v2) 第 3 步」）：派发照常进行，提示词第一行是 `[车道] ` 加原标题。
- 含换行的 `--title`：派发照常进行，会话名里的换行变成一个空格。
- 超过 80 个字符的 `--title`：会话名是前 79 个字符加「…」。
- 只有空白的 `--title`：会话名用 slug。
- 以上三种情况，标准错误输出都有一行说明。
- 规格里含数字或标点的 `title` 交给 `run-codex.mjs` 和 `run-agy.mjs`：不再判 `spec_invalid`。`test_runner_contract.py:1597` 的 `invalid_titles` 和 `test_dispatch.py:286` 按新规则改写。
- 报告模式的现有用例（`case_dirty_baseline` 里的报告模式断言）照旧通过；实现模式的 `dirty_baseline` 断言改为 `null`。

Verification：`python3 tests/test_runner_contract.py`、`python3 tests/test_dispatch.py`、`python3 tests/test_runner_lifecycle.py`、`python3 tests/test_agy_runner.py`、`python3 tests/test_shipped_wording.py`、`node --check` 四个脚本。

约束：
- 只用 Node 内置模块，不加依赖；
- 回执字段名不变；
- `runner-common.mjs` 现有的导出仍供 `run-agy.mjs`、`run-batch.mjs` 使用，不改它们的行为；
- Windows 路径处理不退化；
- agy 车道只用于报告，不涉及实现模式。

接口变化：`changed_files` 在实现模式里只含 Files 内内容有变化的文件；实现模式的 `dirty_baseline` 为 `null`；两个入口多了 `--help`；标题规则放宽，原来合法的标题仍然合法。前两项属于不兼容的运行器字段，按 `plugin-release.md` 升次版本号。

### 3.3 验收

- 两个 `advisor` 都由 `Agent` 工具派出，走 claude 车道：钩子用 `fable-advisor:advisor-h`，运行器用 `fable-advisor:advisor-md`，`model` 都是 `opus`。首行分别是 `Route: role=advisor tier=mainstay dial=opus-5-5[high]` 和 `Route: role=advisor tier=mainstay dial=opus-5-5[medium]`。
- 输入：本节的契约、`worker` 的回执（含验证输出），以及主代理写入 `evidence/` 的限定路径差异文件。
- 发现按 `SKILL.md` 的规则分级，只有 `blocking` 进入返工。同一份契约最多审两轮；第二轮仍有 `blocking` 时，主代理停下，交椰椰决定。
- 钩子单元交回后，主代理在本机用 `evidence/replay_edit_gate.py` 重放上个周期的会话，作为第 1 层的补充证据，即「Batch checks」第 2 条。会话记录留在原处，只把计数写进本文件。

### 3.4 决策记录与版本号（主代理）

- ADR 0048：记录本期的决定，以及讨论区为第二期定下的事项（选项 2 放在宿主层、批准口令、批准来源、正本可改的范围、共用核心的上限、观察窗口、决定单第 1、2 项）。给第二期的事项注明「第二期落地」。
- ADR 0045 决策 6、ADR 0039 决策 4：各加一段带日期的修订说明，指向 ADR 0048。
- ADR 0034 决策 3、4 与 ADR 0044 决策 2（标题的长度上限和字符边界）：同样加修订说明。标题不再拦派发：多行合并、超长截断、空白改用 slug；ADR 0034 决策 4 列的禁写项改为椰椰给的写法建议（中文 6 到 14 个字，写明对象和动作，不带路径和英文样板词）。依据是椰椰 2026-12-19 的补充和问答框里的选择。
- `CONTEXT.md:78`：「首次写入由 `edit-gate.py` 每条用户消息至多拒一次」改为一直拒绝。
- 两个版本字段：7.2.0 改为 7.3.0。

### 3.5 文档与手册

Files：
- `plugin/skills/orchestration/runners.md`：第 11 行改写实现模式的改动检测；第 28 行改写标题规则（允许数字和标点；多行合并成一行；超过 80 个字符时截断；空白时改用 slug）；同一条的写法建议换成椰椰给的格式：每次派发都写标题；用用户的语言，中文 6 到 14 个字；写明对象和动作，顺序不限；不带文件路径，不带「Independently review」这类英文样板词；例子是「说明书事实与结构复核」「页面补丁移植与适配」「排查侧边栏吸顶失效」。这是写法建议，运行器不检查；写明 `dirty_baseline` 和 `--help`；
- `plugin/skills/orchestration/plan-gate.md`：派发命令处补 `--help`，写明带 `--files` 时按文件取差异、不在 Git 里时附全文；「Tier 3 acceptance: the plugin `advisor`'s receipt, usually `--scene review`」一句补上 GPT `worker` 的改动改走 claude 车道；
- `plugin/skills/orchestration/SKILL.md`：
  - 第 3 层的「`dispatch.mjs --scene review` sends it」补上：GPT `worker` 的改动由 `Agent` 工具派 claude 车道的 `advisor`，它的最终回复就是判词，没有回执文件；
  - 第 3 层补一句：claude 车道的 `advisor` 只能读文件，不能跑命令，要把限定路径的差异写成文件交给它；
  - 第 1 层补一句：不在 Git 里时，读 Files 里的文件本身；
- `plugin/skills/orchestration/routing-profile.md`：「Advisor mapping」里，GPT `worker` 改动的验收形状改为 `mainstay` 的 `opus-5-5[medium]`，走 claude 车道；高风险文件改为 `crux` 的 `opus-5-5[xhigh]`；自写和 Claude `worker` 的改动仍是 `gpt-6.3-astra[medium]` 和 `gpt-6.3-astra[high]`；声明日期改为 2026-12-19；
- 以上四个文件的 `docs/zh/` 孪生；
- `README.md`：第 62 行的标题规则；第 112 行编辑关口的段落（一直拒绝、启动目录、新的协调路径、排队消息）；报告模式与实现模式回执的段落；7.3.0 的升级说明；
- `docs/manuals/7.3.0.html`。

依据：验收通过的两份差异、ADR 0048、本规格。

Verification：`python3 tests/test_zh_mirror.py`、`python3 tests/test_shipped_wording.py`、`python3 tests/test_routing_profile_parity.py`、`python3 tests/test_context_budget.py`、`python3 tests/test_gate_list_parity.py`、`python3 tests/test_doc_hygiene.py`。

验收：主代理先按第 1 层核对，再用 `dispatch.mjs --scene review --files <本单元的 Files>` 派 GPT 验收。`SKILL.md` 第 3 层把同家族的改动列为触发条件，这一单元由 claude `worker` 写、claude 主代理验收，所以适用。

## 四、合并记录（只列第一期相关部分）

### 一致

- 分两期。第一期不碰共用核心。1.2.0 已在 `gemini-advisor` 提交为 `559a1a9`，第一期的运行器直接对照它的终版。
- 编辑关口以启动目录为根，取会话记录第一条带 `cwd` 的记录；先放宽解析，再取消首拒锁；排队消息和问答答案之后都要重写判断行。
- 运行器的实现模式只对 `spec.files` 算摘要；审查差异按文件取，非 Git 附全文；收尾关口按派发目录收齐待验收规格。核心闭环要用的回执字段（`plan_id`、`unit_names`、`review_frozen_at`、`review_sha256`）留到第二期。
- 小改不加新字段，门禁不按文件数或行数拦。
- 没有判断行的写入当场拦。

### 采纳

- 来自 gemini（#005）：顺带做复盘报告 2.3、3.4、3.5。理由：改动独立，不依赖 1.2.0。
- 来自顾问审阅（主代理合并后）：报告模式不改；钩子启动器对 `WindowsApps` 路径先探测；不带 `--files` 的审查保留整树差异。理由分别见第三节 3.2 第 2 条、3.1 第 8 条、3.2 第 3 条。

### 排除

- 照搬 1.2.0、审查一律要求 `--files`：2026-12-05 以来 16/43 次审查派发没带 `--files`。
- 照搬 1.2.0、报告模式也改用摘要：合并单只要求实现模式；报告模式在非 Git 目录里本来就不判 `git_status_failed`（ADR 0019），改它还要连带取代 ADR 0018 和 0019。
- 用 `CLAUDE_PROJECT_DIR` 取启动目录：钩子环境里的取值没有实测；会话记录的取法已经在两侧核实。
- 移植 `e113774` 时一并跳过代码块里的行：现行为计入这些行，跳过会收紧判定，讨论里没有人提出。

### 分歧

第一期没有未决分歧。决定单第 3 项（收紧路径）留到第二期复盘之后。

## 五、风险

1. **一直拒绝遇到不认的写法。** 2026-12-12 以来有 26 行判断行两种解析都不认：约 6 行写成表格行，1 行全角括号紧贴 `basis=`，其余是别的插件的字段写法、缺 `who=` 的行或正文里引用的例子。只写了这类判断行的主代理，会一直被拒，直到写出一行合格的判断行；拒绝信息带语法。第二期移植核心的三列分工表解析之后，表格行就能识别。
2. **Files 之外的写入不进回执。** 实现模式的回执只反映 Files。在 Git 里，第 1 层验收的 `git status --porcelain -- <Files>` 和限定路径差异照旧；不在 Git 里时，验收方直接读文件。本期加 `shortcut:` 标记，写明替换条件。
3. **接口变化。** `changed_files` 的含义变了，实现模式的 `dirty_baseline` 恒为 `null`，所以升次版本号 7.3.0；`README.md` 和 `runners.md` 同步。
4. **Windows 启动器。** 只有 `py` 不在时，才会碰到应用商店占位程序；这时先探测，再决定用不用。椰椰的 Windows 侧 `py` 排第一，能找到。没有自动测试能覆盖 Windows 的 Git Bash，所以「Batch checks」第 4 条在两侧逐个触发钩子。
5. **一直拒绝的代价。** 按复盘报告 2.2 的推算，每个周期约多写 11 行判断行（推断）。判断行和写入在同一条消息里时仍会被拒一次，与现状相同。
6. **旧标记文件。** `~/.fable-advisor/edit-gate/` 不再使用。7.3.0 手册写明可以删除；钩子不再清理它。
7. **非 Git 的多仓库工作区。** 启动目录不是 Git 仓库、下面有几个子仓库时，子仓库自己的 `.scratch/` 不再豁免，因为以启动目录为根时，路径的第一段是子仓库名。上个周期的回放里没有这种写入，所以列为已知缺口，本期不改设计。

## 六、发版

提交、推送和两侧更新都要椰椰另行批准（`docs/agents/plugin-release.md`）。各单元通过验收、「Batch checks」第 1 至 3 条通过之后，主代理汇报结果并请椰椰批准发版。

## Batch checks

1. WSL 全量测试：`tests/test_*.py` 全部运行，输出写入 `evidence/`。覆盖钩子、运行器、文档与手册三个单元；三个单元都通过验收后由主代理运行。结果：通过。重跑 17/18，暂存之后 `test_doc_hygiene.py` 8/8 通过（2026-12-19 最后一次修改落地后重跑，输出 `evidence/wsl-full-tests.log`，本机路径已换成 `~`）。首跑时 `test_batch_scheduler.py` 也失败：它用标题「Title 1」构造非法规格，新标题规则下这份规格合法；运行器契约漏列了这个兄弟测试，主代理改用未知键构造非法规格。`test_doc_hygiene.py` 失败只因为四条旧 ADR 的八处追记链接指向未跟踪的 ADR 0048；ADR 0048 自己又链接本方案和移植计划，两份 spec 也未跟踪，所以暂存时三者要一起暂存。
2. 回放：用新的 `edit-gate.py` 重放上个周期 41 个会话的写入，主代理在本机运行，只记计数。脚本是本工作件的 `evidence/replay_edit_gate.py`，会话记录的根目录由参数传入，脚本里没有本机路径。
   - 基线（2026-12-19 用 7.2.0 的 `edit-gate.py` 运行，已完成）：41 个会话；豁免或已批准 236 次，检查 327 次；拒绝 29 次；合格 121 次；只靠锁放行 177 次。与复盘报告 2.2 的数字一致。
   - 预期（数字取自复盘报告 2.1、2.2）：85 次漂移写入改为豁免；漏检的写入恢复检查，按扩充后的清单是 5 次；只靠锁放行的 177 次里，路径误拒和新增协调路径的 26 次改为豁免，只差宽松格式的 1 次改为放行，其余 150 次改为拒绝。排队消息成为边界以后，原本合格的 121 次里可能有一部分改为拒绝，所以拒绝数超过 150 不算失败；记下实际数字，逐类说明。在钩子单元通过验收后运行。结果：已运行（2026-12-19，钩子单元验收后，含主代理的三处小修）。
   - 回放脚本的输出：41 个会话；豁免或已批准 323 次，检查 240 次；拒绝 172 次；合格 68 次；只靠锁放行 0 次。
   - 逐次写入的新旧对照（旧判定 → 新判定）：豁免 → 豁免 231；豁免 → 无判断行 5（漏检的写入恢复检查，与预期一致）；无判断行 → 豁免 39（漂移误拒与新增协调路径）；无判断行 → 无判断行 167（一直拒绝）；合格 → 豁免 53（原本合格的漂移写入和协调件写入）；合格 → 合格 68。没有「合格 → 无判断行」，所以排队消息边界在这个周期没有让合格的写入改为拒绝。没有「无判断行 → 合格」：预期中只差宽松格式的 1 次没有复现，原因未查。
   - 新增豁免共 92 次（39 加 53）。预期的分项（漂移写入 85 次；只靠锁放行中改为豁免的 26 次）按复盘报告分类，对照按新旧判定分类，两者没有逐次对齐。
3. Windows 侧测试：`tests/test_runner_lifecycle_windows.cjs`、`tests/test_batch_lifecycle_windows.cjs`。主代理从 WSL 调 Windows 的 `node` 运行；路径不通时请椰椰在 Windows 侧运行。时间与第 1 条相同。结果：通过（2026-12-19，钩子与运行器两个单元验收后、含主代理三处小修；「文档与手册」单元不改这两个测试覆盖的文件）。两个测试都以 0 退出，输出在 `evidence/windows-*.log`。
4. 两侧实机冒烟：发版并更新、重启之后进行。由主代理执行，排队消息一项需要椰椰配合。结果：7.3.0 没有装到两侧，这一条没有运行；7.4.0 发版时并入它的冒烟（`.scratch/refactor/261220-shrink-function-surface/spec.md`「Batch checks」第 6 条）。逐项去向：
   - 钩子各触发一次：7.4.0 删除了编辑关口、收尾关口和两处路由门，这一项改由 7.4.0 第 6 条的第一项（四个钩子各触发一次）代替；
   - `cd .scratch/x` 之后写入、连续两次无判断行写入被拒、插入消息使旧判断行失效：这三项检查的是编辑关口，7.4.0 把它改成只提醒一次的判断行提醒，三项随之失效；
   - 非 Git 目录里实现模式的派发、非 Git 目录里带 `--files` 的审查派发：仍然适用，结果按 7.4.0 第 6 条的运行结果记在下面。
   原检查项：
   - 每个钩子在两侧各触发一次：会话开始注入判断卡、编辑关口、收尾关口、运行器命令过路由门、`Agent` 过路由门、子代理开始；
   - `cd .scratch/x` 之后写 `.scratch/x/a.md`，放行；
   - 连续两次没有判断行的写入，都被拒绝；
   - 主代理工作时椰椰插入一条消息，旧判断行失效；
   - 非 Git 目录里实现模式的派发得到 `complete`；
   - 非 Git 目录里带 `--files` 的审查派发附上全文。

## Comments

### 2026-12-19 — 方案初稿

- 椰椰在讨论区 #013 定决定单第 7 项「现在出方案」，主代理据此写出本方案，等椰椰批准。
- 椰椰在问答框里的回答：方案「先暂停，我还有些要补充进来的内容」；复盘报告第 5 节第 9 条不做；不补派 agy 方案。方案等椰椰补充之后修订，再请批准。
- 椰椰补充第 1 条（原话）：「会因为会话标题里有数字/括号导致被拦，这个我认为是没道理的」。并入运行器单元，见 3.2 第 5 条。椰椰在问答框里另选「合并或截断」：多行合并成一行，超过 80 个字符截断，只有空白标题改用 slug。标题从此不拦派发。
- 椰椰补充第 2 条（原话）：「6–14个字的简短中文标题（“对象 + 动作”，不带文件路径、不带 Independently review 这类英文样板词）」，例子是「说明书事实与结构复核」「页面补丁移植与适配」「排查侧边栏吸顶失效」。并入文档单元，作为 `runners.md` 的写法建议，运行器不检查。第三个例子是动作在前，所以写法建议不规定顺序。
- 现状统计（2026-12-12 起两侧 codex 会话记录里的车道会话，两个插件都用 `[车道]` 前缀）：共 133 个。中文标题 59 个，其中 49 个已在 6 到 14 个字之间，7 个更短，3 个更长。英文标题 65 个，常见开头是 review、final、p1、round、independently。另有 9 个是 slug 样式。按提示词开头的前言区分插件：本插件 70 个（中文 56、英文 7、slug 7）；`gemini-advisor` 63 个（中文 3；以「…」结尾的截取标题 5 个；超过 40 个字符的英文标题 30 个，长度超过截取上限，只能是主代理自己写的；40 个字符以内的英文标题 23 个；slug 2 个）。
- 椰椰告知（2026-12-19）：`gemini-advisor` 仓库将收紧 `deriveTitle()` 兜底，剥离常见英文样板开头（如 Independently review、Please review、Re-verify），截断上限从 40 字压到 24 字，同步更新运行器与 MCP 测试。本插件不受影响，第一期范围不变。
- 椰椰表示暂时没有其他补充。

### 2026-12-19 — 批准；交接给新会话开工

- 批准：主代理问「现在批准开工吗？」，椰椰答（原话）：「本轮会话已经比较长了，我新开了一个会话，你交接给它开工」。这是对本方案的批准，第一期在新会话里执行。提交、推送和发版仍要椰椰另行批准（第六节）。
- 已完成：本方案和椰椰的两条补充；移植计划 `.scratch/feature/261215-port-gate-core/spec.md` 的 Comments 里新增「2026-12-19 — 讨论区的决定；第一期拆出」；`evidence/replay_edit_gate.py` 和它的基线（「Batch checks」第 2 条）。派发和交付物的改动都还没有开始。
- 下一步：按第二节的执行顺序，从第 0、1 步开始。派发和验收之前，先加载 `fable-advisor:orchestration`。按 3.1、3.2 写两份交付契约，用 7.2.0 的运行器并行派出两个 GPT `worker`。它们运行期间，主代理写 ADR 0048（第 2 步）。
- 方案正文没有写的事实：
  - 已安装的 7.2.0 运行器仍按旧规则检查标题（`runner-common.mjs:55-68`）：标题含数字、标点、符号或换行，或者中文超过 12 个字（不计空白），派发就被拒绝。本期的派发标题要符合旧规则。
  - 7.2.0 的实现模式不因工作区已有改动而拒绝运行，只判报告模式的 `unexpected_diff`（`run-codex.mjs:758`）。工作区里另有 `.gitignore` 的改动和若干未跟踪文件，都与本期无关；它们和另一个 `worker` 的文件都会混进回执的 `changed_files`。验收只看限定路径的差异。
  - 提交时只暂存本期的路径，不用 `git add -A` 或 `git add .`。
  - 回放命令在仓库根目录运行。`--since` 和 `--until` 的默认值就是上个周期。基线把 `--gate` 指向 `~/.claude/plugins/cache/fable-advisor/fable-advisor/7.2.0/hooks/edit-gate.py`，用时约 21 秒。钩子单元通过验收后，用下面这条命令跑新代码：

    ```text
    python3 .scratch/fix/261219-repair-gate-scope-and-non-git-runners/evidence/replay_edit_gate.py --gate plugin/hooks/edit-gate.py --root ~/.claude/projects --root "$(ls -d /mnt/c/Users/*/.claude/projects | head -1)"
    ```

  - 对照用的 `gemini-advisor` 仓库在本仓库的同级目录 `../gemini-advisor`。`559a1a9` 是 1.2.0，`e113774` 是宽松判断行解析。那个仓库只读，不改。
  - 讨论区话题 `fable-gate-port` 仍开着，由交接前的会话以 `claude` 标签开题并驱动。椰椰说话题结束时，才把值得保留的内容写进正式文档，再运行 `end`。
  - 隐私：仓库文件、讨论区帖子和回复里，不写本机用户名、公司和客户名、个人项目名、邮箱和本机绝对路径。回放只记计数。提交前通读本期写的每个文件。

### 2026-12-19 — 执行进度（新会话）

- 钩子单元：codex 车道 `gpt-6.3-astra[medium]` 交回 `complete`，回执 `46eb8fc3…`。第 1 层核对通过；claude 车道 `advisor` `opus-5-5[high]` 判 ACCEPT，无阻断项。
- 运行器单元：codex 车道 `gpt-6.3-astra[medium]` 交回 `complete`，回执 `e6eb9f18…`。第 1 层核对通过；claude 车道 `advisor` `opus-5-5[medium]` 判 ACCEPT，无阻断项。
- 验收发现的定级与处理：
  - 主代理自修三处 suggestion：编辑关口的 `statusMessage` 改为中性的检查说明；收尾关口遇到 `--cwd "$(pwd)"` 这类 shell 展开时改用那条记录的 `cwd`（补测试，旧代码上退出码 0、新代码上 2）；`dispatch.mjs` 恢复「`--title` 后的值不能以 `--` 开头」的检查（补测试）。这三处是主代理自写，并入「文档与手册」单元的 GPT 验收。
  - 只列不修：审查派发的 `--files` 写目录时会附上被 Git 忽略的文件（suggestion，方案没有规则）；没有 `cwd` 的超长会话记录读得慢；`py` 已装而 Python 未装时钩子报错退出；只取命令里第一个运行器名；父路径是普通文件时 `nearestRepository` 抛堆栈错误；超时后第二次摘要失败会覆盖错误类别（以上 rare）。
- ADR 0048 已写；ADR 0045、0039、0034、0044 加了状态回指和「2026-12-19 追记」；`CONTEXT.md` 的「方案拍板」已改。版本号未改。
- 「文档与手册」单元已派出：claude 车道同模派发 `opus-5-5[medium]`。
- 未暂存、未提交。

### 2026-12-19 — 文档单元验收到第二轮，停下交椰椰决定

- 「文档与手册」单元：claude 车道同模派发 `opus-5-5[medium]` 交回；五项检查通过，`test_doc_hygiene.py` 待暂存。worker 指出 `agy-lane.md:3` 与新的验收方向矛盾，主代理改了它和中文孪生。两个版本字段已改为 7.3.0。
- GPT 验收（`gpt-6.3-astra[medium]`，会话 `01a29043…`）第一轮判 ACCEPT-WITH-REWORK：两条 blocking（手册里 `--cwd` 的 shell 展开回落没写；编辑关口漏写获批方案也放行），一条 suggestion（改动清单漏列 `agy-lane.md`）。主代理改了手册里的五处和清单。主代理自写的三处代码小修，审阅方判为正确。
- 第二轮（续用同一会话）判 ACCEPT-WITH-REWORK：前三处修订正确；手册另外三处（约第 1330、1415、1572 行）仍把判断行写成唯一的放行条件，是同一个问题。按 `SKILL.md`「Review rounds」，第二轮仍有 blocking，主代理停下，交椰椰决定。
- 全量测试首跑见「Batch checks」第 1 条。隐私检查：本期写过的文件 0 条命中（模式只在交接消息里，未入库）。
- 椰椰在问答框里选「我补三处，不再送审」：主代理在手册三处补上「没有获批方案时」，grep 确认手册里不再有把判断行写成唯一放行条件的句子。这三处没有经过第三轮审阅。
- 全量测试重跑：17/18 通过，见「Batch checks」第 1 条。隐私检查重跑：0 条。
- 状态：等椰椰批准暂存、提交、推送和两侧更新（第六节）；之后做「Batch checks」第 4 条的两侧实机冒烟。
- 椰椰 2026-12-19：停在提交之前，先不推送、不更新两侧插件，因为还有其他会话在跑。主代理也没有暂存：别的会话在本仓库提交时，会把已暂存的文件一起带走。暂存时要一并暂存移植计划目录 `.scratch/feature/261215-port-gate-core/`，否则 ADR 0048 的链接让 `test_doc_hygiene.py` 失败；这个目录入不入库，还要椰椰确认。
- 椰椰 2026-12-19 批准暂存并提交（不推送）。按名字暂存本期路径，连同移植计划目录。`evidence/` 下的两份 `.diff` 和日志按工作件规范只留在本机、不入库，因为 `test_doc_hygiene.py` 不允许跟踪这类附件。推送和两侧更新仍等椰椰批准。
