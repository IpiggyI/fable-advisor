# 01 — 工作项状态清账

Status: ready-for-human

依据：[proposal.md](../proposal.md)「五步调整方案」第 2 步与 2026-12-13 批准的分工表。证据由 explorer 汇总（`haiku-5-5[medium]`，2026-12-13），主代理逐条定案；D 组交椰椰决定。

范围：已跟踪的 `spec.md`、`issues/*.md` 与带 `Status:` 行的提案、评审稿。基线 `7ee693d` 有 32 条非终态或带括号说明的 `Status:` 行，另有 37 条旧格式 `**Status:**` 行（4.x 至 6.1.0 的工作项，发布后没改终态）。

## 格式

- 旧格式 `**Status:** <词>` 统一改成 `Status: <词>`，位置不变。
- 状态行只写一个词。括号里的说明移到该文件 `## Comments` 的第一条：`merged.md`（`simplify-7-2`）、`trial-6-1-0-feedback/spec.md`、`verification-defaults/spec.md`。
- `cursor-lane-family-gate/spec.md` 没有状态行，补 `Status: resolved`。

## A 组：改为 `resolved`（主代理定案）

已随版本发布，证据在各工单 Comments 或发布提交。

| 工作项 | 文件 | 依据 |
|---|---|---|
| model-routing-and-receipt-gate | issues 01–05 | spec 已 `resolved`；ADR 0005 |
| dual-harness-doctrine | issues 01–03 | spec 已 `resolved`；ADR 0010 |
| role-pool-posture | issues 01–09 | spec 已 `resolved`；5.0.0（ADR 0014） |
| post-5-1-tuning | issues 01–08 | spec 已 `resolved`；5.2.0（ADR 0018） |
| verification-batching | spec、issues 01–02 | 6.1.0 发布提交 `dc9784f`（ADR 0029） |
| global-orchestration-handoff | issues 01–07 | `spec.md:136`「工单 01–07 完成」 |
| tiers-and-routing-6-0 | issues 01–06、spec | 6.0.0 发布 `50e1151`、推送 `7c458e4`；剩下的 REL-4 拨盘、PRB-3 与 Cursor 核对针对 grok 与 Cursor，已随 7.0.0 删除（ADR 0042）；「停止旧会话」早已过时。Comments 记一行 |
| simplify-7-2 | spec、`claude-draft.md`、`gemini-plan.md`、`gemini-review-adr-0046.md` | 7.2.0 发布 `0ea9170`；两份草案与评审稿的结论已并入 ADR 0046。spec 是 7.2.0 发布时漏改 |
| trial-6-1-0-feedback | spec | `spec.md:292` 6.2.0 发布 `fd1904c`；「路由门真实会话拒绝没有单独模拟」记入 Comments |
| posture-review-6-x | `review.md`、issues 07 | review 结论 `ACCEPT`（`spec.md:101`）；07 的步骤 5（7.0.0 加载对照）已被之后的版本取代，7.2.0 的 B6 核对过两侧加载 |
| orchestration-lazy-load | `proposal.md` | 2026-09-28 落地（`proposal.md:184`）；全局入口之后由 ADR 0038 决策 18 再次改写，Comments 记一行 |
| worktree-isolation-discipline | `problem-report.md` | P0 随 7.2.0 落地（ADR 0046 决策 12、13）；P1-3（批次调度器的槽位）记为 ADR 0046 决策 15 的已知缺口 |
| cursor-lane-family-gate | spec（补状态行） | 工单 01 已 `resolved`；功能已随 ADR 0042 删除 |

## B 组：改为 `wontfix`（主代理定案）

| 文件 | 依据 |
|---|---|
| `cc-usage-task-duration/issues/02-long-lane-runs.md` | 针对 Grok 合约的步数；grok 车道已随 7.0.0 删除（ADR 0042）。其他车道出现同类问题时另开工单 |
| `cc-usage-task-duration/issues/05-grok-tool-call-overhead-2026-10-15.md` | 同上 |

## C 组：保持活跃（真实遗留）

| 文件 | 状态 | 剩下什么 |
|---|---|---|
| `backport-from-gemini-advisor/proposal.md` | `needs-triage` | 第 1 项推迟到 7.3.0（`proposal.md:52`） |
| `post-7-0-0-feedback/issues/01-…md` | `needs-triage` | 六个方向「暂不实施」（`issues/01:34`） |
| `posture-review-6-x/issues/08-global-entry.md`、`swimlane-7-1/issues/06-…md`，及两个 spec | `ready-for-human` | 两侧全局 `CLAUDE.md` 的 `- Orchestration:` 条目替换，由椰椰手动做 |
| `investigate-request-auto-fix/problem-report.md` | `needs-info` | 未入库的调查记录，随 02 入库 |

## D 组：交椰椰决定（主代理的建议）

1. `doc-healthcheck-6-0/review.md`：剩下 PS2、README「Go deeper」段、PI1/RI3、是否新增 `explorer-md` 四项决定。`explorer-md` 已经存在，其余三项针对 6.0 时期的文本。建议：`resolved`，剩余决定记为被后续版本取代。
2. `host-classes/spec.md`：6.5.0 的 Claude Code 两项核对一直没跑。建议：`resolved`，Comments 记明核对已被后续版本的两侧加载核对取代。
3. `drop-grok-cursor/issues/01-…md`：「留给椰椰」的手动删除（两侧家目录的 Cursor 文件、本仓 `.fable-advisor/tmp/` 与 `stray-acceptance/`）。建议：`resolved`，手动删除作为可选步骤留在 README 升级说明里。
4. `global-orchestration-handoff` 的 spec 与 issues 08、09、10：08 是 explorer 入口探针，09 是转给 prompts 仓库与家目录的清理，10 是 explorer 代理文件与强度表述。姿态模型已随 7.0.0 退役，`explorer-*` 代理文件已经存在。建议：08、09、10 `wontfix`，spec `resolved`。
5. `verification-defaults/issues/01-trial-stats-after-6-1-0.md`（`needs-info`，等椰椰说「统计一下」）：定期复盘提示词已经覆盖这类统计。建议：`wontfix`，同时删除对应的自动记忆条目。

## Comments
- 2026-12-13 椰椰：D 组五项「全部按建议」。主代理用一次性脚本执行：55 条非终态改为 `resolved`，6 条改为 `wontfix`（B 组 2 条、D 组第 4 项 3 条、第 5 项 1 条）；37 条加粗状态行统一为 `Status:`；3 个文件的括号说明移入各自 `## Comments`；`cursor-lane-family-gate/spec.md` 补状态行。每个改了状态的文件在 `## Comments` 记一行，指回本工单。仍活跃的只剩 C 组 6 条。D 组第 5 项对应的自动记忆条目已删除。
