# 12 — 第二批代码替代文本与面向代理的精简（并入 7.0.0）

Status: ready-for-agent

上游：[review.md](../review.md) 第十一节（2026-12-06 椰椰确认，唯一对账基准）；[ADR 0044](../../../docs/adr/0044-code-over-prose-round-two.md)。椰椰 2026-12-06 的指令：按第十一节第 4 小节第 1 至 4 步推进；工作区里工单 11 未提交的说明书改稿保留不动；全部测试和说明书增量同步完成后停下，不推送，交跨厂商会话终验。

## 验收标准

1. C2-1 至 C2-5 按 ADR 0044 决策 2 至 6 落地。每项都有测试，换回 `512e427` 的代码时这些测试会失败。
2. 硬上限按 ADR 0044 决策 8 达成：
   - `test_context_budget.py` 5/5。
   - 判断卡不超过 3,000 字符。
   - 10 个 agent 文件合计不超过 16,200 字符。
   - 上限不按实测放宽。
3. `batch-scheduler.md` 已拆出，有中文孪生。`SKILL.md` 和 `runners.md` 各留一行指针。
4. 第十一节第 3 小节逐文件的裁剪条目已执行，没有删掉独立的判断规则。裁剪前先列出各文件的判断规则清单，裁剪后逐条核对仍在。
5. `docs/zh/` 孪生和 `README.md` 已同步：`test_zh_mirror.py` 21/21，`test_shipped_wording.py` 全部通过。
6. WSL 全量 `tests/test_*.py` 通过。Windows 原生 Node 下两份 `.cjs` 通过。
7. 插件内部第 3 层复核按第十一节第 1 小节第 3 条的散文验收豁免执行。
8. `docs/manuals/7.0.0.html` 已增量同步，数字现场测量，不暂存。
9. 不推送。工单 11 的在途文件（`11-manual-rewrite.md`、`07-release-7-0-0.md`、`7.0.0.html`）不进工单 12 的提交。

## 计划

| 单元 | 内容 | 执行者 | 依赖 |
|---|---|---|---|
| U1（第 1 步） | ADR 0044；ADR 0043、0034 的反向指针；本工单；基线提交 | 主代理 | 无 |
| U2（第 2 步探针） | C2-5 的 `SubagentStart` 注入探针 | 主代理 | 无（已完成，见 Comments） |
| U3（第 2 步代码） | C2-1 至 C2-5 的代码与测试；在 `test_context_budget.py` 预设上限 | `codex` 车道 `worker`，`gpt-6.2-sol[medium]`，独立工作树 `.fable-advisor/worktrees/t12-code` | U1 提交 |
| U4（第 3 步英文） | 英文运行时 md 裁剪；拆出 `batch-scheduler.md`；`test_session_start.py` 里与判断卡第 29 行耦合的用例 | 主代理（`who=self`，ADR 0044 决策 9） | 不依赖 C2 的部分与 U3 并行；依赖 C2 的段落等 U3 合入 |
| U5（第 3 步镜像） | U4 改过的运行时 md 的 `docs/zh/` 孪生（含新增 `batch-scheduler.md`）；`README.md` | 同模派发 `worker` | U3 合入、U4 落盘 |
| U6（第 4 步） | 宽检查；插件内部第 3 层复核；提交；说明书增量同步 | 主代理执行检查；复核由插件 `advisor` | U5 |

- **隔离。** U3 在从 U1 提交建的独立工作树里跑：runner 要求工作树干净，而主工作区有工单 11 的未提交文件。U3 的 Files 与 U4 不相交。U4 和 U5 在主工作区进行。U5 运行期间，主代理不改 `docs/zh/**` 和 `README.md`，也不暂存、不提交。
- **合入。** U3 验收后，主代理把工作树里的改动（含新文件）应用到主工作区，然后删除工作树。
- **提交。**
  - U1 单独提交，只暂存本工单的立源协调件：ADR 0044、ADR 0043、ADR 0034、本工单、`review.md`、`spec.md`。
  - U3 至 U5 在 U6 的检查通过后合成一次提交，满足「运行时 md 与孪生同一次提交」。这样中间也不会出现上限测试未通过的提交。
  - 说明书不进这两次提交。
- **宽检查。** 执行者都是主代理，结果记在下方「Batch checks」：
  - WSL 全量测试：U5 落盘之后跑一次。
  - Windows 两份 `.cjs`：U3 合入之后跑一次，因为 U3 改了 `run-codex.mjs` 和 `run-batch.mjs`。
  - 说明书的解析、链接与截图检查：U6 末尾跑一次。

## Batch checks

- WSL 全量测试：pending。
- Windows 原生 Node 两份 `.cjs`：pending。
- 插件内部第 3 层复核：pending。
- 说明书检查：pending。

## Comments

- 2026-12-06 U2 探针（主代理）：通过，C2-5 走主路径。
  - 环境：Claude Code 2.1.337；草稿目录里的一次性插件，用 `--plugin-dir` 加载；主会话和子代理都是 `haiku`；工作目录在草稿区；继承的会话环境变量已清除。
  - 插件有两条 `SubagentStart` 钩子：一条不设 `matcher`，一条 `matcher` 写精确名 `saprobe:scout`。两条各注入一个随机口令。
  - 钩子收到的负载是紧凑 JSON。`agent_type` 是带命名空间的 `saprobe:scout`，另有 `agent_id`、`session_id`、`cwd`、`transcript_path`。
  - 后台派发两次，显式 `run_in_background: false` 的前台派发一次。三次里子代理都逐字复述了两个口令，且没有调用工具。
  - 子代理记录里有 `hook_additional_context` 附件，请求体里有一条 `SubagentStart hook additional context: …` 系统消息。父会话记录里没有这两种记录，口令只出现在子代理的回报和任务通知里。
  - 注意：不写 `run_in_background` 的派发在这个版本里按后台运行，所以前台路径另外用显式的 `false` 验证。
