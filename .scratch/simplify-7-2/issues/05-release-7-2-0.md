# 05 — 7.2.0 说明书、版本字段、批次检查与发布

Status: needs-info

依据：[ADR 0046](../../../docs/adr/0046-two-tiers-review-triage-worktree-slots.md) 决策 17；`docs/agents/plugin-release.md`；`AGENTS.md`「Plugin release & local update」。前置依赖：工单 [01](01-two-tier-routing-code-and-profile.md)、[02](02-two-tier-doctrine-prose.md)、[03](03-review-findings-three-levels.md)、[04](04-worktree-on-demand-and-slots.md)、[06](06-runner-backports.md)、[07](07-remove-telemetry.md) 都是 `resolved`；椰椰列出的 7.2.0 其余改动已落地并验收（2026-12-12 椰椰：「7.2.0还有改动要做」，见 `## Comments`）。

## Objective

产出可安装的 7.2.0：

- 版本说明书 `docs/manuals/7.2.0.html` 完整、准确；
- 两个版本字段为 `7.2.0`；
- spec 的批次检查全部通过；
- 椰椰授权后推送，并更新 WSL 与 Windows 两侧。

## 开工前先问椰椰

已问（2026-12-12），回答见 `## Comments`：先本地提交、暂不推送，等 7.2.0 其余改动。下面保留原问题，不再重问。

`main` 上的 7.1.0 提交（`fed33f0`）还没推送，swimlane-7-1 工单 06 的推送、双端更新与全局 `CLAUDE.md` 步骤仍是 `ready-for-human`。用结构化提问请椰椰选一种：

1. 先单独推送 7.1.0，并完成 swimlane-7-1 工单 06 的其余步骤，再发 7.2.0。
2. 7.1.0 与 7.2.0 一起推送。两个提交照常都进 `origin`，用户从 7.0.0 直接更新到 7.2.0。

两种选择都不影响说明书的范围：说明书写相对 7.1.0 的变更，7.1.0 有自己的说明书。选择只决定推送顺序，以及工单 06 那几步什么时候做。

## Files

- 新建：`docs/manuals/7.2.0.html`。
- 版本字段（主代理）：`plugin/.claude-plugin/plugin.json` 的 `version`；`.claude-plugin/marketplace.json` 的 `plugins[0].version`。
- 记录（主代理）：
  - spec 的 `## Batch checks`；
  - 本批各工单的 `Status:`；
  - ADR 0046 的状态行：「未发布」改为发布日期；ADR「复盘条件」的「发布后两周内」从这个日期起算。

## 详细要求

### 1. 说明书

- 格式照 `docs/manuals/7.1.0.html`：自包含的中文 HTML，分两部分。第一部分完整描述 7.2.0 的行为，第二部分列出相对 7.1.0 的每项变更，写明改了什么、为什么、对应 ADR 与工单。
- 执行者：同模派发的 `worker`（路由 `tier=same-model`，拨盘取执行会话自己的型号，如 `opus-5-5[high]`）。契约要求每条行为陈述带源文件锚点（`file:line`）。主代理收回后逐条对照锚点；第 3 层由插件 advisor 做事实核查。
- 必须写到的内容，每项都以改后的随包文件为源：
  - 两档与填充表；`tier=rescue` 被拒；升级梯 R1 至 R3；`crux` 内 `xhigh` 是非默认强度，用 `crux` 的依据；其他宿主按强度分两档；
  - 路由档案不再声明价格、速度、段位与假设，擅长点表只有家族与擅长两列；
  - 三级发现、频率检验、五项红线、契约点名的场景按常见处理、已列验证命令未执行即阻断；审查者的标签只是主张；只有阻断项驱动返工、再审与「同一处两轮」；没有未修好的阻断项即通过，此前定过级的发现保持原级别（ADR 0046 决策 9 末尾的裁定）；同一处两轮的三选一；不派 `--scene check`；适用于所有审查者；advisor 每条发现的格式；
  - 不建树的三种情形；固定槽位与任务内复位；干净工作区前提已删，以及脏工作区下 `no_diff` 与 `changed_files` 的含义；
  - runner 反哺三项（工单 06）：`dispatch.mjs` 新增 `--title`，按现行标题规则校验；codex runner 不再写临时提示词文件，送进 CLI 的字节不变；规格校验失败时，回执的 `mode` 记规格里写的 `report` 或 `implement`；
  - 删除自动台账（工单 07，ADR 0047）：插件不再写 `~/.fable-advisor/telemetry.jsonl` 与 `flags.jsonl`，`flag.py` 与复盘脚本删除，复盘改为椰椰需要时用提示词触发、主代理当场读会话记录、codex 会话记录与回执；两侧已有的 `telemetry.jsonl` 可手动删除；`.fable-advisor/` 下的文件保留 30 天（原为 7 天）；
  - 已知缺口：`run-batch.mjs` 的工作树命名；脏工作区下 `no_diff` 不可信；`dispatch.mjs --scene review` 的自动差异在脏工作区收进整个工作区（ADR 0046「已知缺口」）。
- 不得写成本版功能：spec「不做清单」里的任何一项。

### 2. 版本字段

两处同时改为 `7.2.0`，是次版本（`docs/agents/plugin-release.md` 的版本规则，ADR 0030 决策 10）。改后运行 `python3 tests/test_shipped_wording.py`。

### 3. 批次检查

按 spec `## Batch checks` 的 B1 至 B5 依次运行，结果写回 spec 的结果栏：通过、失败或待跑，附输出文件路径。B1 的输出存 `.fable-advisor/batch-7-2/`。失败时按 `SKILL.md`「Run each check once」处理：先返工追溯到的工单，再重跑失败的测试文件，最后整项重跑一次。

### 4. 提交、推送与双端更新

以下每一步都要椰椰当次授权：

- 按文件名暂存本批交付物与协调件，不用 `git add -A`。不卷入未跟踪的 `docs/*.md` 草稿、`ONBOARDING.md`、`outputs/` 与其他任务目录。
- 按开工前椰椰选的顺序推送 `origin main`。
- 按 `docs/agents/plugin-release.md` 第 3、4 节更新 WSL 与 Windows 两侧。
- 跑 B6 抽检。

两侧都要重启会话才生效，在回复里告诉椰椰。

## Verification

1. B1 至 B5 全部通过，结果已写进 spec。
2. `python3 tests/test_shipped_wording.py`；`grep -n '"version"' plugin/.claude-plugin/plugin.json .claude-plugin/marketplace.json` 两处都是 `7.2.0`。
3. 说明书：主代理对照锚点抽查全部行为陈述；第 3 层事实核查的回执路径记进 `## Comments`。事实核查的读取范围另含 README 的 v7.1.0 升级说明一段：它在本批补写，没有单独做第 3 层。
4. 授权发布后：B6 通过，结果写进 spec。

## Comments

- 2026-12-12 开工前提问，椰椰的回答：
  - 推送顺序：「只提交，暂不推送，7.2.0还有改动要做」。工单 01 至 04 的改动先本地提交；说明书、版本字段、批次检查与推送等 7.2.0 其余改动完成后再做；本工单改为 `needs-info`，等椰椰列出其余改动。已有本地提交：`73838a8`（工单 01 至 04）、`314b385`（三处 7.1.0 缺漏），都未推送。
  - 工单 02 列出的三处 7.1.0 缺漏放进 7.2.0：README 补 v7.1.0 升级说明；`.claude-plugin/marketplace.json` 的插件描述补 7.1.0 内容；`CONTEXT.md`「拨盘」换掉 Cursor 型号的例子。说明书第二部分要写到 README 与清单描述的这两项。
  - `dispatch.mjs --scene review` 的自动差异保持已知缺口，本版不改代码；说明书的已知缺口写到它（本工单「必须写到的内容」已列）。
- 2026-12-12 三处 7.1.0 缺漏已改（主代理自做，几句话的改动）：
  - README 在 v7.2.0 与 v7.0.0 之间新增 **v7.1.0** 升级说明，来源是 `docs/manuals/7.1.0.html` 的「行为对照」与「升级步骤」两节；逐条对照代码核实：编辑门挂在 `PreToolUse`（`Edit|Write|MultiEdit|NotebookEdit`），`plan-gate.py` 挂在 `ExitPlanMode`（`plugin/hooks/hooks.json`）；`run-agy.mjs:310-313` 的 `agy_unavailable` 与 `not_logged_in`；`runner-common.mjs:541` 的 `COOLDOWN_MS = 300_000`，由 `dispatch.mjs:167-172` 与 `run-agy.mjs:424` 使用；`scenes/` 下五份模板；`run-codex.mjs:28-34` 的五个旧型号读作 `gpt-6.3-astra`。7.1.0 的「旧规格的强度要落在该档唯一强度上」在 7.2.0 的填充表下已不成立，README 改写为「effort must be one the cell allows for `gpt-6.3-astra`」，两个版本下都对。
  - `.claude-plugin/marketplace.json` 的插件描述补上 `plugin.json` 描述里已有的三项：agy 车道、方案拍板加编辑门与方案检查、`dispatch.mjs` 场景模板。
  - `CONTEXT.md`「拨盘」删去 Cursor 型号 `composer-2.5-fast` 的例子；现行路由档案里没有不带 effort 维度的型号，所以只删例子，规则保留。
  - 检查：`test_shipped_wording` 78/78、`test_zh_mirror` 28/28，`marketplace.json` 可解析。没有派第 3 层：这三处是文档事实，每条已对照代码核实；说明书第 3 层事实核查时可一并读 README 这一段。
  - 另见：`CONTEXT.md`「拨盘」的 `_Avoid_` 仍有「sol → `high`」的松散写法，指的是旧型号 `gpt-6.2-sol` 等的 runner 默认强度；不在本次范围内，没有改。
- 2026-12-12 工单 06（runner 反哺三项）已 `resolved`，加入前置依赖与「必须写到的内容」。椰椰另提出删除插件的自动台账（遥测），改为需要时用提示词当场挖掘会话记录与回执；方案待椰椰批准。若采纳，「必须写到的内容」里的「账本不计 `rare`」与已知缺口「账本解析的未查明缺陷」随之改写，由那张工单更新本清单。
- 2026-12-12 工单 07（删除自动台账）经椰椰批准并入 7.2.0，加入前置依赖与「必须写到的内容」；「账本不计 `rare`」与已知缺口「账本解析的未查明缺陷」随台账删除而去掉。
