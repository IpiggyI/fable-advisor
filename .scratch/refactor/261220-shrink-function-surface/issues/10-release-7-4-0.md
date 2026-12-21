# 10 — 7.4.0 说明书、版本字段、发版与两侧更新

Status: ready-for-agent

Blocked by: 01, 02, 03, 04, 05, 06, 07, 08, 09, 11

依据：[规格](../spec.md)实现决定第 35、36、38 条和「Batch checks」；[发版文档](../../../../docs/agents/plugin-release.md)；[ADR 0049](../../../../docs/adr/0049-user-first-layered-version-manual.md)。

## 要做什么

1. 写 7.4.0 的版本说明书，结构按 ADR 0049。第一部分讲 7.4.0 的完整行为，第二部分讲相对 7.3.0 删了什么、哪些拒绝改成了提醒、改了什么、为什么。
2. 改两个版本字段，改写插件清单的描述。
3. 复盘提示词改成按规格「发布后的观察」的三项结果和提醒的次数取数，写明两种提醒在会话记录里留下的形式（工单 11 的端到端运行记下），指向已删除部件的条目删除。
4. 跑规格「Batch checks」第 1 至 5 条，结果记回规格。
5. 在两侧检索仓库之外的指令文件里提到交接车道、路由行和旧代理文件名的句子，列出改法，交椰椰确认后再改。
6. 请椰椰批准提交、推送和两侧更新；批准之后按发版文档执行。
7. 两侧更新并重启之后，跑「Batch checks」第 6 条，记下观察窗口的起始日期。
8. 7.3.0 的两侧实机冒烟（261219 规格「Batch checks」第 4 条）一直没有运行。把其中仍然适用的两项按本次冒烟的结果记回去，其余各项注明随关口删除或改成提醒而失效，再请椰椰决定是否关闭那个工作项。
9. 椰椰的选择作为决定发到讨论区话题 `fa-surface-audit`，按椰椰的指示结束话题。
10. 全部工单验收通过之后，规格和各工单改为 `resolved`，并按工作项关闭的四步收尾。

## 验收标准

- [x] 说明书通过发版文档第 0 步的结构检查和浏览器双主题目检。
- [x] 两个版本字段都是 7.4.0；插件清单的描述里没有已删除的部件。
- [ ] 规格「Batch checks」六条都有结果，没有待运行或失败的条目；椰椰明确免去的条目除外。
- [ ] 提交、推送和两侧更新各有椰椰当时的批准。
- [ ] 两侧安装的版本都是 7.4.0，规格里记下了观察窗口的起始日期。
- [x] 仓库之外的指令文件的改法已经交给椰椰。

## Comments

- 2026-12-21：仓库之外的指令文件在两侧各检索了 `~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md` 和 `~/.claude/docs/*.md`。只有两侧 `CLAUDE.md` 的同一句提到交接车道（"native roles and the handoff lane included"）；`.codex/AGENTS.md` 指向另一个插件 `codex-advisor`，不在范围内。椰椰经选择题批准后，两侧都改为 "native roles included"。椰椰同时选定：分两次提交（先提交已暂存的 ADR 0049 改动），提交前派 codex 评审自写的规则文字，暂不推送、暂不更新两侧。
- 2026-12-21：提交前按椰椰的选择派 codex 评审自写的规则文字（判断卡、`SKILL.md`、`plan-gate.md`、车道文档、`README.md`、两个清单描述）。用已安装 7.2.0 的 `run-codex.mjs` 手写报告规格，只附这些文件相对 HEAD 的差异；拨盘 `gpt-6.3-astra[medium]`，会话 `01a2994a-e662-7712-958e-4ddf42318dcc`。
  - 第 1 轮（回执 `56d48604…`）：`ACCEPT-WITH-REWORK`，5 条阻断、1 条建议。主代理定级后修 4 条：单份契约「不需要规划」补上「方案拍板仍按判断卡」；只传 `--model` 时强度回到运行器默认；`verdict:` 行只在 `plan` 和 `review` 出现（`plan-gate.md`、`SKILL.md`「Hand-back」、两个清单描述）；判断卡改为「Cross-vendor is required only when the user names it」，为守住 3,000 字符删去「A task artifact is one signal.」。不修 2 条：手写报告规格仍执行验证命令（`rare`）；精简安装只复制 `advisor-mainstay.md` 拿不到注入前言（`suggestion`，7.3.0 已是如此，留作后续）。
  - 第 2 轮（回执 `cb01be88…`）：第 1、4、5 项通过；`plan-gate.md` 的 `--model` 一句仍是阻断（与场景同型号时保留场景强度）。同一处连续两轮阻断，主代理停下来请椰椰定；椰椰选沿用 `README.md` 已经写对的说法，不跑第 3 轮。改为「a new model without `--effort` takes the runner's default effort」，对照 `dispatch.mjs` 的 `buildSpec` 核过，中文孪生同步；字数、措辞、镜像测试通过。
