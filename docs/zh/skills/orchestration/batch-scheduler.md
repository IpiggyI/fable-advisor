# 批次调度器

把同一批次的两份及以上 runner 契约交给批次调度器 `scripts/run-batch.mjs` 之前阅读本文。一份契约在它需要的契约都拿到 `complete` receipt 后由调度器启动；调度器限制同时运行的数量，隔离标了隔离的契约，跑宽检查，然后退出。只有一份 runner 契约时，直接用对应的 runner 跑。

按 [runners.md](runners.md) 第 1 节把每份契约的 spec 写到 `.fable-advisor/pending/<id>.json`。清单写在 `.fable-advisor/pending/` 以外，因为 receipt gate 把那里的每个 `.json` 文件都当作 spec；可以写在 `.fable-advisor/batches/<批次名>.json`。然后把调度器本身作为一次后台 Bash 调用运行：

```bash
node "<plugin-root>/scripts/run-batch.mjs" --batch ".fable-advisor/batches/<批次名>.json" --cwd "$(pwd)"
```

**清单**是 JSON：

```json
{"contracts": [
  {"spec": ".fable-advisor/pending/api.json", "runner": "codex", "needs": [], "isolate": false},
  {"spec": ".fable-advisor/pending/client.json", "runner": "codex", "needs": [], "isolate": true}],
 "wide_checks": [{"name": "full-suite", "command": "npm test", "covers": ["api"]}],
 "max_parallel": 2}
```

- `contracts` — 必填。`spec` 是直接位于 `.fable-advisor/pending/` 下的文件；文件名去掉 `.json` 就是契约的 id。`runner` 取 `codex`。`needs` 列出必须先拿到 `complete` receipt 的 id。`isolate` 必填。
- `wide_checks` — 必填，没有时写 `[]`。每项有 `name`（一个普通文件名）、一条 shell `command`，以及它覆盖的 id 列表 `covers`。
- `max_parallel` — 可选，默认 2。

清单不合规时，批次为 `batch_invalid`：不启动任何车道，批次 receipt 的 `reason` 写明原因。Files 相交检查不展开通配符，所以通配符覆盖的重叠查不出来。

**共用与隔离。** 非隔离契约在主工作目录里运行。SKILL.md「并行」的四个共用条件里，调度器守住两个：Files 不相交；没有报告模式的 runner 同时运行。争用构建锁、输出目录或版本控制操作的契约，或 Verification 会覆盖另一份契约文件的契约，设 `isolate: true`。隔离契约在 `.fable-advisor/worktrees/<id>` 里运行，这个工作树用 `git worktree add --detach` 从 `HEAD` 建出，所以它看不到任何未提交的改动。它的 runner 退出后，调度器把 receipt 与核验日志复制到主工作目录的 `.fable-advisor/receipts/`，receipt 为 `complete` 时删除主工作目录里它的 pending spec。主代理合并它的 diff，并在同一 id 再次使用之前删除这个工作树；路径已存在时，该契约记为 `scheduler_failed`。

`needs` 按 `complete` receipt 决定先后，不按验收：需要另一份契约验收后结果的契约，在那次验收之后派发，不放进同一批。`needs` 只在非隔离契约之间传递改动；主代理合并之前，任何契约都看不到隔离契约的改动。

**失败。** 依赖一份没有 `complete` receipt 的契约的那些契约不启动，记为 `blocked`；彼此独立的契约继续运行。

**宽检查**在所有契约结束后，在主工作目录里逐项运行。覆盖的契约没有全部 `complete` 的检查记为 `skipped`，并写明原因。它的完整输出写进 `.fable-advisor/batches/<批次名>/<name>.log`。`covers` 不点名隔离契约：要覆盖其改动的检查在合并之后、在批次之外运行。调度器跑的宽检查，只有在它覆盖的契约随后都验收通过、没有返工时，才算 SKILL.md「每条检查只跑一次」里的那次批次检查；返工之后，它按那一节重跑。

**批次 receipt** 是 `.fable-advisor/batches/<批次名>.receipt.json`：

- `status` — `complete`、`partial`、`batch_invalid` 或 `interrupted`。
- `contracts` — `id`、`error_class`、`receipt_path`、`worktree_path`（非隔离时为 null）。`error_class` 是 runner 的错误类，或调度器自己的取值：`batch_invalid`、`blocked`、`interrupted`、`marker_conflict`（另一个 runner 已持有该 spec 的运行中标记：这份契约没有运行，它的 pending spec 保留）、`no_receipt` 或 `scheduler_failed`。
- `wide_checks` — `name`、`status`（`passed`、`failed`、`skipped`）、`exit_code`、`log_path`、`reason`。

只有全部契约 `complete` 且全部宽检查 `passed` 时，退出码才为 0。

**receipt gate。** 每份排队中或运行中的契约都有新鲜的运行中标记，所以本轮可以结束，调度器退出时宿主会唤醒会话。一份契约结束时没有 `complete` receipt，就保留它的 pending spec，调度器立即删除它为这份契约持有的标记：从那时起，即使批次仍在运行，receipt gate 也阻止结束，直到主代理处理它。

**中断。** 收到 SIGINT 或 SIGTERM 时，调度器向它的 runner 转发 SIGINT，停止正在运行的宽检查，不再启动新契约，并写 `interrupted` 批次 receipt。

**验收。** 每份 receipt 都只是它自己那份契约的证据；验收（[runners.md](runners.md) 第 4 节）和合并隔离契约的 diff 仍归主代理。
