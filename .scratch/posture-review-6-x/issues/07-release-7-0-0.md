# 07 — 版本说明书与发布 7.0.0

Status: ready-for-agent

上游：[spec](../spec.md)；[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 17；流程见 `docs/agents/plugin-release.md`。版本号 7.0.0（major）已经椰椰确认（spec「椰椰的决定」第 5 项）。依赖工单 01–06 验收通过，以及 spec「Batch checks」的全量测试通过。

## 步骤

1. **版本说明书 `docs/manuals/7.0.0.html`**（交付物，`worker`）：
   - 第一部分写 7.0.0 的完整行为：逐单元判断、三条委派默认、判断卡与判断行、声明的姿态、自写改动的 Tier 3、收尾修补、轻量直派、按路径引用、并发规则、批次调度器、审查两级与两轮封顶、高风险验收、同类项、删减后的散文。
   - 第二部分写相对 6.7.0 的改动点，逐条对应 ADR 0038、ADR 0039 的决策与本目录工单。
2. **版本字段**（主代理）：按 `docs/agents/plugin-release.md` 修改两个版本字段，改为 `7.0.0`。
3. **推送到 `origin`**：需要椰椰当次授权。
4. **两侧更新**：在 WSL 与 Windows 各执行一次 `claude plugin` 更新，再运行伴生安装器 `scripts/install-user-level.py`。需要椰椰当次授权。
5. **加载行为对照**：完成后执行 spec「Batch checks」的这一项，结果记回 spec。

## Comments
