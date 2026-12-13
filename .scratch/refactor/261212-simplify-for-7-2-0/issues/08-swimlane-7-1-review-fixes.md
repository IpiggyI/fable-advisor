# 08 — 7.1.0 评审清单在 7.2.0 发布前收口

Status: resolved

依据：[`.scratch/feature/261212-add-swimlane-workflow-7-1-0/review.md`](../../../feature/261212-add-swimlane-workflow-7-1-0/review.md)（Gemini 对 `fed0a97..fed33f0` 的跨厂商评审，7 项 `blocking`、6 项 `suggestion`）。2026-12-12 椰椰：「7.1.0版本还未处理的问题清单，在发布7.2.0之前需要处理掉」。本工单阻塞工单 05 的提交与推送。

## 逐项对照 HEAD（`16d1262`）

| 项 | 现状 | 处理 |
|---|---|---|
| B1 | `fed33f0` 收进了标注不入库的 `.scratch/feature/261212-add-swimlane-workflow-7-1-0/review-handoff-agy.md` 与 `.gitignore` 的 `.agent-discuss/` 一行；之后的提交都没碰这两个路径；全部未推送 | 椰椰选定改写本地历史：从 `fed33f0` 起的 5 个提交树里去掉该指引，`fed33f0` 的 `.gitignore` 退回 `fed0a97` 版本；文件本身留在工作区（指引成为未跟踪文件，`.gitignore` 一行成为未提交改动）；提交信息、作者与时间不变 |
| B2 | 314b385 已改正插件条目描述；顶层 `metadata.description` 仍只列 codex / claude / handoff 三条车道 | 补上 agy |
| B3 | 仍在：`dispatch.mjs` 的 `buildSpec` 要求 `--effort` 与型号后缀一致，`main` 再把带后缀的型号原样交给 `validateRoute`，必被拒；旧 GPT 型号没有按 `run-codex.mjs` 的 `ROUTE_MODELS` 读作 `gpt-6.3-astra` | 修：agy 后缀型号未给 `--effort` 时取后缀，路由检查与 `run-agy.mjs` 的 `validateSpecRoute` 一致；codex 车道的旧型号按同一映射检查 |
| B4 | 仍在：`roundNumber` 数所有会话键或 `resumed_from` 等于该编号的回执，`cooldown`、`interrupted`、`agy_unavailable` 等没有车道运行的回执也算一轮 | 修：只数带 `lane_finished_at` 的回执（车道确实跑过）；ADR 0045 决策 12 补明口径 |
| B5、B6、S1、S2、S3 | 代码已随工单 07 删除（`findingCounts`、`audit-telemetry.py`、`allow_after_deny` 与 `.seen` 误拒判定） | 不处理，记为失效 |
| B7、S5 | `docs/manuals/7.1.0.html` 的错锚点、越界行号、回执键遗漏、状态前后矛盾仍在 | 椰椰选定原地修正，按 `fed33f0` 的文件；B7 第 1 条（台账写入时机）照 7.1.0 当时的代码改正；7.2.0 说明书第 20 节加一条记录 |
| S4 | 仍在：`dispatch.mjs:166` 的报错是中文 | 改英文，同步测试断言 |
| S6 | ADR 0041 复盘口径表第 96 行的空行仍在；`swimlane-7-1/spec.md` 仍是 `needs-triage` | 删空行；spec 与 `review.md` 在 7.1.0 随 7.2.0 推送后改 `resolved` |

## 分工

```
Unit: 08a B1 改写本地历史 who=self basis=git 操作留在主会话，椰椰已授权
Unit: 08b dispatch.mjs 的 B3、B4、S4 与测试，marketplace 描述 B2 who=self basis=评审修复，几十行；第 3 层由插件 advisor 跨厂商验收
Unit: 08c 7.1.0 说明书 B7、S5 who=self basis=逐条对照 fed33f0 的锚点修正
Unit: 08d ADR 0041 空行、ADR 0045 决策 12 口径 who=self basis=协调件
```

08b 改了 `dispatch.mjs` 的行为，所以工单 05 的 7.2.0 说明书要补写（第 12、17、19、20、22 节），B1 与 B3 要重跑；说明书第 2 轮事实核查覆盖这些新增内容。

## Verification

1. B1：`git show --name-status <新 7.1.0 提交>` 不含 `review-handoff-agy.md` 与 `.gitignore`；新 HEAD 与旧 HEAD 的树差异只有这两个路径；工作区里两者都还在。
2. B3、B4、S4：`python3 tests/test_dispatch.py` 含新用例：`--model gemini-4-neon-xhigh` 不给 `--effort` 能写出规格；codex 场景给旧 GPT 型号能过路由；冷却或中断回执不占轮次。
3. B2：`marketplace.json` 可解析，`test_shipped_wording.py` 通过。
4. B7、S5：清单列出的每一处都改过，HTML 可解析。

## Comments
- 2026-12-12 B1 完成（椰椰当次授权「改写本地历史」「撤出这一行」）。做法：逐个读出 `fed33f0..16d1262` 的 5 个提交对象，在临时索引里删去 `.scratch/feature/261212-add-swimlane-workflow-7-1-0/review-handoff-agy.md`、把 `.gitignore` 换成 `fed0a97` 的版本，只改提交对象的 `tree` 与 `parent` 行后写回；提交信息、作者与时间不变；`git update-ref` 移动 `main`，再 `git reset -- <两个路径>` 让索引跟上。工作区没动：指引成为未跟踪文件，`.gitignore` 的 `.agent-discuss/` 一行成为未提交改动。核对：新旧 HEAD 的树差异只有这两个路径（−118 行）；新 7.1.0 提交的 `--name-status` 不含它们。
  - 哈希对照（旧 → 新）：`fed33f0` → `dccd4c6`（Release 7.1.0）；`73838a8` → `3c528d2`（工单 01 至 04）；`314b385` → `5adc5c5`（7.1.0 缺漏）；`9180e68` → `33426f8`（工单 06）；`16d1262` → `5599923`（工单 07）。`.scratch/` 里此前的记录保留旧哈希；会推送且读者要执行命令的地方（`docs/manuals/7.2.0.html`、ADR 0046）改用新哈希。
  - 旧提交留在本地分支 `backup/pre-b1-rewrite`，推送并确认后删除。
- 2026-12-12 08b 完成并验收：
  - 改动：`runner-common.mjs` 新增 `CODEX_ROUTE_MODELS`（原 `run-codex.mjs` 的 `ROUTE_MODELS` 移来，两处共用）；`dispatch.mjs` 的 agy 后缀型号没给 `--effort` 时取后缀，路由检查去掉后缀，codex 旧型号按映射检查；`roundNumber` 只数带字符串 `lane_finished_at` 且结果不是 `interrupted` 的回执；轮次上限报错改英文；`marketplace.json` 顶层描述补 agy；`plan-gate.md` 与孪生、README 的 `max_rounds` 句补「只数车道跑完且未被中断的运行」；ADR 0045 决策 12 补明口径；ADR 0041 删去表内空行。
  - 检查：`test_dispatch` 20/20；新增与改动的 3 个用例在 HEAD 的 `dispatch.mjs` 上失败，中断条件单独去掉时轮次用例失败；`test_runner_contract`、`test_runner_lifecycle`、`test_agy_runner`、`test_routing_profile_parity`、`test_context_budget`、`test_zh_mirror`、`test_shipped_wording` 都通过。
  - 第 3 层（`gpt-6.3-astra[medium]`，自写报告模式规格）：第 1 轮 `ACCEPT-WITH-REWORK`，回执 `.fable-advisor/receipts/1507e4250d518d95465f4be6975ec10731ab19b97ad05614cb33592983b6511b.json`，一条阻断：被 Ctrl+C 中断的续用运行带字符串 `lane_finished_at`，仍占一轮；主代理定级 `blocking`（违反本工单自定的验收标准），已修。第 2 轮续用同一会话 `ACCEPT`，回执 `.fable-advisor/receipts/3d895993628cf029e9baf122b96a0f6f81433c620f0621bd8734d07a67f8f786.json`。
- 2026-12-12 08c 完成：`docs/manuals/7.1.0.html` 按 `dccd4c6`（与 `fed33f0` 的 `plugin/` 相同）逐处核对后修正：B7 的 4 处锚点（`SKILL.md:16` 改 `SKILL.md:117` 与 `lanes-claude-code.md:19`；`lanes-claude-code.md:14`、`:20`、`:14-16` 改 `:3`、`:9` 加 `routing-profile.md:45`、`:3-5`）、钩子总表 `edit_gate` 台账时机、工单 06 状态 `ready-for-human`、第 22 节与第 23 节的版本字段表述；S5 的 `runner-common.mjs:441-539`、`:541-625`（两处）、`:362-385`、`audit-telemetry.py:486-523`、`routing-profile.md:24-32`、`SKILL.md:131` 与 `:125` 的顺序、agy 回执补「信封」一行（`receipt_version`、`cwd`、`spec_hash`）、第 1290 行限定为 `test_context_budget.py` 管的文件。HTML 可解析。7.2.0 说明书第 367 行有同一个错锚点 `SKILL.md:16`，随工单 05 一并改。
- 2026-12-12 08d 完成；7.2.0 说明书第 2 轮事实核查查出 7.1.0 说明书的文件计数仍含 `.gitignore`（B1 改写后为 32 个修改、25 个新增、共 57 个，+1,292 −683），已改。本工单 `resolved`；`.scratch/feature/261212-add-swimlane-workflow-7-1-0/review.md`、`swimlane-7-1/spec.md` 的状态在推送后改 `resolved`。
