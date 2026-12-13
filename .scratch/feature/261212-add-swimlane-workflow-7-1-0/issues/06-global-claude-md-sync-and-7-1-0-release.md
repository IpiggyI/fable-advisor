# 06 — 双侧全局 `CLAUDE.md` 更新指引、7.1.0 说明书编写与发版

Status: ready-for-human

依据：[ADR 0045](../../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 10、11 及 `docs/agents/plugin-release.md`；前置依赖：[工单 01](01-agy-cli-and-pretooluse-probes.md)–[05](05-delegation-card-and-swimlane-docs.md) 全部验收完成。

## Objective

收口 7.1.0 发布前全部准备工作：编写自包含中文版本说明书 `docs/manuals/7.1.0.html`、完成两处版本号升至 `7.1.0` 与全量批次验证、产出可直接用于更新 WSL 与 Windows 双侧 `8` 份全局 `CLAUDE.md` 的替换片段（需椰椰确认或执行），并在取得椰椰当次授权后推送 `main` 并完成双端插件更新与实测抽检。

## Files

- 新增：`docs/manuals/7.1.0.html`（同模派发，要求每个行为陈述附带仓库源码或 ADR 锚点，主代理逐项核验）
- 修改（协调件，版本字段由主代理改）：`plugin/.claude-plugin/plugin.json`、`plugin` 版本升至 `7.1.0`；`.claude-plugin/marketplace.json` `plugins[0].version` 升至 `7.1.0`
- 仓外待更新（归椰椰确认或授权，不在本仓库内）：
  - WSL 侧 `<wsl-home>/.claude/CLAUDE.md`、`.claude-a/CLAUDE.md`、`.claude-b/CLAUDE.md`、`.claude-l/CLAUDE.md`
  - Windows 侧 `<win-home>/.claude/CLAUDE.md`、`.claude-a/CLAUDE.md`、`.claude-b/CLAUDE.md`、`.claude-l/CLAUDE.md`

## 详细要求

### 1. 全局 `CLAUDE.md` 替换方案（落实 ADR 0038 决策 18）
当前 8 份全局 `CLAUDE.md` 均含 6.x 遗留条款：
- `"Read and follow it only when one of these happens; otherwise do not load it"`
- `"you are about to edit a deliverable that an issue, spec, or task file governs, with no instruction that fixes your posture"`

在本工单提交一份清晰的双栏对比与完整替换文本，供椰椰决定并同步至双侧 8 份全局 `CLAUDE.md`：
- **基础版（必改）：** 删去 `"otherwise do not load it"` 与 6.x 任务件条件，按 ADR 0038 决策 18 改为：判断卡由插件在开场自动注入（主会话照卡判断工作单元、按分级在显式拍板流程关口发带分工表方案待拍板）；即将派发、续派、验收子代理/车道，或需启动复杂方案盲双轨与界面文案顾问时，加载 `fable-advisor:orchestration`（`mainstay` 档 `explorer` 除外）。
- **可选增强句（由椰椰决定是否加入）：** 是否附加一句常设声明，明确当命中判断卡委派默认或用户已拍板方案分工表时，视为已取得用户授权派发角色池子代理与外部车道，从而在入口层级正面覆盖套餐内置 `Agent` 工具说明里的 `"Do not spawn agents unless the user asks"`。

### 2. 版本说明书与版本升级
- 参照 `docs/manuals/7.0.0.html` 体例编写 `docs/manuals/7.1.0.html`：
  - 第一部分：7.1.0 完整运行机制（四阶段泳道协同、三级分级与带 `Unit:` 分工表的拍板流程关口、决策门 3/2 二分、判断卡、三角色三档路由与含 `gemini-4-neon` 在内的价格顺序、`codex` + `claude` + `agy` + `handoff` 四条车道、共用内核 `runner-common.mjs`、`agy` 原工作区只读运行与按工具事件判写入（工单 07）、GPT 换成 `gpt-6.3-astra`（ADR 0045 决策 5）与 `dispatch.mjs` 场景快捷派发、5 份场景模板、首次写入关口 `edit-gate.py` 与条件式 `plan-gate.py` 及各机械门禁、台账与复盘脚本）；
  - 第二部分：相对 7.0.0 的变更清单（7.0.0 上线核查发现、借鉴 `agent-cast` 吸收的 6 项运行器内核与场景模板、每项改动的原因、关联工单与 ADR 0045）。
- 经 `python3 tests/test_shipped_wording.py` 等校验并完成同模核验后，将 `plugin/.claude-plugin/plugin.json` 与 `.claude-plugin/marketplace.json` 同步升至 `7.1.0`。

### 3. 全量批次检查与双端发布（按 `docs/agents/plugin-release.md`）
- 按 `spec.md` 的 `## Batch checks` 逐项跑通全部自动化测试、Windows 原生运行器测试、`audit-telemetry.py --since 2026-12-07 --redact` 实测并记入 `spec.md` 结果栏。
- **需要椰椰当次授权：** 暂存并提交 7.1.0 交付物与协调件（不得使用 `git add -A`，严禁卷入 `.scratch/feedback/261212-review-usage-after-7-0-0/problem-report.md`、`docs/多模型协助.md` 或未纳入本次发布的草稿）、`git push origin main`、以及在 WSL 与 Windows 双侧执行 `claude plugin marketplace update fable-advisor` 与 `claude plugin update fable-advisor@fable-advisor`。
- 发布并重启会话后，按 `plugin-release.md` 第 5 节抽检双侧缓存版本目录 `7.1.0`，并在测试会话实测验证 `edit-gate.py`、`plan-gate.py` 与 `run-agy.mjs`（记录于 `## Comments`）。

## Verification

- `docs/manuals/7.1.0.html` 完整存在、语法结构自洽且与代码及 ADR 0045 一一对应；
- `spec.md` 中 `## Batch checks` 全部条目状态为 `passed`（无未豁免 `pending`/`failed`）；
- `git diff --cached --stat` 与 `git status` 干净可控，无敏感文件混入；
- 双侧插件更新命令退出码为 `0` 且缓存目录实际包含 `7.1.0` 新增文件（`run-agy.mjs`、`runner-common.mjs`、`dispatch.mjs`、`edit-gate.py`、条件 `plan-gate.py`、`plan-gate.md`、`agy-lane.md`、`scenes/`）。

## Comments

- 2026-12-12 主代理：全局 `CLAUDE.md` 替换方案（详细要求第 1 节）。
  - 现场核对：两侧各只有一份实体文件，`.claude-a`、`.claude-b`、`.claude-l` 下的 `CLAUDE.md` 都是指向同侧 `.claude/CLAUDE.md` 的符号链接；WSL 与 Windows 两份实体文件内容相同（去掉回车后 `diff` 无差异，大小 18,239 字节）。所以 8 份只需改 2 处。ADR 0038 决策 18 提到这段来自 prompts 仓库，若该仓库仍是来源，也要同步改。
  - 原文（第 127–131 行，整段替换）：

    ```
    - Orchestration: `fable-advisor:orchestration` holds the delegation rules. Read and follow it only when one of these happens; otherwise do not load it:
      - the user or an upstream instruction asks for orchestration or delegation, or you are about to edit a deliverable that an issue, spec, or task file governs, with no instruction that fixes your posture;
      - you are about to start reading that is wide, splits into independent parallel parts, or is needed only for its conclusion;
      - you are about to dispatch any subagent or lane, native roles and the handoff lane included, or to accept one's delivery;
      - you reach one of these points: committing to an architecture, data migration, API shape, or refactor strategy; overturning an established plan; changing a public interface or a cross-module dependency; relaxing acceptance criteria; the same problem failing twice.
    ```

  - 基础版（必改）：

    ```
    - Orchestration: the fable-advisor plugin injects its delegation card at session start. Judge each work unit by the card; at the plan-approval gate it names, present a plan with a `Unit:` assignment table and wait for approval. Load `fable-advisor:orchestration` before you dispatch, re-dispatch or accept a subagent or lane (a `mainstay` `explorer` excepted), and before you start a blind dual-track plan or a UI copy review.
    ```

  - 可选增强句（椰椰决定是否接在基础版后面）：

    ```
      When a delegation default on the card applies, or the user has approved a plan's assignment table, treat that as the user asking you to dispatch the role-pool subagents and lanes it names.
    ```

  - 变化：删去「otherwise do not load it」与 6.x 的任务件姿态条件；宽读取一条由判断卡的 `explorer` 默认承担，不再触发加载技能；决策类型门由判断卡指向 `plan-gate.md`，不再在入口列出；新增盲双轨与界面文案审查两个加载时机。增强句针对套餐内置 `Agent` 工具说明里的「Do not spawn agents unless the user asks」。
  - 未做：两份实体文件都没有改，等椰椰确认基础版与是否加增强句后由椰椰改或授权主代理改。
- 2026-12-12 主代理：复盘脚本端到端实测（批次检查第 4 项）。`python3 scripts/audit-telemetry.py --home <wsl-home> --home <win-home> --since 2026-12-07 --redact` 退出码 0，用时 15.6 秒；输出含 0045 各项、`edit_gate` 统计（deny 0）、`agy` 派发 14 次的 `error_class` 分布与 `Bash` 改码抽检 34 条。输出只放在会话草稿目录，没有写进仓库。
- 2026-12-12 说明书（同模派发 `opus-5-5[high]`，`worker`）：新建 `docs/manuals/7.1.0.html`，24 节，第一部分 01–16、第二部分 17–24；行为陈述带 `<code class="src">` 锚点。`worker` 自检：`html.parser` 无错配；25 个 `id`、31 个内部链接无缺失与重复；10 张流程图 94 条连线端点齐全；无外链；松散型号 0 命中、43 处拨盘写法合规；Playwright 1440/390 宽、浅深色截图后修了重叠与溢出。`worker` 报告的来源冲突中，主代理改了 ADR 0045 的五处过时陈述（`routing-profile.md` 字符数、四个不改的测试、工单 01 两项已由工单 03 实测、元字符集合、「被拒后转化率」）；其余记为说明（`agy` 把 `timeout_sec` 到期记为 `idle_timeout`，`reason` 写明是 `timeout_sec`；注入后的判断卡含插件路径，长于文件本身的 2,989 字符，上限按文件计）。
- 2026-12-12 第 3 层事实核查（`gpt-6.3-astra[medium]`，codex 车道报告模式，仓库内 `plugin/scripts/run-codex.mjs`，会话 `01a26b03`，回执存档 `.fable-advisor/review/06/manual-tier3-receipt.json`）：ACCEPT-WITH-REWORK，9 项 `blocking`，0 项 `suggestion`。主代理逐项对照代码核实后自修（`who=self`，单句级、有代码锚点）：第 02 节提示词首行按车道区分；第 09 节发现计数只在台账、不在回执；第 09、19 节冷却记录条件；第 10 节 `next_action` 不是固定一句；第 11 节只有 `init`、`step_update`、`result` 重置静默期限；第 02、13 节回执门的 `stop_hook_active` 放行；第 15 节 `subagents` 近期文件仍打开主记录；第 16 节复盘条件 7 排除已派 Claude 插件 `advisor` 的会话；第 22 节按版本升级后的工作树重数为 33 个修改（+1,293 −683）、25 个新增，共 58 个。修后复查：结构、锚点、连线、外链、型号写法全部通过，`test_shipped_wording` 78/78。未做第二轮核查：修改都是单句事实，主代理已逐条对照锚点核实。
- 2026-12-12 版本字段：`plugin/.claude-plugin/plugin.json` 与 `.claude-plugin/marketplace.json` `plugins[0].version` 升至 `7.1.0`，两份 JSON 可解析。
- 下一步（需椰椰授权）：按文件名暂存与提交、`git push origin main`、两侧 `claude plugin` 更新；全局 `CLAUDE.md` 两份实体文件的替换（基础版，是否加增强句）。
- 2026-12-12 椰椰授权「只提交」：按文件名暂存 71 个文件（含反馈工单 01–03，`problem-report.md` 不提交；反馈工单 03 的家目录路径改为占位符），`git diff --cached --check` 干净，本地提交 `fed33f0`。未推送、未做两侧更新；全局 `CLAUDE.md` 按椰椰选择用基础版，由主代理在两侧插件更新到 7.1.0 之后替换，现在没有改。
- 2026-12-12 推送与两侧更新已随 7.2.0 完成：7.1.0 提交在推送前改写为 `dccd4c6`（撤出不入库的审阅指引，见 `.scratch/refactor/261212-simplify-for-7-2-0/issues/08-swimlane-7-1-review-fixes.md`），与 7.2.0 发布提交 `0ea9170` 一起推送；两侧从 7.0.0 直接更新到 7.2.0。本工单只剩全局 `CLAUDE.md` 两份实体文件的替换，由椰椰手动做。批次检查第 4 项（复盘脚本实测）因 ADR 0047 删除脚本而无法再跑。
