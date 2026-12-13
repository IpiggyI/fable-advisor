# 12 — 第二批代码替代文本与面向代理的精简（并入 7.0.0）

Status: resolved

上游：[review.md](../review.md) 第十一节（2026-12-06 椰椰确认，唯一对账基准）；[ADR 0044](../../../../docs/adr/0044-code-over-prose-round-two.md)。椰椰 2026-12-06 的指令：按第十一节第 4 小节第 1 至 4 步推进；工作区里工单 11 未提交的说明书改稿保留不动；全部测试和说明书增量同步完成后停下，不推送，交跨厂商会话终验。

## 验收标准

1. C2-1 至 C2-5 按 ADR 0044 决策 2 至 6 落地。每项都有测试，换回 `512e427` 的代码时这些测试会失败。
2. 硬上限按 ADR 0044 决策 8 达成：
   - `test_context_budget.py` 5/5。
   - 判断卡不超过 3,000 字符。
   - 10 个 agent 文件合计不超过 16,200 字符。
   - 上限不按实测放宽。
3. `batch-scheduler.md` 已拆出，有中文孪生。`SKILL.md` 和 `runners.md` 各留一行指针。
4. 第十一节第 3 小节逐文件的裁剪条目已执行，没有删掉独立的判断规则。裁剪前先列出各文件的判断规则清单，裁剪后逐条核对仍在。
5. `docs/zh/` 孪生和 `README.md` 已同步：`test_zh_mirror.py` 21/21，`test_shipped_wording.py` 全部通过。
6. WSL 全量 `tests/test_*.py` 通过。Windows 原生 Node 下两份 `.cjs` 通过。
7. 插件内部第 3 层复核按第十一节第 1 小节第 3 条的散文验收豁免执行。
8. `docs/manuals/7.0.0.html` 已增量同步，数字现场测量，不暂存。
9. 不推送。工单 11 的在途文件（`11-manual-rewrite.md`、`07-release-7-0-0.md`、`7.0.0.html`）不进工单 12 的提交。

## 计划

| 单元 | 内容 | 执行者 | 依赖 |
|---|---|---|---|
| U1（第 1 步） | ADR 0044；ADR 0043、0034 的反向指针；本工单；基线提交 | 主代理 | 无 |
| U2（第 2 步探针） | C2-5 的 `SubagentStart` 注入探针 | 主代理 | 无（已完成，见 Comments） |
| U3（第 2 步代码） | C2-1 至 C2-5 的代码与测试；在 `test_context_budget.py` 预设上限 | `codex` 车道 `worker`，`gpt-6.2-sol[medium]`，独立工作树 `.fable-advisor/worktrees/t12-code` | U1 提交 |
| U4（第 3 步英文） | 英文运行时 md 裁剪；拆出 `batch-scheduler.md`；`test_session_start.py` 里与判断卡第 29 行耦合的用例 | 主代理（`who=self`，ADR 0044 决策 9） | 不依赖 C2 的部分与 U3 并行；依赖 C2 的段落等 U3 合入 |
| U5（第 3 步镜像） | U4 改过的运行时 md 的 `docs/zh/` 孪生（含新增 `batch-scheduler.md`）；`README.md` | 同模派发 `worker` | U3 合入、U4 落盘 |
| U6（第 4 步） | 宽检查；插件内部第 3 层复核；提交；说明书增量同步 | 主代理执行检查；复核由插件 `advisor` | U5 |

- **隔离。** U3 在从 U1 提交建的独立工作树里跑：runner 要求工作树干净，而主工作区有工单 11 的未提交文件。U3 的 Files 与 U4 不相交。U4 和 U5 在主工作区进行。U5 运行期间，主代理不改 `docs/zh/**` 和 `README.md`，也不暂存、不提交。
- **合入。** U3 验收后，主代理把工作树里的改动（含新文件）应用到主工作区，然后删除工作树。
- **提交。**
  - U1 单独提交，只暂存本工单的立源协调件：ADR 0044、ADR 0043、ADR 0034、本工单、`review.md`、`spec.md`。
  - U3 至 U5 在 U6 的检查通过后合成一次提交，满足「运行时 md 与孪生同一次提交」。这样中间也不会出现上限测试未通过的提交。
  - 说明书不进这两次提交。
- **宽检查。** 执行者都是主代理，结果记在下方「Batch checks」：
  - WSL 全量测试：U5 落盘之后跑一次。
  - Windows 两份 `.cjs`：U3 合入之后跑一次，因为 U3 改了 `run-codex.mjs` 和 `run-batch.mjs`。
  - 说明书的解析、链接与截图检查：U6 末尾跑一次。

## Batch checks

- WSL 全量测试：**passed**（2026-12-06，U5 第二次同步、代码复核修正与散文第一轮修正落盘之后；散文第二轮修正之后的复跑见 Comments）。15 个 `tests/test_*.py` 全部退出 0；`test_context_budget` 5/5，`test_zh_mirror` 21/21，`test_shipped_wording` 59/59，`test_runner_contract` 27/27。
- Windows 原生 Node 两份 `.cjs`：**passed**（2026-12-06，Node v24.19.0）。在 U3 合入、U4 英文定稿之后的主工作区副本上跑，副本放在 Windows 临时目录，跑完已删除。`test_runner_lifecycle_windows.cjs` 3 个 PASS，退出码 0；`test_batch_lifecycle_windows.cjs` 1 个 PASS，退出码 0。
  - 复跑（`FABLE_BATCH_PID` 修正之后，同样的副本方式）：**passed**。runner 3 个 PASS、batch 1 个 PASS，两者退出码 0，Node v24.19.0。
- 插件内部第 3 层复核：代码两轮结束，第二轮 ACCEPT。散文两轮结束，第二轮仍有 2 条 `blocking`，按 `SKILL.md`「Two review rounds」停下交椰椰决定；椰椰选择修正后继续，不做第三轮，修正由跨厂商终验核对。详见 Comments。
- 说明书检查：**passed**（2026-12-06，主代理复跑）。`html.parser` 没有错配与未闭合；29 个内部链接（23 个不同目标）都有对应 `id`，没有重复 `id`；没有外部 URL；第一部分与页首没有「姿态」「架构师」。截图由 worker 拍摄并逐张看过，主代理复看了第 12、13、22 节。

## Comments

- 2026-12-06 U2 探针（主代理）：通过，C2-5 走主路径。
  - 环境：Claude Code 2.1.337；草稿目录里的一次性插件，用 `--plugin-dir` 加载；主会话和子代理都是 `haiku`；工作目录在草稿区；继承的会话环境变量已清除。
  - 插件有两条 `SubagentStart` 钩子：一条不设 `matcher`，一条 `matcher` 写精确名 `saprobe:scout`。两条各注入一个随机口令。
  - 钩子收到的负载是紧凑 JSON。`agent_type` 是带命名空间的 `saprobe:scout`，另有 `agent_id`、`session_id`、`cwd`、`transcript_path`。
  - 后台派发两次，显式 `run_in_background: false` 的前台派发一次。三次里子代理都逐字复述了两个口令，且没有调用工具。
  - 子代理记录里有 `hook_additional_context` 附件，请求体里有一条 `SubagentStart hook additional context: …` 系统消息。父会话记录里没有这两种记录，口令只出现在子代理的回报和任务通知里。
  - 注意：不写 `run_in_background` 的派发在这个版本里按后台运行，所以前台路径另外用显式的 `false` 验证。
- 2026-12-06 U1：基线提交 `3117fef`。只暂存了本工单的立源协调件，工单 11 的文件没有进这次提交。
- 2026-12-06 U3（`codex` 车道，`gpt-6.2-sol[medium]`，会话 `01a24e9e-269e-71c1-982d-928505acd8b2`，用会话所在插件 6.7.0 的 runner 运行，工作树 `.fable-advisor/worktrees/t12-code` 从 `3117fef` 检出）：回执 `complete`，12 条验证都退出 0。各测试结果：
  - `test_runner_contract` 26/26，`test_route_gate` 48/48，`test_subagent_start` 4/4。
  - `test_receipt_gate` 12/12，`test_session_start` 12/12，`test_shipped_wording` 57/57。
  - `test_telemetry` 与 `test_audit_telemetry` 均为 OK。
  - 上限测试按预期报 FAIL：`batch-scheduler.md` 输出 `file is missing`，没有抛异常。
  - 车道报告称：在临时副本里逐项回退实现，七项定向检查都按预期失败。

  第 1 层验收通过。逐条对照了契约和 `run-codex.mjs`、`run-batch.mjs`、`route-gate.py`、`hooks.json`、`subagent-start.py` 的差异，并读了 `test_route_gate.py` 的 Bash 用例。车道在契约之外还做了两件事：
  - 跳过 here-document 正文。
  - runner 异常退出后，由调度器删除它留下的标记。

  改动已合入主工作区，工作树已删除。回执与验证日志保存在会话草稿区。
- 2026-12-06 U4（主代理，`who=self`）：英文裁剪完成，并拆出 `batch-scheduler.md`。字符数（裁剪前到裁剪后）：
  - `SKILL.md`：29,686 → 25,902（上限 26,000）。
  - `runners.md`：29,086 → 10,819（上限 15,000）。
  - `batch-scheduler.md`：新建，5,152（上限 5,200）。
  - `lanes-claude-code.md`：7,141 → 3,250（上限 4,000）。
  - 判断卡：2,981 → 2,886（上限 3,000）。
  - 10 个 agent 文件合计：19,936 → 15,319（目标 16,200）。
  - `lane-preamble.md`：2,042 → 1,977；`handoff-lane.md`：2,050 → 1,738；`lanes-other-hosts.md`：3,536 → 3,087。

  判断规则核对：裁剪前给 `plugin/skills`、`plugin/agents` 存了快照，逐句列出裁剪后不再出现的句子，共 357 行。每句归为三类之一，没有发现丢掉的独立判断规则：
  - 改写后仍在，或在另一个文件里。
  - 由代码执行，且拒绝信息、回执或注入上下文给出指引（散文验收豁免）。
  - 解释、示例或复述。

  另外三处说明：
  - `lane-preamble.md` 的宽检查举例没有整段删除，缩成「such as the full suite or a full build」。理由是执行方读不到 `SKILL.md`，需要一个锚点。
  - `runners.md` 的 `title` 一项仍写出 ADR 0034 的边界，让主代理写对标题，省去一次被拒的往返。
  - `tests/test_session_start.py` 删掉 `case_report_preamble_path`，因为判断卡不再写前言路径。`session-start.py` 的 `{plugin_root}` 替换保留：判断卡里已没有这个占位符，替换不起作用，也无害。
- 2026-12-06 U5（同模派发 `worker`，`fable-advisor:worker-h`，`opus-5-5[high]`）：第 1 层验收通过。
  - 首轮：同步 U4 改过的 18 份孪生（含新增 `batch-scheduler.md`）和 `README.md`。`test_zh_mirror` 21/21，`test_shipped_wording` 59/59。逐文件行数、标题数、空行数与英文一致。抽查了 `lanes-claude-code.md`、`runners.md`、`batch-scheduler.md` 的孪生。
  - 第二轮（`SendMessage`，同一拨盘）：同步复核后的 8 处英文修正，并改正 `README.md` 第 141 行「pending 规格的文件全部保留」的不准确说法（实际只保留回执与核验日志）。
  - 术语：孪生里 receipt gate 保留英文，与 `CONTEXT.md` 词头一致。
- 2026-12-06 U6 第 3 层复核，代码（`fable-advisor:advisor-md`，`opus-5-5[medium]`，两轮）：
  - 第一轮 ACCEPT-WITH-REWORK。`blocking`：runner 把 `FABLE_BATCH_PID` 传给 Codex CLI 与核验命令，车道下的进程再起 runner 时可接管同批兄弟契约的标记。主代理修正（`who=self`）：模块加载时读入常量并从 `process.env` 删除；新增 `case_batch_pid_not_inherited`，去掉删除行时该用例失败（读到 `424242`）。
  - 第二轮 ACCEPT，确认没有别的路径让 runner 之下的进程看到该变量，Windows `fork` 路径照常接管。
  - 记为已知缺口、本工单不改的建议项：`check_bash` 异常走通用拒绝；`nohup`、`timeout`、`env` 前缀漏检；写到一半的标记读成 `SyntaxError`，要等 180 秒变陈旧；U+0085 不算换行；`run-codex.mjs` 第 1215–1216 行的 C2-2 接线没有端到端测试（`buildReceipt` 单测覆盖 C2-2 本身）。
- 2026-12-06 U6 第 3 层复核，散文（`codex` 车道报告模式，`gpt-6.2-sol[medium]`，会话 `01a24ea9-e398-7cc0-af8a-2a7e73d744d9`，第二轮续用该会话；在 `.fable-advisor/worktrees/t12-prose` 的副本上只读复核）：
  - 第一轮 ACCEPT-WITH-REWORK。`blocking` B1：`lanes-claude-code.md` 与 `SKILL.md` 把前言注入写成保证。`blocking` B2：`timeout_sec` 写成整次运行的上限，`kill` 写成七秒内必出 `interrupted` 回执，而核验阶段二者都不成立。另有 4 条建议：handoff 声明的作用域、批次失败契约立即失去标记、7 天清理的例外只保护回执与核验日志、标题规则写得比代码宽。主代理全部按代码核实后修正（`who=self`）。
  - 第二轮 ACCEPT-WITH-REWORK，4 条建议已解决，仍有 2 条 `blocking`，主代理已按代码核实：
    - B1 部分解决：回退条件按「上下文里没有判断卡」判断，但两个钩子各自执行。判断卡已注入、而 `subagent-start.py` 读前言失败（`OSError`）时，主代理仍会省略前言路径。
    - B2 部分解决：`runners.md` 第 50 行按标记的 `phase` 区分中断结果，但 `phase` 只随 60 秒心跳写入标记，进入核验后最长 60 秒仍显示 `cli`；此时 `kill` 得到的是 `complete` 或 `verification_failed`，不是 `interrupted`。
    - 新建议：`batch-scheduler.md` 第 43 行「立即失去标记」应限于本批持有的标记；`marker_conflict` 时原 runner 的标记仍在。
  - 按 `SKILL.md`「Two review rounds」，第二轮仍有 `blocking` 时主代理停下，把剩余 `blocking` 与选项交椰椰。
- 2026-12-06 椰椰对散文第二轮剩余 `blocking` 的决定：修正后继续，不做第三轮插件内复核；前言文件读取失败记为已知缺口。主代理执行（`who=self`）：
  - B2：`runners.md` 第 50 行不再按 `phase` 区分。CLI 运行中 `kill`，七秒内得到 `interrupted` 回执；CLI 已退出时，runner 先跑完核验，按核验结果写回执；旧 pending spec 仅在还在时删除，`resume_session_id` 取那份回执的会话 id。第 48 行标记字段恢复为 `pid` 与 `session_id`。
  - B1：散文不改；ADR 0044「已知缺口」补一条：钩子读不到前言文件时子代理拿不到前言，主代理也看不出来。
  - 第二轮建议：`batch-scheduler.md` 第 43 行改为「调度器立即删除它为这份契约持有的标记」，`marker_conflict` 时别的 runner 的标记不受影响。为守住 5,200 上限，第 3 行删去「so the main session wakes once」，唤醒一事第 43 行已写。
  - 字符数：`runners.md` 11,047，`batch-scheduler.md` 5,188；`test_context_budget` 5/5。
  - U5 第三轮（`SendMessage`，同一拨盘）同步了这两处孪生；`test_zh_mirror` 21/21，`test_shipped_wording` 59/59，抽查孪生无误。WSL 全量之后只改了这两份散文，复跑了读取它们的 `test_context_budget`、`test_zh_mirror`、`test_shipped_wording`，以及 `test_session_start`，全部通过。
- 2026-12-06 U6 提交：`0fc2e0f`，53 个文件，按名暂存。工单 11 的三份在途文件和其他无关改动都没有进这次提交。散文复核用的工作树已删除，两份回执另存在会话草稿区。
- 2026-12-06 U6 说明书增量同步（同模派发 `worker`，`fable-advisor:worker-h`，`opus-5-5[high]`，新会话）：第 1 层验收通过。说明书仍未暂存。
  - 改动：
    - 第 01、04、05、09、11、12、13、15、16 节写入 C2-1 至 C2-5、`batch-scheduler.md`、`timeout_sec` 与 `kill` 的口径、清理例外、ADR 0044 已知缺口。
    - 第 17 节加三行对照。第 18 节加 ADR 0044 卡片。第 19 节换新数字与新上限。第 20 节改为 113 个文件（A 33、M 68、D 12）。第 21 节标出 ADR 0043 的 Bash 钩子否决已被推翻。第 22 节加三条不兼容与一行待处理规格。
  - 数字：现场测量，与主代理在 `0fc2e0f` 的测量一致。判断卡 2,886；`SKILL.md` 25,923；`runners.md` 11,047；`batch-scheduler.md` 5,188；`lanes-claude-code.md` 3,437；`routing-profile.md` 4,992；10 个 agent 文件 15,319；随包 md 77,731；测试文件 15 个。
  - 相对工单 11 的版本，改动约 250 行；`11-manual-rewrite.md` 与 `07-release-7-0-0.md` 和开工时的备份逐字节相同。
  - worker 报告：390 宽度下第 04 节型号排名表和第 08 节溢出。这两节不属于工单 12，没有改。

## 交跨厂商终验

- 范围：`git diff 512e427..HEAD`，即基线提交 `3117fef`、实施提交 `0fc2e0f` 和本条所在的交接提交；加上工作区里未暂存的 `docs/manuals/7.0.0.html`（工单 11 改稿加本工单的增量）。
- 插件内第 3 层的状态：
  - 代码两轮，第二轮 ACCEPT。
  - 散文两轮，第二轮的 2 条 `blocking` 按椰椰决定修正后没有再复核。请核对 `runners.md` 第 50 行、`batch-scheduler.md` 第 3 与第 43 行，以及 ADR 0044「已知缺口」新增的一条。
- 说明书没有做第 3 层事实核查。
- 已知且本工单不改的项：
  - 代码复核的 5 条建议，见上文 U6 代码一条。
  - 说明书第 16 节列出的两处文字与代码出入：`routing-profile.md` 的别名说法；`runners.md`「The receipt gate」末句的「回执存在」。二者早于本工单。
  - 说明书 390 宽度下第 04、08 节溢出。
- 不推送；版本字段未改；两侧更新没有做（工单 07）。
- 2026-12-06 跨厂商联合终验（[review.md](../review.md) 第十二节，范围 `512e427..29e90bb` 与工作区说明书）：ACCEPT-WITH-REWORK。交接时列出的第二轮修正与 ADR 0044 新增缺口，终验逐句核对后认定成立，不重开插件内复核。主代理修正（`who=self`，都是单句级、以代码为参照的改动）：
  - B1：`SKILL.md` 第 38 行的同模派发路由行原来缺 `Route: ` 前缀与 `dial`，照抄会被路由门拒绝。改为完整路由行 `Route: role=worker tier=same-model dial=<session model>[<effort>] basis=same-model ref=<that artifact class>`，中文孪生同步。`SKILL.md` 25,923 → 25,949 字符（上限 26,000），随包 md 合计 77,757。
  - S5：`README.md` 第 59 行写明「12 non-whitespace characters」；`hooks.json` 的描述写明哪些钩子写台账：开场钩子、路由门和回执门写，路由门对 `Bash` 调用只在拒绝时写，`SubagentStart` 钩子不写。
  - B2 至 B4、S1 至 S4 属于说明书，记在[工单 11](11-manual-rewrite.md)。
  - 检查（主代理，修正之后）：`test_context_budget` 5/5，`test_zh_mirror` 21/21，`test_shipped_wording` 59/59，`test_route_gate` 48/48，`test_session_start` 11/11，`test_subagent_start` 4/4，`test_telemetry` OK。没有改代码，按第十二节第 4 小节不重跑 Windows `.cjs`。
  - 椰椰指示结项：本工单 resolved。推送与两侧更新仍归[工单 07](07-release-7-0-0.md)，等椰椰授权。

