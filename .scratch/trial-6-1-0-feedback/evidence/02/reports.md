# 契约 02 的两轮报告（主会话转存，2026-10-04）

车道：claude 车道同模派发，`worker-xh` 加 `opus`，agentId `a4de2b249a4aacff8`。两轮都在主工作目录里改。

## 第一轮（原契约）

改动：

- `SKILL.md`：同模派发的路由形式；D4 档位句；第一阶段的三条件取档、路由、依据种类表、`ref` 内容、「只查存在与格式，不查真假」；R1 与 "Rework tickets" 受窗口约束，新增 "Session reuse" 段（含 D3 例外措辞）；"Parallelism" 拆为 "Plan before the first dispatch" 与 "Wait only for real dependencies"，另有提交一段；第 1 层验收改写，第 2 层收窄，"Run each check once" 改写。
- `lanes-claude-code.md`：第 0 节加路由行（第一行）与前言指令（第二行），新增 "The route line" 与 "The route gate"（规则 1 至 8 与三个覆盖缺口）；第 1 节加路由字段，grok 要求 `model` 与 `effort`；第 4 节加回执字段与并发契约的工作树隔离（删除工作树前先存回执和日志）；"Rework tickets" 写明时间来源；"Grok deltas" 同步。干净工作树规则保留。
- `lanes-cursor.md`：`Task` 的路由只有文本规则；`resume` 用档案的窗口；Shell 跑 codex runner 带路由字段。
- `lane-preamble.md`：共用昂贵准备的检查和调用方自己的渲染、人工检查归调用方的批次。
- 四份中文孪生逐段同步，行形对照 164/164、195/195、32/32、7/7 一致。

检查：`test_shipped_wording.py` 41/41；`test_zh_mirror.py` 16/16；`Tiers split by model` 不再出现；`Route:` 在 `lanes-claude-code.md` 第 34、41 行。

报告的缺口（主会话已在修正契约里处理）：Cursor `resume` 的时间来源；Cursor 并发隔离；路由被拒时的错误类；中文标题「会话续用窗口」（契约 01 已一致）；契约外的过时文字（`README.md:59`、agent 文件的 "did not open with it"、`CONTEXT.md`）；家族声明能否作 `crux` 的依据。

行为场景（引自当时的 `SKILL.md` 行号）：

- A（A、B 无共同文件，C 需要 A 的接口）：L136 并行派发；L133 并发契约各用独立工作目录；L136 需要的契约验收后即派、不等无关契约、只在需要宽检查独有的结果时才等；L162 宽检查在覆盖的契约落地并验收后跑一次。
- B（两张票改同一区域）：L132 并成一份契约，验收一次；L138 提交按授权和回滚边界拆，与验收分开。
- C（测试全过但差异实现了别的行为）：L158 读承载行为的文件的限定路径差异，「Tests prove the assertions they cover, not the whole contract」；L93 失败的验收开返工票。
- D（两份界面契约）：L162 渲染检查与主会话自己的渲染、人工检查都是宽检查，在覆盖的契约落地并验收后跑一次。

## 第二轮（修正契约，六项）

1. `lanes-claude-code.md` 路由闸门规则 2：单次派发的 `model` 优先于 `CLAUDE_CODE_SUBAGENT_MODEL`；`CLAUDE_CODE_SUBAGENT_MODEL_FORCE` 为真时宿主去掉 `model`，拨盘取 `CLAUDE_CODE_SUBAGENT_MODEL`，未设或 `inherit` 时取会话型号；别名按会话家族、重定向变量、锚点的顺序解析，读不到会话型号时跳过家族一步；附 `claude-sonnet-4-5` 被拒的例子。规则 5：会话第一条回复里的同模派发被拒。
2. 第 1 节：路由失败判 `spec_invalid`，在 CLI 启动之前；"Grok deltas" 两条同样写明（车道核对了 `run-grok.mjs` 第 150、151 行的 `requireString`）。
3. `SKILL.md` 第一阶段：型号或家族声明可作 `crux` 的 `user-declaration`，`ref` 写原话，不算 `rescue` 准入。
4. `lanes-cursor.md`：Rework 一条写明窗口从 `Task` 结果返回的时刻算起，用 `date -u +%Y-%m-%dT%H:%M:%SZ` 记进任务件，没有记录按超窗处理；新增 "Concurrent contracts" 一条：用 `best-of-n-runner` 单次尝试，或依次执行；Shell 跑的 codex runner 用自己的 `git worktree` 作 `--cwd`。
5. `README.md`：第 20 行档位句；第 59 行 grok 需要 `role`、`tier`、`model`、`effort`，`mainstay` 以上加 `basis`；第 60 行 codex 需要 `role`、`tier`；第 61 行报告模式的 `role`；第 78 行 R1 在窗口之内；第 93 行后一句路由闸门；升级段开头一句 v6.2.0。
6. 中文孪生同步第 1 至 4 项，行形对照 164/164、195/195、33/33、7/7 一致。

检查：`test_shipped_wording.py` 42/42；`test_zh_mirror.py` 16/16；`CLAUDE_CODE_SUBAGENT_MODEL_FORCE` 在 `lanes-claude-code.md` 第 48 行；`spec_invalid` 在第 84、86、88、140、178、189、190 行（84 是新的路由拒绝，189、190 是 grok 缺字段）；`README.md` 不再有旧档位句；`6.2.0` 在 `README.md` 第 127 行。没有暂存或提交。

报告的遗留（契约外，没改）：

- `README.md` 第 26 行仍写 "Grok family (catalog default, currently grok-4.7)"。
- `README.md` 第 65 行与 `lanes-claude-code.md` 第 17 行的型号解析顺序缺 FORCE 例外和家族一步，与规则 2 读起来有冲突。

第二轮已验收（接手会话，2026-10-04）：读了 `lanes-claude-code.md`「The route gate」与第 1 节、`lanes-cursor.md`、`README.md` 的限定路径差异，六项都有对应句子。中文孪生的语义仍留给批次的 advisor 验收。

## 遗留修正（接手会话派发，同模 `worker-xh` 加 `opus`，新会话）

第一张修正契约，三处遗留：

- `README.md:26` 的 grok 格改为 "Grok family (`grok-4.7`); the runner spec requires an explicit `model` and `effort`"。
- `README.md:65` 与 `lanes-claude-code.md:17`（含中文孪生）保留原顺序句不变，补上 FORCE 例外和别名的家族一步，并指向规则 2。锚点对应留给规则 2，因为它是路由闸门的映射，不是宿主行为。

检查：`test_shipped_wording.py` 42/42；`test_zh_mirror.py` 16/16；`grep -n 'catalog default' README.md` 无输出。主会话对照规则 2 读了四段原文，验收通过。

车道报告的两处契约外冲突，主会话核实后作为新票发给同一会话（窗口之内、同一区域、同一拨盘）：

- `lanes-claude-code.md:3`（含中文孪生）：省略 `model` 时跑 `CLAUDE_CODE_SUBAGENT_MODEL`，该变量未设时跑会话型号，路由闸门拒绝这样的派发。
- `README.md:62`：同模派发取代的是「填充表点名的别名」，不再写「默认 `opus` 别名」（契约 01 之后 worker 也配 `sonnet`）。

检查同上，外加 `grep -n 'default \`opus\` alias' README.md` 无输出。主会话读了三处原文，验收通过。line 3 没写 FORCE 例外，用指针指向规则 2。
