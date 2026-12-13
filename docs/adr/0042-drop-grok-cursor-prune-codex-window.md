# 0042 — 移除 grok 车道与 Cursor 支持；SessionStart 清理 `.fable-advisor/` 过期文件；codex 车道续用窗口改为 1 小时

- **Status**: accepted（2026-12-06 椰椰提出；未发布，并入 7.0.0；遗留在 `advisor-*.md` 的 `readonly: true` 由 [ADR 0043](./0043-posture-retirement-and-code-over-prose.md) 决策 12 删除；路由档案新增只读 `agy` 车道的 `gemini-4-neon` 候选，见 [ADR 0045](./0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 5；决策 5 的 7 天保留期已被 [ADR 0047](./0047-remove-telemetry-on-demand-review.md) 决策 5 改为 30 天）
- **Date**: 2026-12-06
- **影响范围**:
  - 删除：`plugin/scripts/run-grok.mjs`、`plugin/skills/orchestration/lanes-cursor.md` 及其 `docs/zh/` 孪生、`cursor-hooks/`、`scripts/install-user-level.py`、`tests/test_install_user_level.py`、`tests/test_lane_family_gate.py`、`tests/test_user_level_archive.py`、`docs/agents/cursor-lane-gate.md`。
  - 修改：`plugin/skills/orchestration/routing-profile.md`（锚点、车道顺序、排名表、价格、续用窗口、到达方式、worker 行；删去 Cursor 表）、`SKILL.md`、`runners.md`、`lanes-claude-code.md`、`lanes-other-hosts.md` 及孪生；`plugin/scripts/routing-profile.mjs`、`plugin/scripts/run-batch.mjs`、`plugin/hooks/receipt-gate.py`、`plugin/hooks/session-start.py`、`plugin/hooks/hooks.json`；两个清单文件的描述；`README.md`；相关测试。
  - 协调件：`AGENTS.md`、`CONTEXT.md`、`docs/agents/plugin-release.md`。
- **关联**: 取代 [ADR 0009](./0009-grok-lane-dewrapper-runner.md)、[ADR 0010](./0010-dual-harness-single-source.md)、[ADR 0011](./0011-cursor-lane-family-gate-user-level.md)、[ADR 0025](./0025-cursor-grok-pinned-task-only.md)，以及 [ADR 0018](./0018-post-5-1-tuning.md) 决策 5（伴生安装器）与决策 9（cursor lane）。修订 [ADR 0033](./0033-host-classes-and-runners-split.md) 的宿主分类：Cursor 归入「其他宿主」。任务件：[`.scratch/refactor/261206-drop-grok-and-cursor/`](../../.scratch/refactor/261206-drop-grok-and-cursor/issues/01-drop-grok-cursor-prune-window.md)。

## 背景

椰椰 2026-12-06 声明三项调整：

1. 已不再使用 grok 车道和 Cursor。Grok 型号当初价智比高，几个月后已经落后。从正式安装的插件中移除，仓库里留或删都可以。
2. 插件产生的文件不会及时回收，`.fable-advisor/` 下持续堆积，需要清理逻辑。
3. GPT 车道的缓存时长延长为 1 小时。

本仓 `.fable-advisor/receipts/` 当时有 67 个文件；`tmp/` 与 `stray-acceptance/` 是以前的会话手工写入的，不是插件产生的。

## 决策

1. **grok 车道与 Cursor 支持从仓库删除，不只从发布物删除。** git 历史保留旧文件。留在仓库里要继续维护测试、中文孪生和措辞检查，没有使用方，所以删除。用户家目录下由旧伴生安装器写入的 Cursor 活体（`~/.cursor/rules/fable-lane-pin.mdc`、`~/.cursor/hooks/fable-lane-family-gate.py` 与 `~/.cursor/hooks.json` 里的对应条目）不在仓库内，由椰椰手动删除。
2. **Cursor 归入「其他宿主」。** `SKILL.md` 与 `lanes-other-hosts.md` 把其他宿主定义为「加载本技能、但不是 Claude Code 的宿主」。Cursor 若再加载本插件，按 `lanes-other-hosts.md` 处理，不读路由档案。
3. **路由档案只保留 Claude Code 表。** 两个解析器只读 Claude Code 表：`routing-profile.mjs` 不再要求 Cursor 表，`validateRoute` 只按 Claude Code 格校验拨盘；`route-gate.py` 本来只读 Claude Code 表。后果：Claude Code 的 explorer 行没有 GPT 候选，codex 车道的报告模式只服务 advisor。以前 `gpt-6.2-sol[high]` 的 explorer 能过校验，只因为 Cursor 表 `rescue` 格里有它。
4. **批次清单保留 `runner` 字段，只接受 `codex`。** 去掉字段会让已有清单失效而无收益；其他取值（含 `grok`）判为 `batch_invalid`，报错写明只接受 `codex`。
5. **清理放在 SessionStart 钩子。** 每次会话启动（含 clear 与 compact）按 7 天保留期清理 `<cwd>/.fable-advisor/` 下三类插件产物：`receipts/`（收据与核验日志）、`batches/`（顶层条目；目录按其中最新的 mtime 计龄）、`running/`（标记）。仍在 `pending/` 里的 spec，其 `<digest>.json` 与 `<digest>.verification-<n>.log` 不删，摘要算法与 receipt gate 相同。`pending/`、`handoff/`、`worktrees/` 及其他路径不动：前两者是未完成的工作，worktree 里有未合并的 diff。清理不跟随符号链接或 Windows 联接。清理在独立的异常处理里运行，失败只向 stderr 写一行诊断，判断卡照常注入。`sdk-` 入口的会话不注入判断卡，但同样清理。
   - 7 天是默认值：覆盖一周内的跨会话验收，又能让一次性收据在一周后消失。要保留更久，把收据另存到别处。
   - 不选 runner 退出时清理：没有车道运行的仓库也会堆积旧文件，而且 runner 不应删除其他契约的证据。
6. **codex 车道续用窗口从 30 分钟改为 1 小时。** 它是路由档案「Session reuse windows」的取值，是续用政策，不是供应商侧的缓存设置；runner 没有缓存时长参数。档案声明日期随之改为 2026-12-06。
7. **版本**：并入尚未推送的 7.0.0（major）。版本说明书第二部分补写本 ADR 的内容。

## 被否决的替代方案

- **只从 `plugin/` 删除、仓库保留 grok runner 与 Cursor 文件**：仍要维护测试与孪生，又没有使用方。
- **清理 `.fable-advisor/` 下全部超龄文件**：会删掉 `handoff/` 的跨会话交接和 worktree 里未合并的 diff。
- **把 `tmp/`、`stray-acceptance/` 纳入清理**：它们是会话手工写入的目录，不是插件产物；插件不应删除它没有写过的文件。
