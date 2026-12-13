# 02 — 未入库文件的去向

Status: ready-for-human

依据：[proposal.md](../proposal.md)「待确认」第 2 项与 2026-12-13 批准的分工表。目标：已跟踪文件里的超链接不再指向未入库文件；仓外有原件或没人引用的过程文件删除；只有本机一份且被引用的，脱敏后入库。正文以纯文字写明「本机保留，未入库」的引用不算断链，对应文件可以留在本机。

## 盘点（2026-12-13，基线 `7ee693d`）

引用数按带目录的路径在已跟踪文件里统计。

| 文件 | 大小 | 已跟踪文件的引用 | 建议 |
|---|---|---|---|
| `docs/fable-advisor-healthcheck-2026-09.md` | — | 无 | 删除：本机 prompts 仓库 `docs/plans/` 有逐字节相同的原件 |
| `docs/fable-advisor-orchestration-handoff-2026-09.md` | — | ADR 0015 超链接 | 删除（同上，有原件）；ADR 0015 的链接改成纯文字「交接稿，本机 prompts 仓库，未入库」 |
| `docs/fable-advisor-tier-and-consult-handoff-2026-09.md` | — | ADR 0023 超链接 | 只此一份：脱敏后移入 `tiers-and-routing-6-0` 的工作项目录入库，ADR 0023 链接改到新位置 |
| `docs/会话残留审计与清理.md` | — | ADR 0043 超链接 | 复盘类提示词：移入 `docs/agents/` 入库，ADR 0043 链接改到新位置 |
| `docs/分享一个我自己的Agent调度Skill.md` | 17 KB | ADR 0045 超链接 | 外部文章剪藏：删除；链接改为原帖 `https://x.com/Khazix0918/status/2130869392066126206` |
| `docs/多模型协助.md`（本机排除） | 29 KB | ADR 0038、0039、0045 与 `posture-review-6-x/problem-report.md` 超链接 | 外部文章剪藏：删除；链接改为原帖 `https://x.com/Khazix0918/status/2124680457623425334`；删去 `.git/info/exclude` 里的这一条 |
| `outputs/`（5 个 HTML） | 276 KB | 无超链接；`plugin-release.md:32`、ADR 0015、CONTEXT 只以通用写法提到 `outputs/` | 删除，仓外没有副本；`docs/agents/plugin-release.md:32` 去掉「`outputs/` 未忽略」半句 |
| `.scratch/feature/260927-introduce-tiers-and-routing-6-0-0/handoff-2026-09-29.md` | 8 KB | 无 | 删除（含本机路径） |
| `.scratch/feedback/261004-fix-6-1-0-trial-issues/evidence/` 的原始数据（json、log、patch、jsonl、txt 与 `probe-plugin/`） | 约 2.3 MB | 6.2.0 至 6.7.0 说明书以代码样式提到 `evidence/phase0/`，不是链接 | 按结项清单删除；说明书文字不动 |
| `.scratch/feedback/261004-fix-6-1-0-trial-issues/evidence/` 的 9 份 Markdown 报告 | — | 同上 | 按结项清单脱敏后入库 |
| `.scratch/audit/261205-review-6-x-postures/evidence/`（本机排除） | 76 KB | 无 | 删除；删去 `.git/info/exclude` 里的这一条 |
| `.scratch/feedback/261212-review-usage-after-7-0-0/problem-report.md` | 12 KB | ADR 0045 超链接、`swimlane-7-1` | 通读确认无客户信息后入库 |
| `.scratch/fix/261210-stop-fixing-on-investigation-requests/` | 24 KB | `post-7-0-0-feedback` 工单 01 | 作为 `fix` 工作项入库 |
| `.scratch/refactor/261213-reorganize-process-docs/` | — | — | 本试点的工作项，入库 |
| `.scratch/feature/260927-introduce-tiers-and-routing-6-0-0/issues/05`、`06` 的未提交改动 | — | — | 6.0.0 发布当时的完成记录（2026-09-29），脱敏后提交 |
| `.scratch/audit/261205-review-6-x-postures/problem-report.md`（本机排除） | 60 KB | ADR 0039 超链接 | 留在本机；ADR 0039 的链接改成纯文字「本机，未入库」；`.git/info/exclude` 条目随目录改名更新 |
| `.scratch/audit/261205-review-6-x-postures/prose-delegation-plan.md`、`traceability-plan.md` | 20 KB | ADR 0040、0041 以纯文字写明「本机保留，未入库」 | 留在本机，随目录改名移动 |
| `.scratch/feature/261212-add-swimlane-workflow-7-1-0/review-handoff-agy.md` | 16 KB | 4 个 scratch 文件；文件首行标注不入库 | 留在本机，随目录改名移动 |
| `.scratch/feedback/261004-fix-6-1-0-trial-issues/handoff-2026-10-04.md` | 16 KB | 6.2.0 说明书与 spec；文中写明不入库 | 留在本机，随目录改名移动 |
| `docs/issues/` | 408 KB | ADR 0013、0014 以纯文字写明「本地，不入库」；6.0.0 起由 `.gitignore` 忽略 | 不动 |

## 执行注意

- `git mv` 只移动已跟踪文件。改名时留在本机的未跟踪文件要另外移到新目录，`.git/info/exclude` 里的路径同步改写。
- 删除不可恢复（未跟踪文件不在 git 里）；删除清单需椰椰一次授权。

## Comments
- 2026-12-13 椰椰：删除清单「先移到仓外备份」，入库清单「按清单执行」。执行结果：
  - 91 个文件（2.7 MB）移到 `~/backup/fable-advisor-doc-reorg-2026-12-13/`，保留原目录结构：`docs/` 下 4 个文件、`outputs/`、`tiers-and-routing-6-0/handoff-2026-09-29.md`、`posture-review-6-x/evidence/`、`trial-6-1-0-feedback/evidence/` 里 Markdown 以外的文件。椰椰确认不再需要后手动删除备份。
  - `.git/info/exclude` 删去 `docs/多模型协助.md` 与 `.scratch/audit/261205-review-6-x-postures/evidence/` 两条。
  - `docs/fable-advisor-tier-and-consult-handoff-2026-09.md` 移到 `.scratch/feature/260927-introduce-tiers-and-routing-6-0-0/`；`docs/会话残留审计与清理.md` 改名为 `docs/agents/session-residue-audit.md`。
  - ADR 0038、0039、0045 的外部文章引用改为 x.com 原帖链接；ADR 0039 指向本机 `problem-report.md` 的链接改为纯文字；ADR 0043、0023 改指新位置；`docs/agents/plugin-release.md:32` 去掉「`outputs/` 未忽略」。ADR 0015 引用的是 prompts 仓库的原件路径，不改。
  - 入库的 15 个文件把 `/home/<用户名>` 换成 `~`，`/mnt/c/Users/<用户名>` 换成 `/mnt/c/Users/<user>`，复查无本机用户名、公司名与邮箱。
