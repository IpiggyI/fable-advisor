# 7.1.0 开发产出评审验收记录

Status: resolved

- 评审日期：`2026-12-12`
- 评审范围：`fed0a97..fed33f0`（本地 `main` 的 `HEAD`，71 个变更文件，含工作区未暂存的 `issues/06` 第 81 行）
- 评审模型：跨厂商只读评审（Gemini 4 Neon (XHigh)）
- 上游依据：[ADR 0045](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md)、[ADR 0041](../../../docs/adr/0041-telemetry-and-audit.md)、[spec.md](spec.md)、[review-handoff-agy.md](review-handoff-agy.md)、[handoff-2026-12-12.md](handoff-2026-12-12.md) 及 [工单 01](issues/01-agy-cli-and-pretooluse-probes.md) 至 [工单 07](issues/07-simplify-agy-runner.md)
- 评审基线说明：已按终版定稿与全部中途需求修订核对（工单 07 精简后的原目录只读 `run-agy.mjs`、`gpt-6.3-astra` 全量迁移、插件规则与宿主自带 `advisor` 解绑、`plan-gate.py` 仅保留 `PreToolUse`、无锁冷却目录 `~/.fable-advisor/cooldown/`、家目录 `edit-gate` 标记目录 `~/.fable-advisor/edit-gate/`），早期草稿中被取代条款未作误报。
- 总体裁决：**`ACCEPT-WITH-REWORK`**（检出 **7 项 `blocking`**、**6 项 `suggestion`**；本文件仅记录问题清单供椰椰安排修复，本轮未修改任何交付物、未暂存、未提交）。

---

## 一、阻断项（`blocking`，共 7 项）

### B1 — 本地发布提交误入明确禁入库的审阅指引与既有脏文件

- **位置**：[review-handoff-agy.md](review-handoff-agy.md)（`:3, 11-12, 89`）、[.gitignore](../../../.gitignore)（`:1-6`）、[06-global-claude-md-sync-and-7-1-0-release.md](issues/06-global-claude-md-sync-and-7-1-0-release.md)（`:38, 81`）。
- **现象与触发路径**：执行 `git show --name-status fed33f0` 可见，提交 `fed33f0` 纳入了明确标注不入库的本地审阅指引和实施前已存在的 `.gitignore` 修改（新增 `.agent-discuss/` 一行）；若直接将该提交推送至 `origin/main`，会把本地交接指引一并发布到远端主分支。另外，工单 06 在提交后又追加了一行未暂存记录，导致工作区仍有未提交变更。本次核查确认 `problem-report.md`、`docs/多模型协助.md`、`ONBOARDING.md`、`outputs/` 及历史未跟踪草稿未被误提交。
- **违背的规格或 ADR 条款**：[review-handoff-agy.md](review-handoff-agy.md) 第 3 行要求本文件仅限本地跨会话使用、不入库且不随 7.1.0 提交或发布，第 11 至 12 行与第 89 行明确禁止将审阅指引与既有 `.gitignore` 脏改动并入 7.1.0 提交；[06-global-claude-md-sync-and-7-1-0-release.md](issues/06-global-claude-md-sync-and-7-1-0-release.md) 第 38 行要求严禁卷入未纳入本次发布的草稿。
- **最小修复方向**：在推送前将审阅指引从本地提交 `fed33f0` 中移出（例如通过 `git rm --cached` 撤出暂存并修正提交，同时在本地保留或删除该文件）；向椰椰确认 `.gitignore` 中的 `.agent-discuss/` 是否留在本提交内，并在最终提交前收口工单 06 的末尾记录。

### B2 — 市场清单描述仍宣称默认模型为 `gpt-6.2-astra` 且缺少 `agy` 车道

- **位置**：[marketplace.json](../../../.claude-plugin/marketplace.json)（`:4, 15`）、[plugin.json](../../../plugin/.claude-plugin/plugin.json)（`:4`）、[run-codex.mjs](../../../plugin/scripts/run-codex.mjs)（`:19`）。
- **现象与触发路径**：7.1.0 已将插件清单的描述更新为四阶段泳道与 `agy` 车道，并将 `DEFAULT_MODEL` 改为 `gpt-6.3-astra`。但市场清单仅升级了版本号，顶层 `metadata.description` 仍只列 `codex`、`claude` 与 `handoff` 三条车道，`plugins[0].description` 仍明文写有 `runner default gpt-6.2-astra`。用户或宿主执行 `claude plugin marketplace update` 时会读到与 7.1.0 实际默认模型矛盾的发布元数据。
- **违背的规格或 ADR 条款**：违背 [ADR 0045](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 5（GPT 路线迁至 `gpt-6.3-astra` 并移出 `gpt-6.2-astra`）以及文档一致性规则（更改使权威配置描述失真时须同步更新）。
- **最小修复方向**：将市场清单的 `metadata.description` 与 `plugins[0].description` 同步对齐到插件清单的 7.1.0 描述，移除 `gpt-6.2-astra` 过时默认值声明，并重跑 [test_shipped_wording.py](../../../tests/test_shipped_wording.py)。

### B3 — 快捷派发入口对带强度后缀的 `agy` 型号与旧 GPT 兼容型号一律误拒，且提示自相矛盾

- **位置**：[dispatch.mjs](../../../plugin/scripts/dispatch.mjs)（`:131-137, 300`）、[run-agy.mjs](../../../plugin/scripts/run-agy.mjs)（`:83-99`）、[run-codex.mjs](../../../plugin/scripts/run-codex.mjs)（`:29-35, 696`）、[agy-lane.md](../../../plugin/skills/orchestration/agy-lane.md)（`:18`）。
- **现象与触发路径**：在本地通过独立临时目录实测以下三条命令，均在路由校验处被错误拒绝：
  1. 运行 `dispatch.mjs --scene plan --tier crux --model gemini-4-neon-xhigh --basis-kind user-declaration --basis-ref test` 时，`buildSpec` 检测到型号带 `-xhigh` 后缀，提示用户传入 `--effort xhigh` 以匹配后缀。
  2. 用户按该提示追加 `--effort xhigh` 重跑（或对 `mainstay` 传入 `--model gemini-4-neon-high`）后，`main` 将未剥离后缀的 `gemini-4-neon-xhigh[xhigh]` 直接传给 `validateRoute`，结果仍被拒为表外拨盘。这使 `buildSpec` 中的后缀检查成为无法通过的死路径。
  3. 通过 `dispatch.mjs --scene check --model gpt-6.2-sol --effort medium` 请求兼容旧 GPT 型号时，`main` 未像 `run-codex.mjs` 那样按 `ROUTE_MODELS` 映射为 `gpt-6.3-astra`，直接拒绝合法兼容型号。
- **违背的规格或 ADR 条款**：违背 [ADR 0045](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 2 第 1 项与 [agy-lane.md](../../../plugin/skills/orchestration/agy-lane.md) 第 18 行（允许 `agy` 型号携带强度后缀且与 `effort` 一致或省略）、决策 5（旧 GPT 型号仍可请求并在路由检查时读作 `gpt-6.3-astra`），以及决策 12（`dispatch.mjs` 应对齐底层运行器的路由语义）。
- **最小修复方向**：在 `buildSpec` 中对带强度后缀的 `agy` 型号在未显式传 `--effort` 时自动采用该后缀，并在调用 `validateRoute` 前复刻 `validateSpecRoute` 的后缀归一化逻辑（同时对 `codex` 车道复用旧 GPT 型号映射表），补充对应回归用例。

### B4 — 续用轮次计数把未执行成功的失败回执算作完整一轮，阻断 `--force` 重试第 2 轮

- **位置**：[dispatch.mjs](../../../plugin/scripts/dispatch.mjs)（`:140-173`）、[run-agy.mjs](../../../plugin/scripts/run-agy.mjs)（`:350, 423-426`）、[0045-swimlane-workflow-agy-lane-and-edit-gate.md](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md)（`:168`）。
- **现象与触发路径**：在本地临时目录实测复现：
  1. 第 1 轮 `plan` 场景（`max_rounds: 2`）正常完成，写出含 `agy_conversation_id: "conv-1"` 的回执。
  2. 发起第 2 轮 `dispatch.mjs --scene plan --resume conv-1` 时，若 `agy` 处于冷却期、`agy_unavailable` 或运行被中断，`dispatch.mjs` 的 `checkCooldown` 对 `agy` 直接放行，随后 `prepareSpec` 先填充 `resumed_from: "conv-1"` 并写出 `error_class: "cooldown"`（或 `interrupted`、`agy_unavailable`）的回执。
  3. 用户按提示追加 `--force` 重试第 2 轮时，`roundNumber` 把第 1 轮回执与刚才的 `cooldown` 回执都计入计数，得出 `count = 2 >= limit = 2`，直接拒绝并报错达轮次上限，导致第 2 轮永久无法续用。`codex` 车道第 2 轮被中断或参数报错时存在相同问题。
- **违背的规格或 ADR 条款**：违背 [ADR 0045](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 2 第 5 项（`--force` 应可绕过冷却恢复执行）与决策 12（`max_rounds` 用于限制实际已进行的续用轮次；未运行或前置拒绝的回执不应耗尽轮次配额）。
- **最小修复方向**：在 `roundNumber` 统计时跳过未真正进入或未产生车道活动的失败回执（至少排除 `cooldown`、`spec_invalid`、`agy_unavailable`、`codex_unavailable` 与 `interrupted`，或仅计入具备有效 `lane_finished_at` 的回执），同步在 [ADR 0045](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 12 补明该口径，并新增冷却后 `--resume --force` 回归测试。

### B5 — 评审发现计数对带冒号粗体分组标题与英文 `- None` 报告产生错误计数

- **位置**：[runner-common.mjs](../../../plugin/scripts/runner-common.mjs)（`:347-385`）、[04-codex-finding-count-and-audit-prefilter.md](issues/04-codex-finding-count-and-audit-prefilter.md)（`:25`）、[test_telemetry.py](../../../tests/test_telemetry.py)（`:345-396`）、[review.md](../../../plugin/skills/orchestration/scenes/review.md)。
- **现象与触发路径**：使用 Node 直接实测 `findingCounts` 复现以下四类错误结果：
  1. 输入 `**阻断（blocking）**：\n- 无` 时，返回 `blocking_count: 1`（应为 `0`）。原因是分组标题正则要求 `**` 后紧接行尾，未兼容尾随中文或英文冒号；该行落入普通标签分支，把分组标题本身误计为 1 条发现，且未开启 `group`。
  2. 输入 `**阻断（blocking）**：\n- 第一条\n- 第二条` 时，返回 `blocking_count: 1`（应为 `2`），因为标题被算作 1 条而下方两条列表项全部漏计；输入 `### **阻断项**：\n- 第一条` 时，因尾随 `：` 导致外层 `**` 未剥离，返回 `0`（应为 `1`）；输入 `**阻断（blocking）**：无` 时返回 `1`（应为 `0`）。
  3. 输入英文分组无发现报告 `### Blocking\n- None\n\n### Suggestions\n- None.` 时，返回 `blocking_count: 1, suggestion_count: 1`（应均为 `0`），因为无发现排除正则只匹配中文 `无`，未覆盖英文 `None` 或 `No findings`。随包 [review.md](../../../plugin/skills/orchestration/scenes/review.md) 是英文模板，这会直接污染复盘条件 `0039-2`（`suggestion_count > 0`）。
  4. 输入 `## Non-blocking notes\n- Just a note` 时，因 `\b` 在连字符处断词，`Non-blocking` 被误判为 `blocking` 分组，返回 `blocking_count: 1`（应为 `0`）。
- **违背的规格或 ADR 条款**：违背 [工单 04](issues/04-codex-finding-count-and-audit-prefilter.md) 第 25 行（中文与英文分组小标题下列表项准确计数、标题下声明无发现不误计为 1）与 [ADR 0045](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 9。
- **最小修复方向**：在 `findingCounts` 中允许分组标题与去粗体正则携带可选尾随冒号 `[:：]`；将无发现判断扩展到英文 `none`、`no findings` 及同行 `标签：无 / None` 形式；在 `findingLabel` 中避免匹配 `non-blocking`；在测试套件补齐上述四种样例。

### B6 — 复盘脚本 `bash_targets` 在 heredoc 命令行含 `&&`、`||`、`|` 或 `;` 时同时产生误报与漏报

- **位置**：[audit-telemetry.py](../../../scripts/audit-telemetry.py)（`:291-328`）、[test_audit_telemetry.py](../../../tests/test_audit_telemetry.py)（`:368-390`）、[04-codex-finding-count-and-audit-prefilter.md](issues/04-codex-finding-count-and-audit-prefilter.md)（`:91-92`）、[0041-telemetry-and-audit.md](../../../docs/adr/0041-telemetry-and-audit.md)（`:102`）。
- **现象与触发路径**：使用 Python 直接实测 `bash_targets` 复现两条对称缺陷：
  1. 误报：输入 `python3 - <<'PY' && echo ok\nif total > limit:\n    pass\nPY` 或 `python3 - <<'PY' | cat\nif a > b:\n  pass\nPY` 时，脚本返回 `['limit:']` 与 `['b:']`。原因是解析器在遇到 `&&` 或 `|` 时即清空 `words` 且此时 `token` 不是换行，导致换行到达时 `heredoc_length` 读不到早先的 `<<'PY'` 而返回 `0`，整段 Python 正文重新被当作 shell 重定向解析，重现了工单 04 第 3 层原本要修的同类误报。
  2. 漏报：输入 `python3 - <<'PY' && echo ok\nopen("src/a.py", "w").write("x")\nPY` 时，返回 `[]`。原因是 `command_targets` 在 `&&` 处被调用时 `following` 为空字符串，导致 Python 脚本正文里的真实写文件调用完全未被扫描。
- **违背的规格或 ADR 条款**：违背 [ADR 0041](../../../docs/adr/0041-telemetry-and-audit.md)「复盘口径表」中的「Bash 改码抽检」口径与 [工单 04](issues/04-codex-finding-count-and-audit-prefilter.md) 第 91 至 92 行（heredoc 正文不得误作 shell 重定向解析，且须识别内联脚本写文件调用）。
- **最小修复方向**：在 `bash_targets` 中按物理行缓冲当前行内出现的 heredoc 声明队列（含对应命令的 `words` 与分隔符），直到遇到 `\n` 时依次消费各段 heredoc 正文、将正文交给对应解释器的 `script_targets` 扫描，并同步推进 `body_end` 跳过正文。补充含 `&&` 与 `|` 的只读和写入 heredoc 回归测试。

### B7 — 7.1.0 说明书存在多处事实表述错误、失效源码锚点与前后自相矛盾的发版状态

- **位置**：[7.1.0.html](../../../docs/manuals/7.1.0.html)（`:367, 736, 739, 759, 1092, 1159, 1435, 1485, 1490, 1582`）、[lanes-claude-code.md](../../../plugin/skills/orchestration/lanes-claude-code.md)（`:3-5, 9, 14-16, 20`）、[routing-profile.md](../../../plugin/skills/orchestration/routing-profile.md)（`:45`）、[SKILL.md](../../../plugin/skills/orchestration/SKILL.md)（`:16`）、[edit-gate.py](../../../plugin/hooks/edit-gate.py)（`:238-244`）、[06-global-claude-md-sync-and-7-1-0-release.md](issues/06-global-claude-md-sync-and-7-1-0-release.md)（`:3, 13, 43`）。
- **现象与触发路径**：逐项对照源码与提交 `fed33f0` 核实，发现以下直接事实与锚点错误：
  1. 夸大 `edit_gate` 台账写入时机（第 1092 行）：钩子总表写「`edit_gate`，拒绝时与拒后的第一次写入」，但实际 `allow_after_deny` 与第 1159 行正文一致，仅在拒后首次写入仍不满足放行条件或属于误拒时才写台账，合规补写判断行后的首次写入静默创建 `.seen` 且不写台账。
  2. 4 处源码锚点指向空行或错误规则：第 736 行的 `lanes-claude-code.md:14` 与第 739 行的 `lanes-claude-code.md:20` 均指向空行（实际应为第 3 行、第 9 行与 `routing-profile.md:45`）；第 759 行的 `lanes-claude-code.md:14-16` 指向空行与路由行段落而非代理文件加载段落（实际应为第 3 至 5 行）；第 367 行的 `SKILL.md:16` 实际是独立审阅者规则，并非节点所写的「不写契约，不经路由门」。
  3. 工单 06 状态过时（第 1435 行）：第 20 节工单表将工单 06 标为 `needs-triage`，下方第 1439 行声称取自各工单第 3 行的 `Status:`，但工单 06 第 3 行在提交 `fed33f0` 中已为 `ready-for-human`。
  4. 第 22 节与第 23 节自相矛盾（第 1485、1490、1582 行）：第 1485 行的修改行数（33 个修改，增 1,293 行，删 683 行）已计入两个清单的版本号升级差异，但第 1490 行仍写「两个版本字段在说明书写完后升到 7.1.0」，第 1582 行仍把「两个版本字段升到 7.1.0」列在尚未执行的待办项里。
- **违背的规格或 ADR 条款**：违背 [工单 06](issues/06-global-claude-md-sync-and-7-1-0-release.md) 第 13 行与第 43 行（说明书中每个行为陈述附带准确源码锚点，语法结构自洽且与代码及 ADR 0045 一一对应）。
- **最小修复方向**：修正上述 4 处源码锚点、收紧第 1092 行台账触发描述、将工单 06 状态改为 `ready-for-human`，并统一第 1490 行与第 1582 行关于版本字段已升级与待推送更新的状态表述。

---

## 二、建议项（`suggestion`，共 6 项）

### S1 — 复盘脚本的 Bash 派发识别遗漏 `run-agy.mjs` 与 `dispatch.mjs`

- **位置**：[audit-telemetry.py](../../../scripts/audit-telemetry.py)（`:390`）、[0041-telemetry-and-audit.md](../../../docs/adr/0041-telemetry-and-audit.md)（`:71`）。
- **现象与触发路径**：`read_assistant` 识别 Bash 派发证据时只匹配 `run-codex.mjs` 与 `run-batch.mjs`。当主会话加载编排技能后经 Bash 调用 `dispatch.mjs` 或 `run-agy.mjs`，且该调用因前置校验失败、冷却拦截或缺少 `CLAUDE_CODE_SESSION_ID` 未产生关联 `runner_receipt` 时，条件 `0038-3` 会将该会话误报为「加载编排技能但零派发」，条件 `0038-8` 也会漏记该次 Bash 派发证据。
- **违背的规格或 ADR 条款**：[ADR 0041](../../../docs/adr/0041-telemetry-and-audit.md) 第 71 行与脚本本身未同步扩展至 7.1.0 新增的两个外部入口。
- **最小修复方向**：在 `read_assistant` 的脚本名元组中补入 `run-agy.mjs` 与 `dispatch.mjs`，同步更新 [ADR 0041](../../../docs/adr/0041-telemetry-and-audit.md) 第 71 行并增加单元测试。

### S2 — 复盘条件 `0045-7` 把阶段 2 的 `agy` 规划回执或失败回执视为满足阶段 4 代码验收

- **位置**：[audit-telemetry.py](../../../scripts/audit-telemetry.py)（`:630-632`）、[0041-telemetry-and-audit.md](../../../docs/adr/0041-telemetry-and-audit.md)（`:100`）、[test_audit_telemetry.py](../../../tests/test_audit_telemetry.py)（`:355`）、[0045-swimlane-workflow-agy-lane-and-edit-gate.md](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md)（决策 13、复盘条件 7）。
- **现象与触发路径**：`review_writes` 判断会话是否完成插件 `advisor` 验收时，只要存在任意 `role == "advisor"` 的 `runner_receipt` 即排除该会话，不区分 `lane` 与 `error_class`。在 7.1.0 四阶段泳道下，凡经过复杂方案盲双轨（`lane: "agy"`，`role: "advisor"`）或界面文案评审的会话都会自动产生一条 `agy` 顾问回执，即便阶段 3 自写代码后跳过阶段 4 的 `codex` 第 3 层验收，也会被 `0045-7` 静默豁免；失败的 `spec_invalid` 或 `codex_unavailable` 顾问回执同理。
- **违背的规格或 ADR 条款**：当前实现符合 [ADR 0041](../../../docs/adr/0041-telemetry-and-audit.md) 第 100 行字面写法，但与 [ADR 0045](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 13 及复盘条件 7 监控「漏做第 3 层代码验收」的意图存在口径偏差。
- **最小修复方向**：若认可该收紧，同步更新 [ADR 0041](../../../docs/adr/0041-telemetry-and-audit.md) 第 100 行、`review_writes` 与对应测试：将 `0045-7` 的豁免限定为 `lane == "codex"` 且 `error_class == "complete"` 的 `advisor` 回执（或已派发 Claude 插件 `advisor`）。

### S3 — 同一合规助手消息并行发起两次写入时，`edit-gate.py` 会把第二次写入误记为 `0045-2` 并吞掉误拒标记

- **位置**：[edit-gate.py](../../../plugin/hooks/edit-gate.py)（`:238-245, 264-275`）、[03-edit-gate-and-plan-gate-hooks.md](issues/03-edit-gate-and-plan-gate-hooks.md)（`:46`）、[0045-swimlane-workflow-agy-lane-and-edit-gate.md](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md)（决策 6）。
- **现象与触发路径**：助手在同一条消息 M1 中先输出合法编程阶段 `Unit:` 行，再并行发起 `Edit` 调用 `T1` 与 `T2`。此时 M1 尚未刷入 transcript：`T1` 创建 `.deny` 并拒绝；`T2` 随即见到 `.deny` 已存在，进入 `allow_after_deny` 并创建 `.seen`，将 `reason_code: "missing_unit", false_positive: False` 写入台账（触发 `0045-2`）。等 M1 落盘、M2 重试 `T1` 时，`.seen` 已被占满，原本的 `false_positive: True` 不会再记录。
- **违背的规格或 ADR 条款**：偏离 [ADR 0045](../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 6 与 [工单 03](issues/03-edit-gate-and-plan-gate-hooks.md) 第 46 行中区分合规误拒与不合规二次写入的统计目的（常规串行写入无此问题）。
- **最小修复方向**：若实测并行首写频繁出现，可在 `allow_after_deny` 中仅在 `scope.writes` 已包含被拒 `tool_use_id` 时才判定并创建 `.seen`，或将误拒统计移至复盘脚本侧回溯 transcript 判定。

### S4 — `dispatch.mjs` 轮次超限报错使用中文，与同文件其余英文报错语言不统一

- **位置**：[dispatch.mjs](../../../plugin/scripts/dispatch.mjs)（`:163`）、[test_dispatch.py](../../../tests/test_dispatch.py)（`:448`）、[03-edit-gate-and-plan-gate-hooks.md](issues/03-edit-gate-and-plan-gate-hooks.md)（`:108`）。
- **现象与触发路径**：`roundNumber` 超限时抛出 `会话 ${id} 已达轮次上限，交用户裁决`，而同一文件其余所有报错字符串与全部 `plugin/**` 运行时脚本均使用英文。
- **违背的规格或 ADR 条款**：违背单文件单一语言约定及 `plugin/**` 发货文字使用英文的仓库惯例（见 [工单 03](issues/03-edit-gate-and-plan-gate-hooks.md) 第 108 行）。
- **最小修复方向**：将该报错改为英文（如 `Session ${id} has reached max_rounds (${limit}); stop and hand the options to the user.`），并同步更新测试断言。

### S5 — 7.1.0 说明书存在多处行号范围截断或越界、回执键遗漏 3 项及上限计数口径未限定

- **位置**：[7.1.0.html](../../../docs/manuals/7.1.0.html)（`:665, 795, 839, 844, 849, 996-1005, 1220, 1239, 1290, 1351, 1479`）、[runner-common.mjs](../../../plugin/scripts/runner-common.mjs)（`:362-383, 441-539, 541-627`）、[run-agy.mjs](../../../plugin/scripts/run-agy.mjs)（`:330-339`）、[audit-telemetry.py](../../../scripts/audit-telemetry.py)（`:486-523`）、[routing-profile.md](../../../plugin/skills/orchestration/routing-profile.md)（`:24-32`）、[SKILL.md](../../../plugin/skills/orchestration/SKILL.md)（`:125, 131`）、[test_context_budget.py](../../../tests/test_context_budget.py)。
- **现象与触发路径**：逐行核对 `<code class="src">` 范围与表格内容发现：
  1. 行号截断或越界：第 839 行 `runner-common.mjs:483-539` 漏掉包含独占创建与陈旧判断的 `claimMarker`（实际起于第 441 行）；第 844 行与第 1351 行 `runner-common.mjs:541-627` 越界进入 `reviewGitOutput`（冷却函数止于第 625 行）；第 849 行 `runner-common.mjs:362-374` 停在逐条标签与分组计数逻辑之前（实际止于第 383 行）；第 1220 行 `audit-telemetry.py:486-506` 停在收集活跃会话白名单的循环之前（实际在 509 至 523 行）；第 665 行 `routing-profile.md:24-30` 漏掉第 32 行过期说明；第 795 行 `SKILL.md:125` 与 `SKILL.md:131` 顺序与前句分句相反。
  2. 第 996 至 1005 行 `agy` 回执键表仅列出 26 个键，遗漏 `initializeReceipt` 返回的 3 个公共信封键（`receipt_version`、`cwd`、`spec_hash`）。
  3. 第 1290 行将字符上限对比写为「五个运行时文件改为七个」，未像第 1239 行与第 1479 行那样限定为 `test_context_budget.py` 内的文件数（若含判断卡则为六个增至八个）。
- **违背的规格或 ADR 条款**：[工单 06](issues/06-global-claude-md-sync-and-7-1-0-release.md) 第 13 行对源码锚点与内容完整性的准确性要求。
- **最小修复方向**：修复 `B7` 时顺带补全上述行号范围、补列 3 个公共回执键并注明第 1290 行的测试口径。

### S6 — 协调文档两处小瑕疵（ADR 0041 表格断行与 `spec.md` 状态未更新）

- **位置**：[0041-telemetry-and-audit.md](../../../docs/adr/0041-telemetry-and-audit.md)（`:95-97`）、[spec.md](spec.md)（`:3`）。
- **现象与触发路径**：[ADR 0041](../../../docs/adr/0041-telemetry-and-audit.md) 的「复盘口径表」在第 96 行多出一处空行，导致 `0045-2` 至「Bash 改码抽检」6 行脱离 Markdown 表格渲染为纯文本段落；任务总规格文件第 3 行仍为 `Status: needs-triage`，而工单 01 至 05 及 07 均已 `resolved`、工单 06 为 `ready-for-human`。
- **违背的规格或 ADR 条款**：仓库工单状态管理规范与 Markdown 格式规范。
- **最小修复方向**：删除 [ADR 0041](../../../docs/adr/0041-telemetry-and-audit.md) 第 96 行空行，并将 [spec.md](spec.md) 状态同步为 `ready-for-human`（发版收尾后改为 `resolved`）。

---

## 三、验证范围：已实测核实项与未复跑项

### 1. 本次在当前环境（WSL）已实测或逐行核实通过的项

1. **全量 19 份 Python 测试全部通过（退出码 0）**：
   - `test_agy_runner.py`（23 项）、`test_dispatch.py`（17 项）、`test_edit_gate.py`（18 项）、`test_plan_gate.py`（4 项）、`test_telemetry.py`（18 项）、`test_audit_telemetry.py`（16 项）、`test_runner_contract.py`（28 项）、`test_runner_lifecycle.py`（15 项 PASS）、`test_batch_scheduler.py`（6 组 PASS）、`test_routing_profile_parity.py`（22 项）、`test_route_gate.py`（51 项）、`test_receipt_gate.py`（17 项）、`test_session_start.py`（11 项，含 `delegation-card.md` `2,989 / 3,000` 字符）、`test_subagent_start.py`（4 项）、`test_flag.py`（8 项）、`test_gate_list_parity.py`（10 项）、`test_context_budget.py`（7 项：`SKILL.md` `25,997 / 26,000`、`runners.md` `11,923 / 15,000`、`batch-scheduler.md` `5,188 / 5,200`、`lanes-claude-code.md` `3,437 / 4,000`、`routing-profile.md` `4,961 / 5,200`、`plan-gate.md` `4,536 / 5,000`、`agy-lane.md` `5,399 / 6,000`）、`test_zh_mirror.py`（28 项）、`test_shipped_wording.py`（78 项）。
2. **全部 7 份 Node 脚本语法检查通过**：`node --check plugin/scripts/*.mjs` 全部退出码 0。
3. **关键边界与防回退核实**：
   - [run-codex.mjs](../../../plugin/scripts/run-codex.mjs)（`:788-790`）报告模式 `dirty_baseline` 跳过逻辑原样保留；`run-batch.mjs` 相对 `fed0a97` 零改动；`telemetry.mjs` 与 `hooks/telemetry.py` 经工单 07 清理后相对 `fed0a97` 零净改动。
   - [route-gate.py](../../../plugin/hooks/route-gate.py) 正向匹配 Claude 家族且 `RUNNER_SCRIPTS` 与 [hooks.json](../../../plugin/hooks/hooks.json) 的 Bash 快速匹配器已纳入 `run-agy.mjs` 与 `dispatch.mjs`；[receipt-gate.py](../../../plugin/hooks/receipt-gate.py) 按 spec 的 `lane` / `model` 路由到 `run-agy.mjs` 并对 `account_blocked`、`not_logged_in`、`cooldown` 给出准确指引。
   - 全部 11 对改动或新增的英文运行时文档与中文孪生逐行核对 11/11 语义一致，无宿主自带 `advisor` 残留，无工单 07 已删除字段残留。
   - 隐私与敏感路径扫描：`fed0a97..HEAD` 提交文件（含 3 份反馈工单）均无本机用户名或私有绝对路径泄露。
   - 说明书 HTML 结构校验：`html.parser` 零错误、25 个唯一 ID、31 条内链与 10 张流程图 94 条连线全部闭合、零外部链接，第 21 节全部 8 份字符预算与第 22 节不含 `.scratch/` 的 58 文件统计逐项精确核对通过。
   - 复盘脚本 WSL 单侧只读实测：`python3 scripts/audit-telemetry.py --home ~ --since 2026-12-07 --redact` 退出码 0，用时 `0.70` 秒，正常输出 `0045-*`、`edit_gate`、`agy` 与 `Bash` 改码抽检段。
   - 针对 `B3`、`B4`、`B5`、`B6` 均通过只读 Node / Python 探针在本地复现并验证输出。

### 2. 本轮未实际重跑、依赖既有记录的项

1. **Windows 原生生命周期与跨平台单元测试**：`tests/test_runner_lifecycle_windows.cjs`、`tests/test_batch_lifecycle_windows.cjs` 及 Windows 原生 `py -3` 测试（本轮仅核对 [spec.md](spec.md) 与工单 02、03、04、07 中的既有 Windows 通过记录，未在 Windows 临时副本重跑）。
2. **WSL 跨盘双家目录复盘计时实测**：`audit-telemetry.py` 带 Windows 家目录的 15.6 秒双侧实测（本轮仅实测了 WSL 单侧 `0.70` 秒，Windows 侧依赖 [工单 06](issues/06-global-claude-md-sync-and-7-1-0-release.md) 既有记录）。
3. **真实在线 `agy` CLI 脏仓运行与交互式 Claude Code 钩子会话实测**：[工单 01](issues/01-agy-cli-and-pretooluse-probes.md) 探针 1–4、[工单 03](issues/03-edit-gate-and-plan-gate-hooks.md) 两项计划模式交互核对与 [工单 07](issues/07-simplify-agy-runner.md) 双侧真实脏仓 `run-agy.mjs` 运行（依赖既有工单记录，本轮未发起真实在线模型调用或修改外部会话状态）。
4. **双端插件发布后抽检与全局 `CLAUDE.md` 替换**：尚未推送与执行双端更新，仍按 [工单 06](issues/06-global-claude-md-sync-and-7-1-0-release.md) 等待椰椰授权与发版后核验（已核实插件代码未擅自修改用户家目录的全局 `CLAUDE.md`）。

---

## 处理结果

2026-12-12 由 `.scratch/refactor/261212-simplify-for-7-2-0/issues/08-swimlane-7-1-review-fixes.md` 收口，随 7.2.0 发布（提交 `0ea9170`）：B1 改写本地历史（7.1.0 提交现为 `dccd4c6`）；B2、B3、B4、S4 修正；B7、S5 原地修正 7.1.0 说明书；S6 删去 ADR 0041 表内空行、`spec.md` 改 `ready-for-human`；B5、B6、S1、S2、S3 随台账删除（ADR 0047）失效。
