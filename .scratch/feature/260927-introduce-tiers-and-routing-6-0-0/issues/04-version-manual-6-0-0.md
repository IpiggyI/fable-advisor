# 04：6.0.0 版本说明书与视觉对照

Status: resolved
Blocked by: 03

**要做什么：** 椰椰打开一个自包含的中文 HTML 就知道 6.0.0 装上的是什么、相对 5.2.0 改了什么；它和 5.2.0 说明书是同一套视觉体系，并有逐场景截图对照为证。

**负责的要求：** `../spec.md` 第八节 MAN-1 至 MAN-5；第十节。

**范围（Files）：** `docs/manuals/6.0.0.html`（新建）；截图目录 `.scratch/feature/260927-introduce-tiers-and-routing-6-0-0/visual/`。`docs/manuals/5.2.0.html` 只读。

**执行方式：** 交付物，编排姿态下经 worker；视觉对照的查看与判定由主代理完成。

## 实施必读

- `../spec.md`：第三节全部（说明书写的是最终状态）；第八节"版本说明书"；第十节；第十二节 S6；第十四节说明书一条。
- 视觉基准：`docs/manuals/5.2.0.html`，提交 `e5d65a4`，SHA-256 `c939d7cd7e34a387c54bb2397136b93a9019f4630d7478d871496ed289b4346e`。
- `docs/agents/plugin-release.md` 第 0 步。
- 比较起点：提交 `89b0b52` 的插件内容；未发布批次：提交 `e5d65a4`、ADR 0019、ADR 0020、`.scratch/feature/260921-batch-verification-by-one-executor/`。
- 工单 01–03 落地后的文件（工单 03 依赖 01、02）；工单 02 的观测表（已知限制）；ADR 0021。
- 截图脚本：`.scratch/feature/260927-introduce-tiers-and-routing-6-0-0/visual/capture.mjs`（用法与已验证的场景见 `../spec.md` 第十节）；无头浏览器默认 `~/.cache/ms-playwright/chromium-1243/chrome-linux64/chrome`，可用环境变量 `CHROME` 换成等价工具。

## 验收

- [ ] 功能：两部分齐全；MAN-2 与 MAN-3 列出的主题逐项出现；第二部分含 ADR 0019、0020 批次（含说明书样式改版）与 ADR 0021 的全部决定，并写明原定 5.3.0 未单独发布；路由档案一节不复述逐格取值与排名（N8）。
- [ ] 功能：HTML 结构可被 `html.parser` 完整解析；无外部请求（`src`、`href`、`@import`、`url(` 不指向网络地址）；全文中文，标识符保持原文。
- [ ] 基准文件的 SHA-256 仍为 `c939d7cd…346e`。
- [ ] 视觉：V1–V6 各一对截图用 `capture.mjs` 生成，存入 `visual/`；V2、V3 在基准用 `heading-12`、`heading-13`，在 6.0.0 用 Comments 里记录的对应 id；主代理逐对查看，确认 V2、V3 画面确实是目标一节而不是页首；Comments 写每个场景的观察与通过或不通过。
- [ ] 视觉：`@media print` 规则与基准逐条一致；配色变量、字体栈、侧栏布局与基准一致。
- [ ] 视觉不通过项已在 `6.0.0.html` 修正并重新截图查看。

## Held for batch acceptance

- 无。

## Comments

### 2026-09-27 — 实施与验收（主代理）

派发：`worker-h`，`model: opus`（旧档案 worker 格的 claude 候选；说明书是中文前端产物，前端偏 claude 车道）。worker 把基准的 `<head>`、`<style>`、`<script>` 逐字复制，只换正文；16 节。

功能检查（主代理复核）：
- `html.parser` 完整解析：`parsed`。
- 外部请求扫描（`src`/`href` 指向 `http(s):`、`@import`、`url(http…)`）：0 命中。
- `<style>` 与 `<script>` 与基准逐字相同（`diff` 空输出），所以配色变量、字体栈、侧栏布局、断点与 `@media print` 规则逐条一致。
- 基准 SHA-256 仍为 `c939d7cd7e34a387c54bb2397136b93a9019f4630d7478d871496ed289b4346e`。
- 主题覆盖（worker 清单）：MAN-2 → `heading-1` 至 `heading-13`（路由档案 `heading-12`，已知限制 `heading-13`）；MAN-3 → `heading-14`（ADR 0019、0020 批次，含说明书样式改版，写明原定 5.3.0 未单独发布）、`heading-15`（ADR 0021 十二项决定）、`heading-16`（不兼容点与升级步骤）。路由档案一节不复述逐格取值与排名（N8）。

截图对应 id：V2 基准 `heading-12`，6.0.0 `heading-12`（"路由档案"）；V3 基准 `heading-13`，6.0.0 `heading-14`（"相对上一版的变化"下第一节）。

视觉对照（`visual/capture.mjs`，逐对查看）：
- V1 1440×900 页首：侧栏、版本徽章、主标题、四维度卡片、元信息行、三张要点卡片、"本版完整行为"分节标题的样式与位置一致；文字不同。通过。
- V2 1440×900 路由档案：画面确为目标一节（不是页首）；卡片、表格、代码样式、侧栏当前项高亮（"12 路由档案"）一致。通过。
- V3 1440×900 变化第一节：画面确为目标一节；"改了什么 / 为什么 / 依据"组件一致。观察：6.0.0 目录多三项，900px 高度下侧栏的"版本变化"分组与当前高亮项在侧栏可视区之外；侧栏可滚动（`.toc { overflow-y: auto }`），基准脚本不自动把当前项滚进视口，基准在同一场景下也只露出高亮项的上沿。机制与基准相同，差别来自目录项数（第十节"节数可以不同"）。通过，已记为观察；若要自动滚动需改脚本，偏离基准，属用户决定。
- V4 390×844 手机页首：顶栏折叠目录（"展开 / 收起"）、单列布局一致。通过。
- V5 1024×768 页首：窄侧栏、双列维度卡片一致；卡片文字在视口底部截断，基准同样截断。通过。
- V6 1680×1050 页首：宽屏布局与目录完整显示一致。通过。

worker 报告的遗留：ADR 0019 与 5.2.0 样式改版没有单独工单；runner 生命周期加固没有 ADR 与工单，说明书的"为什么"标为依据文档与测试推断；ADR 0021 决策 4 的卡片提到 composer 在 Cursor explorer `mainstay` 首位，这是一条决定而不是逐格取值，保留。

结论：本票验收项全部满足。
- 2026-12-13 文档整理清账：状态由 `ready-for-agent` 改为 `resolved`。已随版本发布，依据见 `.scratch/refactor/261213-reorganize-process-docs/issues/01-converge-statuses.md` A 组。
