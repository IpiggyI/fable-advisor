# 0036 — explorer 只用 Claude，grok 后移，默认按擅长点委派

- **Status**: accepted（2026-11-17 椰椰的要求；未发布，随 6.7.0 发布；决策 5 的后端默认已被 [ADR 0038](./0038-per-unit-delegation-judgment.md) 决策 2 提升为委派默认；决策 1 的 explorer 行已被 [ADR 0054](./0054-widen-worker-default-review-slim-docs.md) 决策 4 删除）
- **Date**: 2026-11-17
- **影响范围**:
  - `plugin/skills/orchestration/routing-profile.md` 与 `docs/zh/` 孪生：锚点列表、格内选择各条、型号排名表、价格行、Claude Code 填充表的 explorer 行与两张表的 worker 行、Cursor 部分的 explorer 说明句。
  - `plugin/scripts/run-codex.mjs`：白名单去掉 `gpt-6-luna`。
  - `plugin/skills/orchestration/runners.md` 与孪生、`README.md`：codex 白名单与省略强度。
  - `tests/test_runner_contract.py`、`tests/test_runner_lifecycle.py`、`tests/test_runner_lifecycle_windows.cjs`、`tests/test_routing_profile_parity.py`。
  - `CONTEXT.md`「拨盘」的 `_Avoid_` 示例。
- **关联**: 修订 [ADR 0021](./0021-tiers-mainstay-crux-rescue.md) 决策 3（格内选择）与决策 4（车道默认顺序 grok › codex › claude）。同一版本的型号换代（`gpt-6.2-astra`、`gpt-6.2-sol`、`fable-5-2`）没有单独的 ADR，记在 6.7.0 手册。

## 背景

椰椰 2026-11-17 用了一段时间后提出三点：explorer 很少用到其他厂商的模型，只用 Claude 自家模型即可；`grok-4.7` 已经过气，worker 里要把它往后排；Claude 更擅长前端、GPT 更擅长后端，默认应按擅长点委派。

## 决策

1. **Claude Code 的 explorer 行只列 Claude。** `mainstay` 为 `haiku-5-5[medium*, high]`，`crux` 为 `sonnet-5-5[medium*, high]`，`rescue` 为 `opus-5-5[high*, xhigh]`；强度与原 Claude 候选相同。原「explorer 平手和替换按 claude › grok › codex」的例外删除，因为格内只剩一条车道；表格本身体现只列 Claude，档案不另写说明句。「explorer `rescue` 把 `opus-5-5` 放在 `gpt-6.2-sol` 前」这条刻意排序随之删除。
2. **`gpt-6-luna` 退役。** 它只出现在 explorer 行；移出锚点列表、排名表、价格行和 codex 白名单。spec 写它得到 `spec_invalid`。
3. **worker `mainstay` 改为 `sonnet-5-5 › gpt-6.2-sol › grok-4.7`。** 各候选强度不变。升档示例路径的起点随之改为 `sonnet-5-5[high]`。
4. **车道默认顺序改为 codex › claude › grok。** grok 移到最后，其余两条保持原相对顺序。适用范围不变：只管平手与替换。
5. **worker 默认按擅长点委派。** worker 的前端任务取格内第一个 Claude 候选，后端任务取格内第一个 GPT 候选；worker 的其他任务和其他角色取第一个候选，或擅长点相符的后面候选。只管 worker，因为 advisor 的验收与决策形状已由映射写定拨盘，「想听另一家厂商意见」的擅长点也会把前端评审拉向 GPT；explorer 行全是 Claude，不受影响。规则写在档案里，`SKILL.md`「Stage 2」不改：它已规定任务落在档案为某个候选声明的擅长点上时选它。
6. **Cursor 的 explorer 行不动。** Cursor 已弃用（2026-10-18 起不再实测）。说明句「explorer 行按车道默认顺序排」删除，因为新的车道默认顺序不再与该行一致。Cursor 的 worker 行与 Claude Code 相同，随决策 3 一起改。
7. **runner 不改角色集合。** 报告模式仍接受 `explorer`。椰椰在得知 runner 按两张表的并集校验（见「已知缺口」）之后，确认保持现状。

## 未采纳

- **删除 runner 报告模式的 explorer 角色。** 要求 Cursor 的 explorer 行也去掉 GPT；椰椰选择只改档案。
- **Cursor 的 explorer 行也只留 Claude。** 椰椰选择不动。
- **车道顺序 claude › codex › grok。** 椰椰选择保留 codex 在 claude 之前。
- **runner 按宿主校验路由。** 改动最大；椰椰选择保持现状。
- **擅长点默认委派适用于所有角色。** 与 advisor 映射冲突。
- **去掉「价格低是擅长点」。** 椰椰接受 `grok-4.7` 在价格优先的任务上仍可能被选中。

## 已知缺口

runner 按 Claude Code 表与 Cursor 表的并集校验路由（`plugin/scripts/routing-profile.mjs` 的 `validateRoute`）。Cursor 的 explorer 行仍有 `grok-4.7[medium, high]`（`mainstay`）、`grok-4.7[xhigh]`（`crux`）、`gpt-6.2-sol[high, xhigh]`（`rescue`），所以在 Claude Code 里经 runner 以 explorer 派这些拨盘仍会通过校验。主代理按 Claude Code 表选择，正常流程不会选到它们。若要机械拦截，需让 runner 区分宿主，或改 Cursor 的 explorer 行。

