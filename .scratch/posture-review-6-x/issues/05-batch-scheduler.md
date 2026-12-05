# 05 — 批次调度器 `run-batch.mjs`

Status: ready-for-agent

上游：[spec](../spec.md)；[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 13、14 有约束力。执行者：`codex` 车道 `worker`。接口是固定的，模块独立，和页面无关。

## 契约

**Objective**：新增批次调度器。确定性的控制流由它负责：依赖顺序、并发、隔离、收集回执、宽检查。验收标准：

1. **调用方式。** `node plugin/scripts/run-batch.mjs --batch <清单路径> --cwd <仓库>`。按设计在后台 Bash 里运行，结束时退出一次。
2. **清单格式**（JSON）：
   - `contracts`：数组，每项为 `{ "spec": ".fable-advisor/pending/<id>.json", "runner": "codex" | "grok", "needs": ["<id>", ...], "isolate": true | false }`。`<id>` 是 spec 文件名去掉 `.json`。
   - `wide_checks`：数组，每项为 `{ "name": "...", "command": "...", "covers": ["<id>", ...] }`。
   - `max_parallel`：正整数，默认 2。
3. **启动前校验。** 以下任一情况都不启动任何车道，写批次回执 `batch_invalid`，并以非零码退出：
   - 依赖成环；
   - 引用了未知的 `<id>`；
   - spec 文件不存在；
   - `runner` 取值不合法；
   - 同一个非隔离工作区里，两份契约的 Files 相交。
4. **调度：**
   - 一份契约在它 `needs` 的契约都拿到 `complete` 回执后启动，同时运行的数量不超过 `max_parallel`。
   - 每份契约调用对应的 `run-codex.mjs` 或 `run-grok.mjs`，参数为 `--spec`、`--cwd`。runner 本身不改。
5. **隔离：**
   - `isolate: true` 的契约在 `.fable-advisor/worktrees/<id>` 用 `git worktree add` 从 `HEAD` 建工作树；把它的 spec 复制进工作树的 `.fable-advisor/pending/`；runner 的 `--cwd` 指向该工作树。
   - 车道结束后，把回执与验证日志复制回主工作区的 `.fable-advisor/receipts/`。spec 字节相同，所以哈希也相同。
   - 回执为 `complete` 时，删除主工作区的待处理 spec。
   - 工作树保留不删，路径写进批次回执。合并差异由主代理负责。
6. **运行标记。** 调度器为它持有的每份主工作区待处理 spec，按 runner 的同一规则刷新 `.fable-advisor/running/<sha256>.json`，包括还在排队、尚未启动的 spec。这样回执门在排队期间放行停止。陈旧时间与 `MARKER_STALE_MS` 一致。
7. **失败策略：**
   - 一份契约的回执不是 `complete` 时，依赖它的契约不再启动，记为 `blocked`；彼此独立的契约继续跑。
   - 被挡下的契约不刷新运行标记，于是回执门会提示主代理处理它。
8. **宽检查。** 在它 `covers` 的契约全部 `complete` 之后跑一次。完整输出写进 `.fable-advisor/batches/<批次名>/<name>.log`。不满足条件时记为 `skipped`，并写明原因。
9. **批次回执 `.fable-advisor/batches/<批次名>.receipt.json`**，记录：
   - 每份契约的 `id`、`error_class`、回执路径、工作树路径；
   - 每项宽检查的结果与日志路径；
   - 批次总状态，取 `complete`、`partial`、`batch_invalid`、`interrupted` 之一。

   退出码：全部契约 `complete` 且宽检查通过时为 0，否则非零。
10. **中断。** 收到 SIGINT 或 SIGTERM 时，向子 runner 转发 SIGINT，由 runner 的 5 秒宽限处理；同时停止启动新契约，写 `interrupted` 批次回执后退出。

**Files**：新建 `plugin/scripts/run-batch.mjs`；新建 `tests/test_batch_scheduler.py`；在 `tests/test_runner_lifecycle_windows.cjs` 加批次中断用例，或另建同风格的 `.cjs` 测试。

**Interfaces**：
- `run-codex.mjs`、`run-grok.mjs`、`plugin/hooks/receipt-gate.py` 的行为不变。
- 回执与运行标记的路径和格式与 runner 一致。
- 工单 02 在 `runners.md` 里按本工单第 1–9 条写用法。

**Constraints**：
- 只用 Node 内置模块。
- 测试用桩 runner，不调用真实的 codex 或 grok。
- 不改现有 runner。

**Verification**：`python3 tests/test_batch_scheduler.py`。它至少覆盖以下情况：依赖顺序；并发上限；成环与 Files 相交时报 `batch_invalid`；失败后依赖方被挡、独立方继续；排队期间运行标记新鲜；隔离契约的回执复制回主工作区；宽检查只跑一次；中断。另外运行 `python3 tests/test_runner_lifecycle.py`、`python3 tests/test_receipt_gate.py`。

## Comments
