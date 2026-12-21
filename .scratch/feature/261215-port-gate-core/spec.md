# 规格：移植门禁核心到 fable-advisor（第 3 步）

Status: wontfix

Plan: complex
Gemini: 5c110f391f478416a3bb412a18745cb5e86414a7dbdb3bfa44e648662c646f75

**依据：** `gemini-advisor` 仓库 `.scratch/gate-enforcement-audit/` 下的 `advisor-gate-general-strategy.md`（通用策略）与 `spec.md`（第 2 步契约），以及该仓库的 ADR 0006。本规格只写 fable 的差异；没有写到的判定规则与第 2 步契约第三、五节一致。

**来源：** Claude 草案与 Gemini 盲写计划合并，合并记录见第九节。

## 一、范围

**在范围：**
- 验收核心：会话基线、嵌套仓库、会话差异、逐文件覆盖、提交关口、收尾关口、豁免；
- 分工核心：编号分工表、`批准 <编号>`、`files=` 拒绝名单、R3、取消首拒放行；
- 五处修正：`who` 检查；工作区按仓库根判断；校验 `dial=`；命令关口覆盖 `PowerShell`；压缩时不覆盖基线。

**不在范围：** 读取预算 R1、R2（第 4 步再定）；`codex-advisor`；升版本、提交、发版、安装（各自另行授权）。

## 二、已核实的宿主事实

来源：本机 WSL 与 Windows 两侧的 Claude Code 会话记录，核实于 2026-12-15。记录会继续增长，下表条数按核实当天计，都是约数。版本变化后要重新核对。

| 事实 | 证据 | 设计后果 |
|---|---|---|
| 真人消息带 `origin.kind == "human"`；回合中途插入的消息是 `queued_command` 附件，`origin.kind` 同样是 `human`，而且不会再写成 `user` 记录 | `user` 记录约 3580 条，附件约 320 条；抽查近期 229 条附件，没有一条另有 `user` 记录 | 两种都要读 |
| 其他来源有各自的标记：`peer`（跨会话）、`task-notification`（后台通知）、`auto-continuation`（额度恢复后续跑）、`coordinator`（主代理发给子代理的消息） | 约 200、1090、5、200 条 | 一律不算用户原话 |
| 压缩摘要带 `isCompactSummary`，没有 `origin` | 约 240 条，分布在约 145 个会话 | 不算用户原话 |
| `AskUserQuestion` 的结果在 `toolUseResult.answers`；超时未答时 `answers` 为空，并带 `afkTimeoutMs` | 有答案的约 1700 条，超时 8 条 | 空答案不产生批准 |
| 清上下文批准方案后，新会话首条记录带 `planContent`，它的时间早于 `SessionStart` | 4 个样本；其中 3 个有 `SessionStart` 记录可比，都早约 0.1 到 2 秒 | 新会话的基线不能作废这条批准 |
| `PowerShell` 工具的命令在 `input.command` | 近期会话 | 与 `Bash` 用同一个关口 |

用量（最近 14 天）：50 个会话改过交付物，其中 74 个回合有改动；提交或推送命令 225 次；Claude 车道 `worker` 派发 20 次。

## 三、架构

| 部分 | 位置 | 说明 |
|---|---|---|
| 共用核心 | `plugin/hooks/gate_core.py` | 与 `gemini-advisor` 正本逐字节一致 |
| 宿主常量 | `plugin/hooks/gate_host.py` | 每仓一份，不共用：`who` 取值、派出与自办的判断、协调件路径、跳过目录、复杂方案检查、拒绝文案里的覆盖办法 |
| 适配层 | `plugin/hooks/claude_adapter.py` | 会话记录转规范事件；状态文件；回执；`dial=` 校验 |
| 入口 | `edit-gate.py`、`plan-gate.py`、`receipt-gate.py`、`session-start.py`，新增 `command-gate.py` | 读输入、调核心、写输出 |
| 运行器 | `dispatch.mjs`、`run-codex.mjs`、`runner-common.mjs` | 按会话基线送审；回执带快照 |

### 3.1 正本的改动（在 `gemini-advisor` 的 `gate-core` 分支）

1. 核心里的宿主常量移到 `gate_host.py`，核心只导入标准库和它。gemini 的判定不变。
2. `stop_gate` 增加“有车道在运行”的输入，此时允许收尾。现状：车道在后台运行时，收尾仍要求续跑一次（2026-12-15 实测）。这会改变 gemini 的行为。
3. 回放用例里的派出单元和自办单元改用占位符，各仓测试按宿主替换。用例文件两仓一致。

### 3.2 一致性检查

两仓的 `tests/replay/manifest.json` 锁定同一个核心 sha256 和同一组用例哈希。正本更新后，把核心、用例和清单一起复制过来。单仓测试不依赖另一个仓库存在。

### 3.3 状态文件

- 位置：`~/.fable-advisor/state/<仓库键的 sha256>/`，内含 `sessions/` 和 `current-baseline.json`。
- 原因：插件对用户的所有项目生效，放在仓库里会让每个项目多出未跟踪文件。
- 字段、原子写入和损坏隔离与第 2 步相同。保留 30 天。

## 四、批准

### 4.1 来源

| 来源 | 认定条件 |
|---|---|
| 真人消息 | 第二节的两种真人记录，含 `批准 <编号>` |
| 问答 | 用户选中的选项文字或自填文字含 `批准 <编号>`。题干和没选中的选项不算。分工表必须先于提问展示 |
| 方案弹窗 | 用户批准 `ExitPlanMode`，并且方案全文含一张有效的编号分工表。同一会话读 `toolUseResult.plan`，清上下文后读新会话的 `planContent` |

`撤销 <编号>` 和 `豁免验收` 只认前两种来源。

弹窗批准生效时，`plan-gate.py` 不要求先有文字批准，只检查格式、`dial=`、`files=`、复杂方案回执，以及与已批准表的冲突。

### 4.2 分工表

`Unit: <name> who=<self|explorer|worker|advisor> [dial=<拨盘>] [files=<路径>] basis=<依据>`

- `who=worker`：必须写 `files=` 和 `dial=`，`files=` 进入拒绝名单。
- `who=explorer`、`who=advisor`：必须写 `dial=`。
- `dial=` 必须在路由档案该角色的任一档位里；旧 GPT 型号先按 `runner-common.mjs` 的替身表换算；`worker` 另外接受 `dial=same-model`。不合法时整张表无效，原因里列出该角色的合法拨盘。
- 表的内容包含 `dial`，换了拨盘要换编号。

### 4.3 基线与批准的先后

本节的“状态文件”指本会话的 `sessions/<会话编号的 sha256>.json`，不指 `current-baseline.json`。

- 来源是 `startup`，并且状态文件不存在时，建立新会话基线，不作废任何批准。
- 来源是 `clear`，并且状态文件不存在时，新会话沿用上一会话的 `repos` 基线，不作废任何批准。否则上一会话未验收的改动会被记成开局改动，清一次上下文就能直接提交。
  - 上一会话先由 `current-baseline.json` 定位；工单 01 确认宿主是否提供更可靠的编号。找不到时，基线只信 `HEAD`。
  - 上一会话的审查回执按文件哈希继续有效；`豁免验收` 不延续，需要用户重新说。
- 来源是 `compact` 而状态文件丢失时，按惰性重建：只信 `HEAD`，早于重建时刻的批准作废。
- 状态文件存在时，任何来源（包括 `resume`）都不重建。状态文件不存在而来源是 `resume` 时，按惰性重建。

## 五、写入、提交与收尾

- **工作区**：`cwd` 所在仓库的根；不在仓库里时用 `cwd`。`files=` 和协调件路径都相对它计算。
- **协调件**：`.scratch/`、`.memory/`、`.fable-advisor/`、`.trellis/`、`.agent-discuss/`、`docs/adr/`、`docs/agents/`，以及根目录的 `CONTEXT.md`、`AGENTS.md`、`CLAUDE.md`。会话计划、项目记忆和临时目录沿用现有豁免。
- **不受约束的会话**：入口以 `sdk-` 开头的会话跳过新增判定；带 `agent_id` 的子代理不受写入关口约束，提交关口照常检查。
- **提交关口**：匹配 `Bash|PowerShell`，接管 `route-gate.py` 的轮询检查。快速筛选只让含运行器脚本名、`commit` 或 `push` 的命令启动 Python。
- **收尾**：沿用退出码 2 的输出方式。有未覆盖文件时每回合续跑一次；有车道在运行时放行。
- **超时**：`SessionStart`、提交和收尾改为 20 秒。
- **降级**：输入、会话记录或 git 不可用时放行，并在 stderr 说明。

## 六、车道与覆盖

| 车道 | 能否算覆盖 | 交回后主代理能否直接修补（R3） |
|---|---|---|
| codex `worker` | 分工表只有这一个编码单元，且 `work_snapshot` 一致时可以 | 可以，范围是回执的 `changed_files` 与 `files=` 的交集 |
| codex `advisor`，场景 `review` | `ACCEPT`、零阻断，且 `coverage_snapshot` 一致 | 不适用 |
| Claude `worker` | 不可以，没有回执 | 可以，条件见下 |
| Claude `advisor`、agy、handoff | 不可以 | 不可以 |

- Claude `worker` 的提示词第二行写 `Unit: <name>`。宿主记录该子代理完成后，适配层把这个单元 `files=` 内已有的会话改动开放给主代理修补。完成状态只取宿主记录，不取代理文字。这一条以工单 01 找到可靠的完成记录为前提；找不到时不开放，小修改用新的分工表或返工。
- 验收必须经 `dispatch.mjs --scene review` 发出。手写契约不带快照，不算覆盖。
- `run-codex.mjs` 的契约新增可选字段 `scene`、`coverage_snapshot`；回执新增 `scene`、`spec_files`、`verdict`、`blocking_count`、`coverage_snapshot`、`work_snapshot`。`receipt_version` 保持 1。
- 主代理把阻断项改判为建议，不再能让提交放行。认为误报时，把证据写进第 2 轮交 codex 复核；两轮后仍有争议，由用户裁决或 `豁免验收`。这修订 ADR 0046 决策 8。

## 七、用例

共用用例全部通过，另加 fable 独有用例：

1. 从子目录写同仓库的文件，没有批准时拒绝；从 `.scratch/` 子目录写协调件，放行。
2. `37570258`：问答里选中“批准 P2：自己做，验收走 GPT”后放行自写；选项不含编号时拒绝，并提示正确写法。
3. `9ef3cd7e`：分工表与产品问题同条，用户只答产品问题，写入持续拒绝。
4. `dial=gpt-6-luna[high]` 在方案和对话分工表里都被拒绝。
5. 经 `PowerShell` 的多行提交，未覆盖时拒绝。
6. 清上下文批准后，新会话的首次写入放行；上一会话未覆盖的改动在新会话里提交时仍被拒绝。
7. 问答超时、`peer` 消息、后台通知里出现 `批准 P1`，都不算批准。
8. 压缩后基线不变；压缩时状态文件丢失，旧批准作废。
9. 车道运行中可以收尾；车道结束后仍未覆盖，则续跑一次。

## 八、分工

```
Plan-ID: P2
Unit: host-probes who=self basis=只在真实 Claude Code 上才能取得的钩子输入，需要操作已登录的环境
Unit: core-host-split who=worker dial=gpt-6.3-astra[high] files=<gemini-advisor>/plugins/gemini-advisor/hooks/,<gemini-advisor>/tests/ basis=接口已定的正确性关键模块，首轮难点是两仓共用且 gemini 判定不变
Unit: runner-snapshots who=worker dial=gpt-6.3-astra[medium] files=plugin/scripts/,tests/ basis=独立脚本模块，gemini 已有同类实现可对照
Unit: adapter-and-state who=worker dial=gpt-6.3-astra[high] files=plugin/hooks/,tests/ basis=会话记录转换与批准识别是本步难点
Unit: gate-entries who=worker dial=gpt-6.3-astra[medium] files=plugin/hooks/,tests/ basis=按已定契约接线
Unit: docs-and-adr who=self basis=规则文字与决策记录没有落盘参照
Unit: acceptance who=advisor dial=gpt-6.3-astra[high] basis=门禁核心的第三方验收
```

| 工单 | 单元 | 依赖 | 验收 |
|---|---|---|---|
| 01 | host-probes | 无 | WSL 与 Windows 的钩子输入样本落盘：`SessionStart` 各来源、`PowerShell`、子代理的 `PreToolUse`、`Stop`、子代理完成记录 |
| 02 | core-host-split | 无 | gemini 全套测试通过；车道运行中的收尾用例在改前失败、改后通过；同步 gemini 的 ADR 0006、第 2 步契约，以及描述收尾行为的运行时文档和中文孪生。gemini 的发版与重装另行授权 |
| 03 | runner-snapshots | 无 | 派发、契约、批次和 Windows 生命周期测试通过；多仓送审差异与快照有测试 |
| 04 | adapter-and-state | 01、02 | 共用回放与适配层测试通过；第七节第 2、3、6、7、8 项；清上下文沿用基线的测试在去掉沿用逻辑后必须失败 |
| 05 | gate-entries | 03、04 | 第七节其余各项；`hooks.json` 接线测试 |
| 06 | docs-and-adr | 05 | 判断卡、`plan-gate.md`、`SKILL.md`、`runners.md`、`scenes/review.md`、`README.md`、`CONTEXT.md`、中文孪生、ADR 0048；预算、孪生与措辞测试通过 |

- 01、02、03 可以并行：它们分属不同仓库或不同文件。04 与 05 改同一目录，串行。
- 文档先删后加，不提高任何字符上限。放不下时停下来问用户。

## Batch checks

- 全套 Python 测试与两个 Windows 端 `.cjs`：06 完成后由主会话执行一次。状态：pending。
- 跨厂商验收：覆盖 02 到 06，最多两轮。状态：pending。
- 真实会话冒烟：安装授权后进行，先 WSL，确认可用后再装 Windows。`claude -p` 的入口以 `sdk-` 开头，会跳过关口，所以冒烟要用交互式会话。状态：pending。

## 九、合并记录

### 一致

1. 正本先去掉宿主耦合，再逐字节复制，两仓锁定同一哈希。
2. 问答只读用户选中的答案，仍严格匹配中文口令；`37570258` 与 `9ef3cd7e` 按此区分。
3. 工作区用仓库根；`who=worker` 进入拒绝名单；`Bash|PowerShell` 由新的 `command-gate.py` 统一处理。
4. Claude、agy、handoff 车道不产生验收覆盖。
5. 先做宿主探针，再写适配层；规则文档最后由主会话写。

### 采纳

1. 弹窗批准前不要求先有文字批准，否则用户要批准两次。
2. `dial` 计入表的内容；旧 GPT 型号先按替身表换算；接受 `dial=same-model`。
3. `compact` 时状态文件丢失，按惰性重建。
4. 提醒清上下文批准可能早于 `SessionStart`。已用会话记录证实，处理见第 4.3 节。
5. 批次隔离工作树的快照对不上主仓库，结果是多审一次，记为已知限制。
6. 修正 `tests/test_plan_gate.py:68` 里不符合路由档案的拨盘。

### 排除

1. **在核心里加 `dialect="fable"` 分支**：每次改 fable 的词汇都要改正本并重新同步。改用每仓一份的 `gate_host.py`。
2. **状态放在仓库的 `.fable-advisor/state/`**：会在用户每个项目里生成文件。改放家目录。
3. **无 `origin` 的记录按前缀排除后算真人消息**：近期交互式会话里，这类记录是斜杠命令、命令输出或中断提示。只认 `human`。
4. **探针里已有答案的部分**：`queued_command`、问答、`planContent` 的记录形态已由现有会话记录确定，工单 01 只补钩子输入。

### 分歧

以下待椰椰裁决：

1. **批准来源。** 推荐三种都认：消息、问答、方案弹窗。
2. **覆盖哪些项目，小改是否也要批准。** 插件装在用户级，关口会作用于用户的所有 Claude Code 项目，包括客户仓库。按第二节的用量，14 天里有 74 个改动回合需要先有批准，225 次提交或推送需要验收或豁免（一次验收可以覆盖多次提交）。这也与用户全局规则首段“结果唯一时直接做”冲突，需要用户明确选择：
   - 所有项目启用，小改也要批准，与 gemini 一致；
   - 所有项目启用，小改免批准，但提交前仍要验收或豁免。“小”由主代理自己判断，关口无法核实；
   - 只在声明过的仓库启用，其他项目保持现行规则。
3. **是否允许修改 gemini 正本**，包括第 3.1 节第 2 项的行为修复。推荐允许，否则两仓的核心会分叉。
4. **Claude `worker` 交回后是否允许主代理直接修补。** Gemini 主张不开放，因为这条车道没有回执。推荐有条件开放，条件见第六节：14 天内有 20 次这类派发，不开放时每次小修都要新表。

## 已知限制

- 写入 `cwd` 所在仓库之外的另一个仓库，不受写入和提交关口约束，与现行规则相同。仓库外的 `git worktree` 也属于这种情况。
- 同一仓库同时开着多个窗口时，`current-baseline.json` 可能指向另一个窗口，清上下文后会沿用那个窗口的基线。
- 退出后重新启动 Claude Code 属于 `startup`，上一会话未验收的改动会成为开局改动，与 gemini 相同。
- 第 2 步契约与 gemini ADR 0006 的已知限制同样适用。

## Comments

### 2026-12-19 — 分歧 2 暂定选项 2；验收核心待按 gemini 1.2.0 重写

- 椰椰暂定「分歧」第 2 条选选项 2：所有项目启用，小改免批准，提交前仍要验收或豁免。先观察一段时间主代理自己判断「小改」的合理程度，不合理再改。
- `gemini-advisor` 1.2.0（ADR 0007）删掉了门禁里的全部 Git 状态。本规格验收核心里依赖 Git 的部分（会话基线、嵌套仓库、会话差异、逐文件覆盖、第 3.3 节的状态文件）要按它重写，对照见 `.scratch/audit/261219-review-plugin-usage/report.md` 4.11。gemini 那边写明暂缓本插件的移植，等轻核心落地后再同步。
- 选项 2 在共用核心里没有对应路径，因为 gemini 选的是小改也要批准。落地时要在核心里加宿主开关，或者在适配层另做，牵涉「分歧」第 3 条（推断）。

### 2026-12-19 — 讨论区的决定；第一期拆出

- 来源：讨论区话题 `fable-gate-port` 的合并单 #010、补正 #011，以及椰椰的决定 #012、#013。讨论区在仓库外，本机保留。
- 选项 2 放在本插件的宿主层，核心不加小改开关。宿主层只在当前用户回合展示的分工表还没获批时，才拒绝小改。上一条的判断依据是讨论中读 `559a1a9` 代码核实的：`gate_core.py:525` 处 `evaluate()` 返回的上下文。
- 决定单第 1 项定乙：没有获批分工表的小改，观察期内提交时不拦，复盘统计。复盘发现 2 次以上正确性关键的自写改动没有验收就提交，就恢复提交硬拦。5 个文件、150 行只作复盘挑样本的筛查线。
- 第 2 项定甲：获批分工表里，主代理写的交 GPT 审，GPT `worker` 写的交 claude 车道的插件 `advisor` 审；表里每个编程单元都审。审查方向在第一期改路由画像；「每个编程单元都审」在第二期随闭环落地，连同 ADR 0039 的第 3 层触发条件。
- 第 3 项（观察后怎么收紧）以后再定。
- 第 4 至 6 项按推荐：
  - 批准来源三种都认；
  - 允许修改 gemini 正本，只限宿主常量移出核心和 `parse_commands()`；
  - Claude `worker` 交回后主代理直接修补，要等工单 01 的实机探针证实能识别完成事件，再开放；修补写入仍进入验收范围。
- 第 7 项：第一期（编辑关口、收尾关口、钩子启动器、运行器）拆到 `.scratch/fix/261219-repair-gate-scope-and-non-git-runners/spec.md`。本规格在第二期按 `559a1a9` 重写。第 98 行的工作区定义改用第一期的启动目录规则；第 99 行的协调件清单由第一期实现。

### 2026-12-19 — 讨论之后 gemini-advisor 又有改动；第二期的基准要重定

- 时间线：讨论区话题 `fable-gate-port` 的帖子在 18:54Z 至 19:41Z，晚于 `559a1a9`（19:23Z）。之后 `gemini-advisor` 没有新提交，但工作区有一批未提交改动，修改时间在 21:03Z 至 21:54Z（主代理 2026-12-19 只读核对）。改动内容：`gate_core.py` 重写 `parse_commands()`，`_history` 让不带编号的批准作用于当前表；`runner-common.mjs` 收紧 `deriveTitle()`；文档同步。
- 第一期不受影响：它移植的按文件摘要、按文件差异（`559a1a9`）和宽松判断行解析（`e113774`）都不在这批改动里；`deriveTitle()` 第一期本来不移植。
- 用新的 `parse_commands()` 跑讨论语料的结果：
  - 一致：`批准 p1` 识别为 `P1`；「不要 批准 P1」「如果测试过了就批准 P1」「等我看完再批准 P1」「批准 P1 之前先看看」「批准 P1 的话要多久」「批准 P1 以后再说」、以问号结尾的口令、代码块和引用里的口令都不识别。
  - 新增：整条消息只有 `批准` 或 `豁免，批准` 时，不带编号也算批准当前表。讨论里没有这一条。
  - 缺少：没有 NFKC 规范化，`批准 Ｐ1`、`批准P１` 不识别。
  - 不同：`批准 P1，以后再说` 识别为批准；没有逗号的同一句不识别。
- 受影响的决定：ADR 0048 决策 15（批准口令）要按上游现状修订，上面三处差异交椰椰定；决策 16（正本可改的范围）里 `parse_commands()` 一类上游已经改完，只剩「宿主常量移出核心」。其余决定（宿主层小改判定、决定单第 1、2 项、观察窗口、逐字节共用的上限）不受这批改动影响。
- 下一步：`gemini-advisor` 提交这批改动后，本规格以那个提交为基准重写，不再按 `559a1a9`。

### 2026-12-21 — 不做；由收缩功能面的规格取代

- 椰椰 2026-12-20 选定不移植门禁核心，2026-12-21 确认。本规格由[收缩功能面的规格](../../refactor/261220-shrink-function-surface/spec.md)取代；决定记在 [ADR 0050](../../../docs/adr/0050-shrink-function-surface-reminders-not-refusals.md) 决策 24，ADR 0048 决策 14 至 20 撤回。
- 2026-12-21 关闭：本工作项只有 `spec.md`，没有工单和 `evidence/`；被撤回的决定已记进 ADR 0050，没有其他要移出的规则；没有可删的附件；文中没有本机路径和用户名。
