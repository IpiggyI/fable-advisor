# 04 — 修复 `run-codex.mjs` 中文分组计数与 `audit-telemetry.py --since` 预过滤

Status: resolved

依据：[ADR 0045](../../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 9；直接承接：[反馈工单 02](../../../feedback/261212-review-usage-after-7-0-0/issues/02-codex-advisor-chinese-finding-count.md) 与 [反馈工单 03](../../../feedback/261212-review-usage-after-7-0-0/issues/03-audit-telemetry-since-prefilter.md)。 前置依赖：[工单 02](02-agy-runner-and-profile-plumbing.md) 的共用内核原样搬移先合入，因为两张工单都改 `plugin/scripts/run-codex.mjs`。

## Objective

修复 7.0.0 上线核查中发现的两项代码缺陷，并让官方复盘脚本支持 7.1.0 新增的 `edit_gate`、`lane: "agy"` 及 `Bash` 改码抽检口径：
1. 修复 `plugin/scripts/run-codex.mjs:935` 在处理中文分组小标题报告时漏计 `blocking_count` 与 `suggestion_count` 的问题；
2. 修复 `scripts/audit-telemetry.py:354-360` 忽略 `--since` 预过滤导致 WSL 跨盘扫描超时的问题，并补充 7.1.0 事件的复盘统计口径。

## Files

- 修改：`plugin/scripts/run-codex.mjs`（以及抽离后供 `run-agy.mjs` 共用的评审发现计数辅助函数）
- 修改：`scripts/audit-telemetry.py`
- 测试：更新 `tests/test_telemetry.py` 与 `tests/test_audit_telemetry.py`

## 详细要求

### 1. 评审发现计数兼容中文分组与前置标签（`plugin/scripts/run-codex.mjs`）
- 抽取或重写 `mode === "report" && role === "advisor"` 的 `blocking_count` / `suggestion_count` 解析逻辑（若工单 02 抽离 `runner-common.mjs` 可直接共用），兼容以下全部真实输出格式而不误计数：
  1. 原有英文行首标记（如 `- blocking: ...`、`1. **blocking**: ...`、`[blocking] ...`）；
  2. 中文前置标签（如 `- **阻断（blocking）**：...`、`* **建议 (suggestion)**: ...`、`1. [blocking] ...`）；
  3. 分组小标题下的列表条目（如小标题为 `**阻断（blocking）**`、`### 阻断 (blocking)`、`## Suggestions (suggestion)` 等，在其后续连续列表条目或编号条目上累计计数，直到下一个分组小标题、一级/二级章节标题或无发现声明；若标题下声明「无」或仅普通段落且无列表项，不误计为 1；当同一份报告内某组既有分组标题又有逐条行首标记时，不重复翻倍计数）。
- 在 `tests/test_telemetry.py` 补全覆盖以上全部格式的单元测试（包含 `c096f052` / `4552492e` 真实出现过的 `**阻断（blocking）**` + `**建议（suggestion）**` 脱敏样例）。

### 2. `scripts/audit-telemetry.py` `--since` 预过滤与 7.1.0 统计扩展
- **预过滤逻辑（`read_homes`）：**
  - 传入 `--since` 时，先从两端的 `telemetry.jsonl` 与 `flags.jsonl` 收集在 `since`（含适当负缓冲如 `since - 1 天`）之后出现过事件的所有 `session_id` / `main_session_id` 白名单；
  - 遍历 `<config>/projects/*/*.jsonl` 时先读取主会话文件的 `stat().st_mtime`（若存在同会话 `subagents/` 目录则一并看其下最新修改时间），若最新 `mtime` 早于 `since - 1 天` 且会话 ID 不在白名单中，直接跳过 `open` 与逐行 `json.loads`；
  - 保留硬兜底：即使旧 `mtime` 被外部修改或保留在旧时间戳夹具里，只要该会话在台账或打点中于 `since` 之后出现，仍强制解析；未传 `--since` 时全量扫描行为不变。
- **7.1.0 复盘口径扩展：**
  - 读取 `telemetry.jsonl` 的 `edit_gate` 事件，在汇总输出中统计：`deny` 与 `allow_after_deny` 次数、原因分布（`missing_unit` / `readonly_unit` / `unrejudged_after_gate`）、同一条用户消息内被拒后仍无 `Unit:` 强行二次写入率（不含 `false_positive: true` 的）、被拒后补齐合法 `Unit:` 行的转化率，以及记为误拒（`false_positive: true`）的次数（直接支撑 ADR 0045 复盘条件 2 与 8）；
  - 读取 `runner_receipt` 中 `lane == "agy"` 的记录，单独汇总 `agy` 车道派发次数、`error_class` 分布与 `unexpected_diff` 计数（不与 `codex` 混计，以支撑 ADR 0045 复盘条件 4、5）。原先还有按 `isolation_mode` 分列的次数与重合路径，2026-12-12 由工单 07 随副本隔离与快照一起删去；
  - 汇总统计未经过 `Edit`/`Write` 钩子、经 `Bash` 内联脚本修改交付物的会话抽检次数，监控 `edit-gate` 已知 `Bash` 盲区。
  - 列出主线程改了交付物、却没有插件 `advisor` 回执（`runner_receipt` 中 `role == "advisor"`，或 `claude` 车道 `advisor` 派发）的会话，供 ADR 0045 复盘条件 7 抽查。
  - 删去「宿主 advisor 调用」一栏（`scripts/audit-telemetry.py` 第 145、250、578、616 行；ADR 0045 决策 13）；`0038-3` 不把宿主 `advisor` 算作派发的判定保留。
- 在 `tests/test_audit_telemetry.py` 补充测试：
  - 旧 `mtime` 且未入台账的记录在 `--since` 下被跳过；
  - 旧 `mtime` 但台账已有 `since` 之后事件的会话仍被读取；
  - `edit_gate` 拦截/二次通过统计、`lane: "agy"` 统计、`Bash` 改码统计与「无插件 `advisor` 回执」会话列表正确输出，且 `--redact` 保持路径脱敏；
  - `tests/test_audit_telemetry.py` 第 79、103 行对「宿主 advisor 调用：1」的断言随该栏删去，第 71 行用例改为只验证宿主 `advisor` 不算作派发。

## Interfaces & Constraints

- `scripts/audit-telemetry.py` 继续只使用 Python 标准库，禁止硬编码任何本机用户名或路径。
- `blocking_count` / `suggestion_count` 语义保持整数计数，不改变现有 `runner_receipt` JSON 键名。

## Verification

- 运行 `python3 tests/test_telemetry.py` 与 `python3 tests/test_audit_telemetry.py`，全部用例通过。
- 在 WSL 下用双侧真实家目录执行计时验证：
  `python3 scripts/audit-telemetry.py --home <wsl-home> --home <win-home> --since 2026-12-07 --redact`
  确认在数秒至十余秒内完成并输出完整报告（对比修复前 `> 90s` 超时）。

## Comments

### 2026-12-12 契约定稿（主代理）

- **计数代码的位置：** 工单 02a 已把 `runner_receipt` 的记录逻辑（含 `verdict`、`blocking_count`、`suggestion_count`）搬到 `plugin/scripts/runner-common.mjs` 的 `recordReceipt`，`run-codex.mjs` 与 `run-agy.mjs` 共用。本工单改 `runner-common.mjs`，`run-codex.mjs` 不改。
- **口径的源：** 主代理先改了 ADR 0041：台账表加 `edit_gate` 一行；`runner_receipt` 一行写明 `agy` 车道、发现条数的计法，并为 `agy` 新增 `isolation_mode` 与 `real_tree_overlap` 两个字段；会话记录的读法删去宿主 `advisor` 的统计，补 `--since` 预过滤与交付物路径两条；复盘口径表加 0045-2、0045-4、0045-5、0045-7、0045-8 与「Bash 改码抽检」，「另外输出」加 `edit_gate` 与 `agy` 的汇总。worker 照表实现。新增两个字段是因为台账原来没有隔离方式，也没有规格 `files`，复盘脚本算不出复盘条件 4 要的重合路径。
- **真实样本与期望条数**（本仓库 `.fable-advisor/receipts/<哈希>.json` 的 `codex_final_message`；现行解析记的条数在括号里）：`78a379df`（`` - **`blocking` · 5。** ``）阻断 4、建议 0（未记）；`f9aa9b84`（`- **阻断｜D15。**`、`- **建议｜调用示例。**`）4、1（未记）；`c86053cf`（分组标题 `**阻断项**`、`**建议项**` 下的列表）4、1（未记）；`db5f5896` 3、1（未记）；`5dd8108c`（编号条目，只有 `9. **未修复完整，blocking。**` 是发现，`**已修复。**` 不算）1、0（记 0、0）；`92e9b6cb`（`- **blocking** …`）4、0（记 4、0）；`e2bee6c4`（`- blocking 1d/1f：…`）5、0（记 0、0）；`a223ee96`（`- **blocking（返工 2）** …`）1、0（记 0、0）。
- **裁决词：** 本会话 2026-12-12 的几份 Tier 3 验收 spec 让 advisor 第一行写 `ACCEPT` 或 `REWORK`，与插件 advisor 的裁决词（`ACCEPT`、`ACCEPT-WITH-REWORK`、`REJECT`）不一致，所以这些回执的 `verdict` 记为 `null`。这是主代理写 spec 的问题，不改解析；之后的验收 spec 用插件的裁决词。

### 2026-12-12 执行与第 1 层：修正契约

- **执行：** codex 车道 `worker`，`gpt-6.2-sol[medium]`，会话 `01a26a67`，回执存档 `.fable-advisor/review/04/worker-receipt.json`，`complete`，7 项检查全部通过；差异按文件存档在 `.fable-advisor/review/04/*.diff`。worker 另报一个缺口：`real_tree_overlap` 不在台账截断列表里，40 条路径时整条 `runner_receipt` 写不进台账。
- **第 1 层（主代理）：** 范围外文件哈希不变；逐行读过 `runner-common.mjs`、`run-agy.mjs`、`audit-telemetry.py` 的差异。用两侧真实家目录跑新复盘脚本（`--since 2026-12-07 --redact`，输出只写会话临时目录）：退出码 0，用时 163 s，其中 Windows 家目录约 147 s，本机家目录 0.9 s。测量：从 WSL 用 `os.scandir` 列出 Windows 家目录全部 7,116 个会话记录并各 `stat` 一次用时 14.6 s，只列不 `stat` 1.0 s；脚本对每个文件先 `Path.resolve`（跨盘时每个路径分量一次 `lstat`）再预过滤，耗时在这里。
- **问题与归因：**
  1. 截断列表缺 `real_tree_overlap`：契约缺口，契约把 `telemetry.mjs` 列为不改。
  2. 不在标签里的「阻断」「建议」开头的普通句子被计为发现；3. 分组下缩进的子条目被另计、缩进续行结束分组；4. `project_path` 加了 edit-gate 豁免，改变了 0038-1、0038-2 的口径（ADR 0045 的触发依据是旧口径下的 11/24，口径变了前后不可比）；5. `--since` 下的耗时未达标。2、3、4 的部分原因是主代理写的 ADR 0041 措辞不够精确。
- **处理：** 主代理先修订 ADR 0041（写入规则的截断列表加 `real_tree_overlap`；发现条数计法写明中文词只在标签或分组标题里算、缩进行属于上一条；「交付物路径」一条只用于 0045-7 与 Bash 抽检），再按修正契约在同一会话续用，Files 加 `plugin/scripts/telemetry.mjs` 与 `plugin/hooks/telemetry.py`（只改 `LIST_FIELDS`）。修正契约存档 `.fable-advisor/review/04/rework-1.json`。

### 2026-12-12 修正契约结果与第 1 层（第 3 层未派，交接）

- **修正契约结果：** 同一会话 `01a26a67`，回执存档 `.fable-advisor/review/04/rework-1-receipt.json`，`complete`，6 项检查通过；差异存档 `.fable-advisor/review/04/rework-1-*.diff`。`real_tree_overlap` 进了两端写入器的截断列表；不在标签里的中文词不再计数，缩进子项与续行归入上一条；0038-1 恢复原取路径规则，edit-gate 豁免规则只用于 0045-7 与 Bash 抽检（新函数 `deliverable_path`）；预过滤改为逐项目目录 `os.scandir`、每个文件至多 `stat` 一次，配置目录按 `projects` 目录去重。
- **第 1 层（主代理）：**
  - 范围外文件哈希不变（ADR 0041 是主代理派发前改的）。
  - 两侧真实家目录（`--since 2026-12-07 --redact`，输出只写会话临时目录）：用时从 163 s 降到 **15.3 s**，退出码 0；各条件计数与第一次运行一致，0038-2、0039-1 各多 1 个来自本会话新写的判断行与裁决。
  - 测试文件里 8 份真实样本按 Comments「契约定稿」的期望条数断言，测试里没有本机路径。
  - WSL：`test_telemetry` 19、`test_audit_telemetry` 16、`test_agy_runner` 30、`test_runner_contract` 27/27、`test_shipped_wording` 64/64、`test_edit_gate`、`test_receipt_gate` 17/17、`test_route_gate` 51/51 通过。Windows 原生：`test_telemetry` 19、`test_audit_telemetry` 16（1 个跳过）、`test_agy_runner` 30（3 个跳过）通过。
- **主代理修补（R1 本地修补）：** 修正契约把 0038-2 的原规则写错成「会话 cwd 之内、不在 `.fable-advisor/` 下」，worker 照做并写了测试。0038-2 原来不过滤路径（ADR 0041 该行列出「主线程改过的文件」）。主代理把 0038-2 改回原始路径（`write_paths(..., resolve=lambda _, path: path)`），测试改为 0038-1 仍过滤、0038-2 列出全部五个路径；新断言在修补前的脚本上失败、修补后通过。差异存档 `.fable-advisor/review/04/main-agent-repair.diff`。这处修补属正确性相关的自写改动，要随第 3 层一起审。
- **未做：** 第 3 层验收。椰椰 2026-12-12 指示与工单 07 合并做一次第 3 层，拨盘见工单 07「决定」。椰椰 2026-12-12 决定精简 `agy` 运行器（见[工单 07](07-simplify-agy-runner.md)），精简会删掉本工单加的 `isolation_mode`、`real_tree_overlap` 两个台账字段及相关复盘输出。先做工单 07，再对本工单（含工单 07 删字段后的状态）派第 3 层；评审 spec 里写明这两个字段已按工单 07 删除。工单 04 与 07 都改 `runner-common.mjs`、`telemetry.mjs`、`hooks/telemetry.py`、`scripts/audit-telemetry.py` 与相关测试，必须串行，任何报告模式运行都不能与 worker 同时进行。

### 2026-12-12 与工单 04、07 合并的第 3 层验收

- **派发：** codex 报告模式 `advisor`，`gpt-6.3-astra[medium]`（`mainstay`，椰椰指定），会话 `01a26acb`，经仓库里的 `plugin/scripts/run-codex.mjs`（已装的 7.0.0 运行器不认 `gpt-6.3-astra`）。范围：工单 04 的修正契约结果与主代理修补、工单 07 的精简、GPT 换成 `gpt-6.3-astra`。契约与回执存档 `.fable-advisor/review/tier3/`。
- **裁决：** `ACCEPT-WITH-REWORK`。工单 07 与 GPT 迁移没有阻断项。工单 04 两条阻断，主代理逐条对照代码复现，都成立：
  1. `runner-common.mjs` 的发现条数计数：`### **阻断项**` 这种标题里带粗体的分组标题，标签文字保留了 `**`，`阻断` 前缀匹配不上，下面两条发现漏计。复现：计数得 `(0, 0)`，应为 `(2, 1)`。
  2. `audit-telemetry.py` 的 `Bash` 改码抽检：`python3 - <<'PY'` 的 heredoc 正文被继续当 shell 命令解析，`if total > limit:` 的 `>` 被当成重定向，`limit:` 记成交付物路径。审阅给的例子 `0:` 恰好被 `ntpath` 当作盘符滤掉，换成多字符名字就会误计。
- **修补（主代理，按阶梯 R1 的本地修补）：** 分组标题去掉外层 `**` 再判断；`bash_targets` 在命令行结束时跳过 heredoc 正文到结束符那一行。两个新用例（`test_telemetry` 的 `bold_heading`、`test_audit_telemetry` 的只读 heredoc）在修补前失败、修补后通过。差异存档 `.fable-advisor/review/tier3/main-agent-repair.diff`。
- **修补后检查：** WSL 上 `test_telemetry` 18、`test_audit_telemetry` 16、`test_runner_contract` 28/28、`test_agy_runner`、`test_dispatch`、`test_routing_profile_parity` 22/22、`test_route_gate` 51/51、`test_shipped_wording` 64/64、`test_runner_lifecycle`、`test_plan_gate`、`test_edit_gate`、`test_receipt_gate` 17/17 全部通过；Windows 原生 `test_telemetry`、`test_audit_telemetry` 通过。
- **未做：** 这次修补没有单独再派第 3 层。椰椰指示只做一次合并验收；修补只有两处、各带一个在修补前失败的用例。
- 工单状态改为 `resolved`。
