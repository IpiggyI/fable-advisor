# 10 — 姿态退役、残留清理与文字精简（并入 7.0.0）

Status: resolved

上游：[review.md](../review.md) 第九节（2026-12-06 椰椰确认的合并定案，唯一对账基准）、第七节与第八节（条目来源）；[ADR 0043](../../../../docs/adr/0043-posture-retirement-and-code-over-prose.md)。椰椰 2026-12-06 的指令：按第九节第 4 小节第 1–5 步推进；全部测试与插件内部第 3 层复核通过后停下，交跨厂商会话终验；不重写 `docs/manuals/7.0.0.html`，不推送。

## 第九节第 3 小节逐行核对（2026-12-06，主代理）

第九节写明它综合第七节与第八节「已验证成立」的条目。清单表里有几行的「目标位置」或「处置内容」与仓库实际不符；每行都带来源编号，编号对应的第七、八节条目已逐条核实。执行按来源编号的实际内容，下表记录每行的核对结果。

| 第九节行 | 来源 | 核对结果 | 执行内容 |
|---|---|---|---|
| (1)1 | A1 / R12 | 成立 | 删 `advisor-*.md:7` 的 `readonly: true`；ADR 0042 补记 |
| (1)2 | A2 / R4 | 目标不存在：`advisor-*.md` 没有「No prose outside those headings」 | 按 A2、R4：`runners.md` 与 `SKILL.md` 的复数 runners 改单数 |
| (1)3 | A3 | 目标是 `receipt-gate.py:11`，第九节已并入 C1-6 | C1-6；另按第七节 A3 改 `runners.md:150`「stays valid」 |
| (1)4 | A4 / R11 | `route-gate.py:553, 560` 是辅助函数，不是拒绝信息 | 拒绝信息归 C1-1；按 A4 改写 `runners.md:45` 与 `README.md:59` 的「No model switch」；R11（说明书）留给说明书重写 |
| (1)5 | A5 / R8 | `SKILL.md:4, 98, 129, 130` 没有「never edit files」 | 按 A5 删 `handoff-lane.md:1` 标题限定词；R8 归 C1-6 |
| (1)6 | A6 / R7 | 判断卡只有 31 行；含 posture 的句子在第 15 行 | 按 A6 改写 `handoff-lane.md:9`；按 R7 改写 6 个 `explorer-*`、`worker-*` 文件里的 `<plugin-root>` 指引；判断卡第 15 行随姿态退役重写 |
| (1)7 | A7 / R9 | 没有 `references/` 目录；前言只有 7 行 | 按 A7 删 `lanes-claude-code.md:3` 的 frontmatter 说明；按 R9 删 `runners.md` 的台账字段说明；两份前言首段改 `**Authority.**` |
| (1)8 | A8 | 路径应为 `plugin/skills/orchestration/lanes-claude-code.md` | 按 A8 删 `lanes-claude-code.md:15` 的 `/tasks` 一句；路由门细则留给 D2 |
| (1)9 | A9 | `lanes-codex-handoff.md` 不存在 | 按 A9、R5 删 `advisor-h.md:27` 与 `SKILL.md:169` 的步数否定 |
| (1)10 | P1（第七节第 4 小节姿态方案） | 成立 | 姿态退役全量改写 |
| (1)11 | R1 | `plugin.json` 没有「posture-free」；描述在第 4 行写「postures only by declaration」 | 按 R1 改写 `SKILL.md:163` 的「third perspective」；清单描述随姿态退役改写 |
| (1)12 | R2 | `routing-profile.md:7` 没有过渡性自注 | 按 R2 改写 `runners.md:135`、`README.md:60` 的报告模式角色 |
| (1)13 | R3 | `routing-profile.md` 只有 61 行，没有「2026-12-03 review」 | 按 R3 删 `runners.md:73, 117, 144` 的「Claude Code only」限定 |
| (1)14 | R5 / R6 | `SKILL.md:79, 98` 没有「从第 1 行重述前文」 | R5、R6 已分别并入第 9 行与第 4 行 |
| (1)15 | R10 | `run-codex.mjs:238` 是 `renderPrompt`，没有历史注释；代码注释种子词扫描无残留 | 按 R10：标题限定词、`SKILL.md:143` 与 `:145` 的重复句、10 个 agent 文件的 `**Effort …**` 重述、中文 `handoff-lane.md:3` 缺空格 |
| (1)16 | R13 | 成立 | 删 `plugin.json` 关键词 `architect` |
| (1)17 | R15 | 成立 | 删 `test_runner_contract.py:1427`；`:1472-1474` 改为 `**Authority.**` |
| (1)18 | 第八节第一层 | 成立 | 第一层去重（见 ADR 0043 决策 3 的口径） |
| (2)1 | G1（第九节编号） | 成立：ADR 0030、0033 缺指向 ADR 0042 的反向指针 | 补反向指针；ADR 0043 的反向指针一并补 |
| (2)2 | G2 | 不成立：`domain.md:20` 是行内代码里的示例，写的是 `0023`，`./` 在 ADR 语境下正确 | 不改 |
| (2)3 | G3 | 第 16 行没有 done 与 resolved 混用；第八节 G5 指出的「no runner records it」成立 | 改写「no runner records it」 |
| (2)4 | G4 | 成立 | `CONTEXT.md`、`AGENTS.md` |
| (2)5 | G5（第八节 G1） | 成立 | 改写工单 08 的建议条目 |
| (2)6 | G6 | 说明书留给另起的小工单 | 不改 |

第九节第 2 小节的三处事实按代码执行（ADR 0043 写明）：codex 车道续用窗口现值是 1 小时，不是 20 分钟；携带会话 id 的 spec 键是 `resume_session_id`；runner 没有 fork，拒绝信息给的两种改法是「去掉 `resume_session_id` 开新会话」与「填 `allow_stale_reuse_reason`」。

## 计划

| 单元 | 内容 | 执行者 | 依赖 |
|---|---|---|---|
| U1（第 1 步） | ADR 0043；`CONTEXT.md`、`AGENTS.md`；ADR 0030、0033、0042、0038、0014、0010 的反向指针；`docs/agents/issue-tracker.md:16`；工单 08；工单 07 记录 | 主代理 | 无 |
| U2（第 2 步英文） | 第 3 小节 (1) 全部条目、姿态退役、第一层去重的英文正文；`tests/test_runner_contract.py` | 主代理（`who=self`，第九节 2(1)） | U1 提交 |
| U3（第 2 步镜像） | U2 改过的运行时 md 的 `docs/zh/` 孪生；`README.md` 同步（第 126 行不动） | 同模派发 `worker` | U2 落盘 |
| U4（第 3 步 C1） | C1-1 至 C1-6 与测试 | `codex` 车道 `worker`，独立工作树 | U2、U3 的提交 |
| U5（第 3 步 E1） | 规则触发频次的实证表，写入本目录，脱敏 | 主代理 | U1 |
| U6（第 4 步 D2） | 依赖 C1 与 E1 的英文裁减；`tests/test_context_budget.py`；spec 的判断卡字符记录；孪生同步 | 英文：主代理；孪生：同模派发 | U4 验收合入、U5 |
| U7（第 5 步） | WSL 全量测试、Windows 两份 `.cjs`、插件内部第 3 层复核 | 主代理执行检查；复核由插件 `advisor` | U6 |

- **提交。** U1 单独提交。U2 与 U3 合成一次提交，满足 `AGENTS.md`「运行时 md 与孪生同一次提交」；U3 的 `worker` 读 U2 已落盘的英文正文（`git diff HEAD`）作为来源。U4 验收合入后提交。U6 提交。授权见 review.md 第九节第 1 小节。
- **隔离。** U4 的 `codex` 车道在从 U2+U3 提交建的独立工作树里跑：runner 要求干净的工作树，主工作区有与本任务无关的改动。U3、U6 的孪生同步是 claude 车道，在主工作区跑；运行期间主代理不改 `docs/zh/**` 与 `README.md`，也不做提交、暂存、切分支。
- **串行原因。** U2 与 U4 都改 `tests/test_runner_contract.py`，所以 U4 等 U2+U3 提交。U6 改 U2 改过的同一批 md，并依赖 C1 的拒绝信息与 E1 的数据。
- **宽检查。** WSL 全量测试：U3 落盘后、U2+U3 提交前跑一次；U7 再跑一次，覆盖全部单元。Windows 两份 `.cjs`：U7 跑一次，原因是 U4 改 `run-codex.mjs`。执行者：主代理。结果记在本工单「Batch checks」。

## Batch checks

- WSL 全量测试（`for t in tests/test_*.py; do python3 "$t" || echo "FAIL $t"; done`），U2+U3 提交前：**passed**（2026-12-06，13 个退出码都是 0）。此前单独跑 `test_runner_contract.py` 时，`idle diagnostic` 与 `route validation` 各间歇失败一次，随后连续三次 24/24；这一次没有改 runner 代码，测试只改了两处断言，归为 spec 记录过的时间类间歇失败。
- WSL 全量测试，U7：**passed**（2026-12-06，14 个退出码都是 0，含新增的 `test_context_budget.py`；基线为 5a3a26e 加 U6 的全部改动）。其后只改了 `run-codex.mjs` 的一句 `preparation_stalled` 原因文案（见下条复核），`test_runner_contract.py` 复跑 25/25。
- Windows 原生 Node：`tests/test_runner_lifecycle_windows.cjs`、`tests/test_batch_lifecycle_windows.cjs`，U7：**passed**（2026-12-06，Node v24.19.0，从 WSL 经 `cmd.exe` 在 Windows 临时目录的 `plugin/`、`tests/` 副本上跑，两份退出码都是 0；代码基线 5a3a26e，副本已删）。6fb710c 改了 `run-codex.mjs` 的一句原因文案，所以在 fe7b35b 上重跑：**passed**（两份退出码都是 0，副本已删）。
- 插件内部第 3 层复核，U7（最多两轮）：GPT 写的 C1 代码由 Claude `advisor` 审；主代理写的英文散文由 `codex` 车道报告模式的 GPT `advisor` 审。
  - C1 代码，第 1 轮（`advisor-md`，`opus-5-5[medium]`，读 5a3a26e 的差异、契约与车道回执）：**ACCEPT**，无阻断项，3 条建议。(1) CLI 以退出码 0 退出且没有事件时也判 `preparation_stalled`，原因文案却说到了 30 秒准备上限：已核实成立，主代理改为「emitted no event before it exited or reached the 30-second preparation cap」，并在 `test_runner_contract.py` 的静默退出用例里断言原因文案；换回旧文案时该断言失败。(2) 批次回执里 `wide_checks[].reason` 由「invalid batch」改为完整校验信息：没有代码读它，内容更具体，保留。(3) 路由行模板 `ref=<non-empty reference>` 含空格、不能原样粘贴：路由行的 `ref` 一直读到行尾，空格合法，模板本来就要替换，不改。
  - 英文散文，第 1 轮（`codex` 车道报告模式，`gpt-6.2-sol[medium]`，会话 `01a24ca2-7bc2-77d1-b57f-bc57245f4857`，读 `43dd313..6fb710c` 的英文正文差异；回执 `complete`）：**REJECT**，8 条标为阻断。主代理逐条对照代码核实：
    1. `runners.md` 引用 SKILL.md "Escalation"，标签实为「Escalation — the ladder」：降为建议，不改。引文能唯一定位标签，C1 的 `next_action` 固定文案用同一写法。
    2. 续用窗口段没写「没有 `lane_finished_at` 的回执不算」，也没写 runner 只查说明非空：成立（D2 新写），已补。
    3. 报告模式优先级漏了 `verification_failed`（`run-codex.mjs` 在 `unexpected_diff` 之后先判它）：成立（7.0.0 之前的文字），已补，并把「未改动的工作树是 `complete`」改为「不是 `no_diff`」。
    4. 超时与中断的停止路径：Windows 直接 `taskkill /T /F`，没有 SIGINT 与 5 秒宽限：成立（之前的文字），已分 POSIX 与 Windows 写。
    5. 批次回执门段说「每个排队或运行中的契约都有新鲜标记」：成立。D1 压缩时删掉了标记交接的说明，现补回：非隔离契约的 runner 启动时以自己的标记替换调度器的，隔离契约的标记在 runner 退出前一直归调度器。
    6. 路由门引言说拒绝信息给出修正后的路由行，而路由档案不可读时只给恢复指引：成立（D2 新写），改为「路由错误时给出……」。
    7. 规则 3 没写同模派发跳过单元格检查：成立（之前的文字），加「除规则 5 的 `same-model` 外」。
    8. 规则 7 说「其他会话不检查」，而形如 agentId、本会话没有记录的目标会被拒绝：成立。D2 压缩时删掉了这一句，现补回。
  - 英文散文，第 2 轮（同一会话续接，只审第 1 轮修正的差异；回执 `complete`）：**REJECT**，3 条阻断，主代理核实都成立，都是措辞精度：(A) 续用窗口段还要写明时间戳无效的回执也不算，以及填了 `allow_stale_reuse_reason` 时整个检查跳过；(B) 批次标记交接：调度器先删标记再启动 runner，runner 规格校验通过后才取得标记，`spec_invalid` 时不取得，中间的短暂空档里停止会被阻断一次；(C) 路由门引言：读不到档位时模板按 `mainstay` 给出，派发的型号与 agent 文件推出的拨盘不在该格时，只改路由行仍会被拒绝。三处由主代理按代码改写。两轮上限已用完，没有开第三轮。交接前的顾问工具复核又指出其中两句不准，主代理对照代码再改：批次段「再次结束即成功」的原因其实是回执门在 `stop_hook_active` 时放行（`receipt-gate.py:52`），不是标记已在，改为「可能被阻断，再结束一次」，不写原因；路由门引言「同时改型号与 agent 文件」会把读者引向降级，改为「模板按那个档位给出：派生拨盘在别的档位时，写那个档位并补依据，或改型号与 agent 文件」。这几处修正都没有经过插件内部复核。第 1 轮第 1 条（"Escalation" 引文）作为建议保留不改。
- WSL 全量测试，第 3 层两轮修正之后：**passed**（2026-12-06，14 个退出码都是 0）。两轮修正只改 md 与上限表；Windows 两份 `.cjs` 在 fe7b35b 上重跑通过（见上条）。
- WSL 全量测试，交接前最后两句修正之后（只改 md 与 ADR）：13 个通过；`test_runner_contract.py` 失败一次，当时没有留下失败用例名，随后连续三次 25/25。这次改动不涉及代码，归为本工单与 spec 已记录的时间类间歇失败，但失败用例未确认。
- 上下文预算上限：第 1、2 轮的修正给 `runners.md`、`lanes-claude-code.md` 加了字。ADR 0043 决策 10 规定上限取「D2 定稿后的实测值加少量余量」，复核修正属于定稿，所以按最终实测重设：`runners.md` 28,956 字符，上限 29,900；`lanes-claude-code.md` 6,981 字符，上限 7,200；`SKILL.md`（29,545，上限 30,500）与 `routing-profile.md`（4,992，上限 5,200）不变。 实测随后的提交继续变化：a8724d1 为 `runners.md` 28,951、`lanes-claude-code.md` 7,044；第十节返工（B1、B2、S3）之后为 `SKILL.md` 29,686、`runners.md` 29,086、`lanes-claude-code.md` 7,141，都在上限之内，上限不变。
- 跨厂商终验（review.md 第十节，`ACCEPT-WITH-REWORK`）之后的返工，2026-12-06，未提交：
  - B1 与 B2 的新断言，以及 S3 的新断言，换回 a8724d1 的代码都会失败，换成新代码都通过。
  - WSL 全量测试 **passed**，14 个退出码都是 0：`test_route_gate` 46/46，`test_runner_contract` 25/25。
  - Windows 原生 Node v24.19.0 上两份 `.cjs` **passed**，退出码都是 0。这是 `run-codex.mjs` 改动之后、在当前工作区副本上跑的，副本已删。
  - 这次的自写改动只改拒绝与回执的提示文字，不改放行、拒绝与错误类别的判定（已有判定类测试全部通过），按判断卡不属于须第 3 层验收的正确性关键改动，所以没有再开插件内部复核。

## Comments

- 2026-12-06 U2（主代理）：英文正文按第九节第 3 小节 (1) 与上方逐行核对表改完，21 个文件。判断卡 2,995 降到 2,981 字符。
- 2026-12-06 U3（同模派发，`opus-5-5[high]`）：18 份孪生与 `README.md` 同步，第 1 层验收通过（抽查「声明」一节与 README 全部改动行；`test_zh_mirror` 19/19、`test_shipped_wording` 54/54；孪生里没有「姿态」「架构师」）。`README.md:141` 升级说明里描述 v5、v6 旧行为的两处 posture 保留，它们属于变更记录。删 Effort 段留下的双空行（英文与孪生各 10 个 agent 文件）由主代理当作局部修补收掉。
- 2026-12-06 U5（主代理）：E1 结果见 [../rule-frequency.md](../rule-frequency.md)。阈值在统计前定为「2 个及以下会话」。很少触发的两段：竞速两份填充、交接车道声明（都是 0 个会话）。
- 2026-12-06 U4（`codex` 车道，`gpt-6.2-sol[medium]`，会话 `01a24c8f-f266-7872-a755-a9edf65ada78`，按会话治理插件 6.7.0 的 runner 运行）：回执 `verification_failed`，8 条验证里 7 条通过；`tests/test_telemetry.py` 断言旧的拒绝文案失败。原因是契约缺口：C1-1 改了拒绝文案，而该测试不在 Files 里；`tests/test_runner_lifecycle_windows.cjs` 被契约列为保留项，它的夹具仍用旧标题 `## Tiers and choosing inside a cell` 与 `explorer` 报告角色。第 1 层验收：逐条核对标准 1–7 与 11 个文件的差异，全部满足；改动没有碰进程、信号、管道与计时器。三处夹具各一行，上下文已在主线程，由主代理作为新单元修补（`test_telemetry.py:182` 期望文案；`.cjs:61` 标题改为 `## Claude Code candidates`；`.cjs:68` 角色改为 `advisor`）。合入主工作区后 8 条验证全部通过。Windows 两份 `.cjs` 留给 U7。
- 2026-12-06 U6 英文（主代理）：按 ADR 0043 决策 3 与 E1 表裁减。竞速两份填充移进新文件 `race.md`，`SKILL.md`「Parallelism」留一行指针；交接车道声明并入车道表那一行与 `handoff-lane.md` 首段；`SKILL.md`「Session reuse」的超窗例外压缩，并写明 codex 车道把说明填进 `allow_stale_reuse_reason`。`runners.md`：spec 键表加 `allow_stale_reuse_reason`，回执键表加 `reason`、`next_action`；`no_diff` 与 `git_status_failed` 一段、`idle_timeout` 与 `timeout` 一段删去（处置由 `next_action` 给出；报告模式的 `git_status_failed` 规则「Report mode」已有）；「Rework tickets」第二段改为 runner 的窗口检查；报告模式写明 runner 拒绝其他角色。`lanes-claude-code.md`：effort 机制几段删去（第 3 行与路由门规则 6 已覆盖），路由门 8 条规则按新的拒绝信息压缩。字符数（D1 后到 D2 后）：`SKILL.md` 29,737 → 29,545，`runners.md` 29,237 → 28,162，`lanes-claude-code.md` 9,616 → 6,685。`tests/test_context_budget.py` 的上限取实测值加约 3%；人为撑大 `lanes-claude-code.md` 时该测试失败，复原后通过。spec 的判断卡字符记录改为 2,981。
- 2026-12-06 交接（主代理）：第九节第 1 至 4 步完成；第 5 步的测试全部通过（WSL 14 个，Windows 两份），插件内部第 3 层复核没有全部通过：C1 代码 ACCEPT；英文散文两轮都是 REJECT，第 2 轮的 3 条与交接前顾问指出的 2 条已由主代理按代码修正，但两轮上限已用完，这些修正没有经过插件内部复核。是否授权第三轮，或交第 6 步的跨厂商终验一并判定，由椰椰决定。
  - 请跨厂商会话先审这几段（英文与 `docs/zh/` 孪生）：`runners.md`「Rework tickets」第二段（续用窗口）；`runners.md` 批次「The receipt gate.」段；`lanes-claude-code.md`「The route gate」引言段。
  - 范围：`43dd313..HEAD`（提交 3075cc7、77ea710、5a3a26e、326a25d、6fb710c、fe7b35b 与其后的交接提交）。
  - 插件内部复核没有覆盖 `docs/zh/` 孪生与 `README.md`：它们只有 `test_zh_mirror`、`test_shipped_wording` 与 `worker` 自己的逐段对照。
  - 没有重写 `docs/manuals/7.0.0.html`，没有推送。终验通过后按第九节处理说明书重写（另起小工单）、版本发布与推送。
- 2026-12-06 第十节返工（主代理；孪生与 `README.md` 由同模 `worker` 同步）：
  - B1：`route-gate.py` 新增 `send_route_fix`。`SendMessage` 的拒绝模板保留目标的实际拨盘，档位取路由所写、且其格含该拨盘的档位，否则取最低的这类档位；工作者跑会话型号时也可取 `same-model`。依据种类沿用路由已写的合法种类。`tier_error` 与 `match_route` 加 `send` 参数，`SendMessage` 的提示不再要求改型号或 agent 文件；拨盘不在任何格时，提示开新代理。`test_route_gate.py` 新增 22b，往返校验 5 种情形：缺路由行、误写 `mainstay`、沿用已写依据、同模派发缺依据、同模工作者缺路由行。`lanes-claude-code.md` 引言补 `SendMessage` 一支，同时压缩措辞，字符数保持在上限之内。
  - B2：`run-codex.mjs` 新增 `claudeLaneError`；`routing-profile.mjs` 的 `validateRoute` 在格内没有 GPT 候选时返回 `claudeLane: true`。报告模式的 `explorer` 与无 GPT 候选的格，`next_action` 都改为「删除待处理规格、告知用户、改由 claude 车道派发」。`case_mode_validation` 与 `case_route_validation` 加了断言，后者还覆盖「格内有 GPT 候选时仍是改规格」。
  - S1：ADR 0030 第 3 行的「决策 8」改为「决策 7」。ADR 0030（决策 6、7）、0038（决策 14）、0014（决策 4、11、12）、0013（决策 7）补了指向 ADR 0042 与 0043 的反向指针。
  - S2：`README.md:60` 与 `runners.md`「Report mode」的口径对齐。
  - S3：`SKILL.md`「Re-routing」改为「会话建立之前的 runner 失败才改道；会话建立之后被时钟切断的，在窗口内续跑」；`runners.md`「Rework tickets」写明排返工票时删除旧的待处理规格。`receiptGuidance` 的改动：时钟切断时分三种（报告模式、没有会话 id、实现模式）；排新票的文案都要求删除旧的待处理规格；改道文案要求删除待处理规格并告知用户。`test_runner_contract.py` 新增报告模式空闲超时与无会话 id 超时两例。
  - S4：`test_shipped_wording.py` 新增退役词检查（`posture`、`architect`、`姿态`、`架构师`，`README.md` 除外）；在 `race.md` 里人为写入这些词时测试失败，复原后通过。字符数记录已更新（见上）。
  - S5：`case_route_validation` 的 `>= 2` 秒改为 `>= 1.9` 秒（回执时间戳截到毫秒）；`fake_stream` 终止事件之后的休眠由 0.9 秒改为 1.5 秒，`max_idle_ms` 上限由 800 改为 1200，`end_to_close_ms` 下限由 850 改为 1400。改后的上限仍能区分终止事件之后的空档。
- 2026-12-06 结项：椰椰转达跨厂商会话对第十节返工的复验结论：「跨厂商终验已给出 ACCEPT（零阻断、零新增建议）」。工单 10 标为 `resolved`，第十节返工随本次提交落地。下一步按第九节第 4 小节第 6 步另起小工单重写 `docs/manuals/7.0.0.html`，再发版与推送；两者都要椰椰当次授权。
