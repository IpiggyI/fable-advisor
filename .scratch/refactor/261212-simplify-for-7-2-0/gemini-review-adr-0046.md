# 对 Claude 合并稿与 ADR 0046 的复核与防过度设定审查汇总（带回 Claude 会话）

Status: resolved

日期：`2026-12-12`。复核范围：[merged.md](merged.md)、[claude-draft.md](claude-draft.md)、[ADR 0046](../../../docs/adr/0046-two-tiers-review-triage-worktree-slots.md)，对照基线 `fed33f0` 源码与 WSL 全量历史会话记录核验。

> **本次复核核心原则（2026-12-12 椰椰补充）**：避免重演 7.1.0 开发过程中「为了处理个别边界情况增加一大堆设定与代码」的问题。7.2.0 的定位是做减法与收敛；凡是可以用现有流程兜底、或历史上几乎未触发的边界，优先删减或延后，不提前造新机制。

---

## 一、查出的 4 处「为个别边界加设定」问题（建议直接砍掉或延后）

### 1. 决策 4：`xhigh` 硬校验（建议撤掉，改由 `*` 默认加事后观测）

- **过度设定表现**：删掉 `rescue` 档后，决策 4 又在 `route-gate.py` 与 `routing-profile.mjs` 对 `crux` 格内的 `xhigh` 加了完全相同的依据限制（`worker` / `explorer` 只接受 `failure` 或 `user-declaration`，`advisor` 只接受 `user-declaration`），本质上把 `rescue` 换皮复活成了隐性第三档，还连带引发三处边角补丁：必须豁免 `worker` `mainstay` 的 `sonnet-5-5[xhigh]`、`advisor` `crux` 遇 `low-confidence` 且 `codex` 不可用时 Claude 侧无合法拨盘、以及 `agy` 极复杂架构被迫借 `user-declaration` 绕门。
- **实证依据（已核实，WSL 全量历史主会话）**：无任何硬校验、无需写依据的 `worker` `mainstay` `sonnet-5-5[high*, xhigh]` 中，`high` 派发 `102` 次，非默认 `xhigh` 派发 **`0`** 次；全量 `claude` 车道派发里 `xhigh` 仅 `1` 次（同模派发）。近期台账里 `advisor` 跑 `xhigh` 多只是因为 7.0.0 表格中 `gpt-6.2-sol[xhigh]` 是 `advisor` `crux` 唯一 GPT 拨盘。没有不加硬锁就会首轮乱选 `xhigh` 的证据；路由门只查格式不查真假，硬锁反而可能诱导模型凑牵强的 `user-declaration` 扭曲信号。
- **精简做法**：
  - 删除决策 4 的硬校验及对 `agy-lane.md`、决策 6 的联动限制，`crux` 格内所有拨盘共用同一套 `crux` 依据，靠表格 `*` 默认标记约束常规选择。
  - 顺手可将 `worker` `mainstay` 的 `sonnet-5-5[high*, xhigh]` 简为 `sonnet-5-5[high]`（历史上 `xhigh` 为 `0` 次），让「`xhigh` 只出现在 `crux` 档」与心智模型完全一致。
  - 将复盘条件 3 改为事后观测：「发布后两周内，非 `user-declaration` 且非 `failure` 的首轮 `crux` 派发跳过 `*` 默认强度直选 `xhigh` 达 `3` 次以上 → 排查指引缺陷或评估加硬校验」。
- *（若仍决定保留硬校验，须兜底：代码条件限定 `tier === "crux"`；明确 `advisor` `crux` `low-confidence` 替换策略；明确 `mainstay` 失败升 `crux` 是否允许跳过 `high*` 直跳 `xhigh`。）*

### 2. 决策 14：`run-codex.mjs` 文件内容哈希基线差分引擎（建议按原调查报告延后，本批不改 runner 变更检测）

- **过度设定表现**：为了防止「脏主工作区单跑合同空跑时漏报 `no_diff`」和「脏工作区报告模式跳过 `unexpected_diff`」两个极低频边界，决策 14 引入了一整套跨平台（WSL 与 Windows）文件快照与内容哈希引擎。对照 `plugin/scripts/runner-common.mjs:216-238` 与 `plugin/scripts/run-codex.mjs:743-804` 核查，只要做这套引擎，马上又会牵出一串边界补丁：
  1. 须按对称差计入「从基线消失的文件」（被删未跟踪文件或回退到 `HEAD` 的脏跟踪文件）；
  2. 须过滤 `.fable-advisor/` 目录前缀，否则未忽略 `.fable-advisor/` 的仓库里运行器每 60 秒自写心跳标记与验证日志会改变内容哈希，删掉 `dirty_baseline` 跳过逻辑后反而导致长任务必报 `unexpected_diff`、空跑绕过 `no_diff`；
  3. 须将 `git status --porcelain` 改为 `-z --untracked-files=all` 防止中文等非英文文件名八进制转义导致读文件 `ENOENT`，并用 `lstat` 区分符号链接、已删条目与子模块，同时保留 `ADR 0019` 非 Git 目录兼容。
  这类跨平台文件系统与 Git 差分代码正是 7.1.0 反复卡审核的高危区域，而它想防的空跑在 5 秒后的 Tier 1 路径范围 `git diff <Files>` 验收里本就会立刻暴露，报告模式也已有 Codex `--sandbox read-only` 兜底。
- **精简做法**：回到 `worktree-isolation-discipline/problem-report.md` 原定方案（P2-4 延后观察）。本批**不改 `run-codex.mjs` 的变更检测代码**，保留既有 `dirty_baseline` 行为，仅在 `runners.md:11` 删除「单独执行者必须干净工作区」的前提，说明非干净工作区由主代理按 Tier 1 路径范围 `git diff` 与 `git status --porcelain -- <Files>` 核实目标文件确有变更；观察两周确有误报再单独评估是否立项。
- *（若仍决定本批实施决策 14，则必须把上述对称差、排除 `.fable-advisor/`、`-z` 与 `lstat` 及非 Git 兼容全部写进实现规格。）*

### 3. 决策 8：为「不算数」的审查者标签扩展 `rare_count` 台账解析与审计兼容（建议不动台账字段与解析代码）

- **过度设定表现**：决策 8 明确规定「审查者的标签不算数，账本记录的是 advisor 的标签而非主代理的定级」，且历史数据表明 GPT 在 41 条发现里只给了 2 条 `suggestion`、习惯把一切标成 `blocking`。为一套主代理不采信的顾问自标标签去修改 `runner-common.mjs` 解析正则、新增 `rare_count` 字段、修改 `audit-telemetry.py` 兼容新旧两套口径并补充全套测试——还要专门防 `rare` 这个普通英文词在标题里误匹配（`runner-common.mjs:347-385` 现行正则匹配整句任意位置）——属于典型的「为了机械对齐一个弱信号增加一圈代码设定」。
- **精简做法**：**不改 `runner-common.mjs` 的台账字段与 `audit-telemetry.py`**（这样 `ADR 0046` 影响范围也不必牵连 `audit-telemetry.py` 及其测试）。只在顾问提示词（`scenes/review.md`、`lane-preamble-report.md`、`advisor-*.md`）中要求每条发现写明 `file:line`、触发路径、真实用户后果与前置条件是否罕见；三档定级由主代理在复判时执行即可。原有 5 次解析归零的历史小缺陷按独立缺陷择机修，不与本次架构收敛绑定。
- *（若仍决定记录 `rare_count`，`findingLabel` 匹配 `rare` 时必须锚定在标题或标签开头，例如 `^rare(?:\b|\s*[(:：])` 与 `^罕见`，并在 `ADR 0046` 影响范围补列 `scripts/audit-telemetry.py` 与 `tests/test_audit_telemetry.py`。）*

### 4. 决策 7 / 9 / 10 的双套清单与「验收 / 停止」拆分，以及决策 3 的不重叠机械测试（建议拉直删减）

- **审查规则冗余与冲突**：
  - 决策 7 同时维护「ADR 0039 八类阻断后果」和「五类窄红线」两张清单，又把「结构与质量意见」塞进中档 `suggestion`，导致决策 9 被迫把「验收」和「停止」拆成两套绕口令（「验收只看 `blocking`；停止看有没有新的 `blocking` 或 `suggestion`，但改了代码才审下一轮」），还与决策 10（「同处连续两轮被标出高于 `rare` 就停打补丁：删掉、一次性简化、问椰椰」）打架——按字面，GPT 连提两轮结构建议就会触发删掉或重写。
  - **精简做法**：拉直为三档清晰职责，不再拆「验收」和「停止」两套口径：
    - **高（`blocking`）**：常见使用下会出现的实质缺陷（含契约明文点名场景与契约已列验证命令未执行），或五类不可逆伤害红线（越权/认证绕过、凭据或跨用户数据泄漏、不可恢复数据丢失、计费错误、未经批准的不可逆外部写入，无论多罕见）→ 默认修，进返工票。
    - **中（`suggestion`）**：常见使用下真实影响用户的非阻断功能小问题 → 主代理按修复代价自定（修或在回复中说明）。
    - **低（`rare`）**：需要罕见前提且不越上述不可逆红线的问题，以及纯风格与结构润色 → 只列出来，不修。
    - **统一停止与停补**：只有主代理重判为高优（或主代理决定必修的功能缺陷）才打回返工、触发下一轮审查、以及计入「同处连续两轮停打补丁」；没有新增高优问题即验收通过并结束审查。
- **决策 3 的「两档不重叠」新机械测试**：在 `tests/test_routing_profile_parity.py` 专门写代码检查两档同型号不重叠且强度递增，守护的是「自动升档不降级」——但 `basis=failure` 自动升档在 350 次历史派发里只触发过 **`0` 次**，且两档表总共只有 6 个格子，人工一眼可见，新加硬测试反而可能在日后调表时制造无谓摩擦。建议省去这项新增测试。

---

## 二、经复核建议保留的精简高价值改动

1. **两档路由与档案瘦身（决策 1、2、3、5、6 精简版）**：删 `rescue` 档、R3、段位表、价格、速度与 `Declared assumptions`；`explorer` `crux` 保留 `opus-5-5` 作次选。这部分是纯粹的减法（只删代码与文字），能直接为 `SKILL.md`（现仅余 3 字符）腾出预算。
2. **决策 7 窄红线思路**：按 `test_telemetry.py` 样本收窄为五类不可逆伤害（补明「契约明文验证命令漏跑属已发生遗漏，不参与罕见频率降级」即可）。
3. **决策 10 与决策类型门分界**：一句划清「审查同处两次不派 `--scene check`，门清单此项仅管实现失败」，零代码成本且直接阻断保守循环。
4. **决策 12 与 13 工作树纪律**：单写、只读评审、宽检查不建树；「新契约 `Files` 无预存未提交改动」（限定为新契约，不限 R1 返工票）；同任务内固定槽位复位复用保留构建缓存（写明用 `git clean -fd` 不带 `-x`，复位前保存回执并清理槽位内 `.fable-advisor/pending/`）；`run-batch.mjs` 本版不改。

> **采纳全部精简建议后的 7.2.0 形态**：代码改动收口为**纯删减**（仅从 `route-gate.py`、`routing-profile.mjs`、`run-codex.mjs` 及对应测试移除 `rescue` 档），零新增跨平台文件快照引擎、零新增标签正则解析器、零新增隐性第三档硬锁、零新增表结构束缚测试；审查收敛与工作树纪律全部以精炼散文落地，真正实现「给体系做减法」。

---

## 三、待椰椰在 Claude 会话中最终拍板的 4 个开关

1. **决策 4（`xhigh` 硬校验）**：撤掉硬校验改由 `*` 默认加复盘观测？（顺带是否把 `worker` `mainstay` 的 `sonnet-5-5[high*, xhigh]` 简为 `sonnet-5-5[high]`？）
2. **决策 14（基线差分引擎）**：按原报告延后、本批不改 `run-codex.mjs` 变更检测（仅改 `runners.md` 靠 Tier 1 路径核对），还是仍要本批实施？
3. **决策 8（`rare_count` 台账解析）**：不动台账字段与解析代码、仅靠提示词与主代理复判落地，还是仍要改代码加 `rare_count`？
4. **决策 7 / 9 / 10（审查三档拉直）**：按上面把纯风格结构意见归低档只列不修、且让再审与同处两轮停补统一只看高优（同时省去决策 3 的不重叠新测试）？

## Comments

- 2026-12-13 文档整理清账：状态由 `ready-for-human` 改为 `resolved`。已随版本发布，依据见 `.scratch/refactor/261213-reorganize-process-docs/issues/01-converge-statuses.md` A 组。
