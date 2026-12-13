# 08 — 全局入口改写（仓外）

Status: ready-for-human

上游：[ADR 0038](../../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 18。依赖工单 07 发布并完成两侧更新。执行者：椰椰。全局入口在 prompts 仓库，不在本仓库。

## 要改的内容

- 位置：prompts 仓库 `current-prompts/CLAUDE.en.md` 与 `CLAUDE.zh.md` 平台适配段的 `fable-advisor:orchestration` 条目。两侧 8 个账号目录（`~/.claude*/CLAUDE.md`）里的副本内容相同，同步方式按椰椰的现行做法。
- 现状：该条目列有四类加载事件，其中「没有姿态指令时即将编辑受任务件约束的交付物」与 ADR 0038 决策 6 冲突。不改的话，模型仍会因为有任务件而加载技能，空载会继续。
- 建议的英文条目：

  > - Orchestration: the fable-advisor plugin injects its delegation card at session start. Load `fable-advisor:orchestration` only when about to dispatch, message or accept a subagent or lane, a `mainstay` explorer excepted (the card gives its dispatch), or to dispatch the plugin advisor. A decision-type consult uses the host's built-in `advisor` tool where the host has one, without loading the skill.

  中文版按同样的意思写。

## 验收

改完后在新会话里核对：一个带任务件的小改动不会加载编排技能。椰椰执行并回报结果。

## Comments

- 2026-12-06 建议条目按 ADR 0038 决策 19、20 补上两处：`mainstay` 档 `explorer` 不加载技能；决策类型门的咨询用宿主自带的 `advisor` 工具，派插件 `advisor` 才加载技能（跨厂商评审 `review.md` 第八节 G1，第九节第 3 小节 (2)5）。
