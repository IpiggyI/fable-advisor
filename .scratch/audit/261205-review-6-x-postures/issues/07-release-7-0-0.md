# 07 — 版本说明书与发布 7.0.0

Status: resolved

上游：[spec](../spec.md)；[ADR 0038](../../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 17；流程见 `docs/agents/plugin-release.md`。版本号 7.0.0（major）已经椰椰确认（spec「椰椰的决定」第 5 项）。依赖工单 01–06、09 验收通过，以及 spec「Batch checks」的全量测试通过。

## 步骤

1. **版本说明书 `docs/manuals/7.0.0.html`**（交付物；覆盖工单 09 的两项；执行者按工单 09 规则 A4：`crux` 或同模派发）：
   - 第一部分写 7.0.0 的完整行为：逐单元判断、三条委派默认、判断卡与判断行、声明的姿态、自写改动的 Tier 3、收尾修补、轻量直派、按路径引用、并发规则、批次调度器、审查两级与两轮封顶、高风险验收、同类项、删减后的散文。
   - 第二部分写相对 6.7.0 的改动点，逐条对应 ADR 0038、ADR 0039 的决策与本目录工单。
2. **版本字段**（主代理）：按 `docs/agents/plugin-release.md` 修改两个版本字段，改为 `7.0.0`。
3. **推送到 `origin`**：需要椰椰当次授权。
4. **两侧更新**：在 WSL 与 Windows 各执行一次 `claude plugin` 更新，再运行伴生安装器 `scripts/install-user-level.py`。需要椰椰当次授权。
5. **加载行为对照**：完成后执行 spec「Batch checks」的这一项，结果记回 spec。

## Comments

- 2026-12-05 步骤 1、2 完成，均为本地提交。
  - 说明书 `docs/manuals/7.0.0.html`：由 claude 车道 `worker`（`sonnet-5-5[high]`）写。第 1 层验收通过：`html.parser` 能解析，25 个内部锚点都有对应的 `id`，主代理抽查的行为陈述都与 shipped 文件一致（`sdk-` 跳过条件、高风险验收的 `crux` 与依据、两轮封顶、`batch_invalid`、判断行格式、D4 与 D15 保留）。
  - 第 3 层验收待做：这是同家族差异，按 6.7.0 规则要做。椰椰还有其他改动要放进 7.0.0 一起发，说明书第二部分到时要补，所以第 3 层等说明书定稿后只做一次。
  - 版本字段：主代理把 `plugin/.claude-plugin/plugin.json` 与 `.claude-plugin/marketplace.json` 都改为 `7.0.0`。
  - 暂停：按椰椰 2026-12-05 的指示，步骤 3（推送）、4（两侧更新）、5（加载行为对照）暂缓，等其他改动并入后再发。
- 2026-12-06 独立评审验收（含 `docs/manuals/7.0.0.html` 跨厂商第 3 层核查）：检出说明书两处事实性阻断项（`:592`、`:707`）及全仓其余阻断与建议项，详见 [../review.md](../review.md)，待椰椰统一安排修复。
- 2026-12-06 验收评审（主代理，只读，范围 `823d112..ca1ff32`）：工单 01–06 验收通过，另有 1 个阻断项待修；工单 07 未验收；spec「Batch checks」的加载行为对照仍是 pending，任务未完成。
  - 阻断项（椰椰决定先记录，发布前修）：`.claude-plugin/marketplace.json` 第 4 行（顶层 `description`）写「orchestrating or implementing posture」，第 15 行（`plugins[0].description`）写「two postures (orchestrating…; implementing…)」，与 7.0.0 的行为不符。触发路径：`/plugin` 的 marketplace 列表显示这段说明。依据：工单 06 的目标「对外说明与 7.0.0 的行为一致」；工单 06 的三条标准只点名 `plugin.json`，漏了这个同类。第 15 行的「currently GPT-6 Astra default」自 6.7.0 起已过时，一并改。修法：两处按 `plugin.json` 的 7.0.0 描述改写；检查：JSON 能解析，`python3 tests/test_shipped_wording.py` 通过。
  - 状态改为 `ready-for-human`：步骤 3–5 按椰椰指示暂停，等椰椰的指示再继续；继续之前先修上面的阻断项。
- 2026-12-06 评审修复完成（主代理在主会话完成，未提交）：B1–B3（含上面 `marketplace.json` 的阻断项）与 S1–S5 的处理结果见 [../review.md](../review.md) 第六节；全量测试重跑通过，记在 spec「Comments」。未做：跨厂商第 3 层验收（椰椰声明全部在主会话完成）；步骤 3–5 仍等椰椰的指示。
- 2026-12-06 另一会话（移除 grok 与 Cursor）追记：
  - 7.0.0 另依赖 [drop-grok-cursor 工单 01](../../../refactor/261206-drop-grok-and-cursor/issues/01-drop-grok-cursor-prune-window.md) 与 [ADR 0042](../../../../docs/adr/0042-drop-grok-cursor-prune-codex-window.md)。
  - 步骤 4 的伴生安装器 `scripts/install-user-level.py` 已删除；两侧只做 `claude plugin` 更新。
  - 说明书第一、二部分要覆盖 ADR 0042。说明书目前有 40 处提到 grok 或 Cursor。
  - spec 里此前记录的全量测试通过已经失效，因为之后代码改过；现行证据是 drop-grok-cursor 工单 01 的「Batch checks」。
- 2026-12-06 发布前推进（椰椰：「先推进到发布前」）：
  - 说明书补写工单 09 与 ADR 0042 的内容，由 claude 车道同模 `worker`（`opus-5-5[high]`）完成，提交于 `197b8e0`。第 1 层验收通过：`html.parser` 能解析；33 个页内链接都有目标；目录 23 项与标题一致；第一部分提到 grok 或 Cursor 的地方只剩 CSS 的 `cursor` 属性。主代理抽查了四条陈述：保留 7 天、回执门在自身出错时放行、两车道续用窗口都是 1 小时、清理跳过时 stderr 写的那一行。四条都与代码一致。
  - 第 3 层第 1 轮（`codex` 车道报告模式 `advisor`，`gpt-6.2-sol[medium]`，会话 `01a24c39`）：结论 `ACCEPT-WITH-REWORK`，4 项阻断，主代理逐项核对，全部成立：
    1. 第 2 节低估了清理范围（`receipts/` 里所有过期的普通文件都会删；`pending/` 摘要扫描会跟随链接）。
    2. 第 23 节漏了 6.7.0 遗留的待处理规格（GPT `explorer` 规格为 `spec_invalid`）和 grok 批次的迁移。
    3. 第 11 节把运行标记写成了无条件的并发保证。
    4. 第 7 节的 R3 漏了其他宿主按拨盘计数的规则。
  - 建议项 2 条，不返工：第 17、18 节可写明脱敏边界（带引号的带空格绝对路径也会替换）；第 19 节的文件表没有列说明书本身。已向同一 `worker` 发返工票 1。
  - 返工 1 提交于 `7ccbbdd`。第 1 层验收复核通过：结构检查通过；「运行器只在 `complete` 时删除待处理规格」与 `explorer` 格没有 GPT 候选，都与代码一致。
  - 第 3 层第 2 轮（同一会话续用）：结论 `ACCEPT-WITH-REWORK`。四项原阻断里，第 2 节和第 7、14 节已解决；第 11、23 节仍有 3 项阻断，主代理核对后都成立：
    1. 第 11 节：`claimMarker`（`run-codex.mjs:868-879`）对过期标记先检查再覆盖，不是原子操作。两次启动可以同时判定标记过期并都运行。这也是代码本身的竞态。
    2. 第 23 节：grok `explorer` 契约要移出批次并改道，并处理 `needs`、`covers` 里对它的引用；迁到 codex 的规格要去掉旧 grok 的 `resume_session_id`。
    3. 第 23 节：同一摘要的新鲜运行标记存在时，回执门会跳过这份规格（`receipt-gate.py:61`），「一直挡下」的说法不完整。
  - 建议 1 条：新增迁移步骤后，第 18 节仍指向第 23 节第 5 步，应改为第 6 步。
  - 两轮已满（ADR 0039 决策 3），停下交椰椰决定。
- 2026-12-06 椰椰决定：说明书按第 2 轮剩下的 3 项阻断修改，改完不送第 3 轮审查；`claimMarker` 的过期标记竞态记为 7.0.0 的已知限制，这一版不改代码（以后的版本再修，触发条件：竞态被观测到 1 次，或出现同一份回执被两个运行器写入的报告）。
  - 返工 2（同一个同模 `worker`）：
    - 第 11 节与第 18 节「已知限制」写明竞态。
    - 第 23 节第 4 步补上两处：回执门遇到新鲜标记时跳过；grok 迁移分为四类（`explorer` 移出批次，同时改掉 `needs`、`covers` 里的引用，并去掉旧的 `resume_session_id`）。
    - 第 18 节的步骤编号改为第 6 步。
  - 第 1 层验收通过：结构检查通过；未知的 `needs` 或 `covers` id 判为 `batch_invalid`（`run-batch.mjs:64,109`），`resume_session_id` 原样交给续用（`run-codex.mjs:483-490`），都与代码一致。
  - 说明书定稿。步骤 1 完成；步骤 2 的版本字段早已是 `7.0.0`。步骤 3–5（推送、两侧更新、加载行为对照）等椰椰授权。
- 2026-12-06 发布前范围扩大（椰椰确认 [review.md](../review.md) 第九节）：7.0.0 另依赖 [工单 10](10-posture-retirement-and-text-diet.md) 与 [ADR 0043](../../../../docs/adr/0043-posture-retirement-and-code-over-prose.md)（姿态退役、残留清理、文字精简、回执与 runner 的机械检查）。步骤 1 重新打开：说明书在工单 10 完成并经跨厂商终验之后，由另起的小工单重写；重写之前不推送。
- 2026-12-06 步骤 1 由[工单 11](11-manual-rewrite.md) 重写取代：说明书改为图示为主，进度与检查记在工单 11。
- 2026-12-07 椰椰授权发布 7.0.0（步骤 3、4）：
  - 说明书用已验收的 `1805c5c` 版。工作区里 2026-12-06 23:48 的一份未经审查的改写，按椰椰的选择不发布，已移到 `outputs/7.0.0-uncommitted-rewrite-2026-12-06-2348.html`（不入库）。
  - 发布前全量测试：WSL 下 15 个 `tests/test_*.py` 全部通过。
  - Codex 的 fast：两侧 `~/.codex/config.toml` 已是 `service_tier = "fast"`，`[features] fast_mode = true`；椰椰确认现状满足，不改插件，两侧更新后复查。
- 2026-12-07 步骤 3、4 完成：推送 `76e64b5..1e088e4`；WSL 与 Windows 都报告 6.7.0 更新到 7.0.0。两侧缓存 `7.0.0/` 与 `plugin/` 逐文件一致（Windows 侧忽略 CRLF 后比较）。两侧 Codex 配置仍是 `service_tier = "fast"`。步骤 5（加载行为对照）等椰椰重启会话后再做。
- 2026-12-13 文档整理清账：状态由 `ready-for-human` 改为 `resolved`。已随版本发布，依据见 `.scratch/refactor/261213-reorganize-process-docs/issues/01-converge-statuses.md` A 组。步骤 5（7.0.0 加载对照）已被之后的版本取代，7.2.0 发布时核对过两侧加载。
