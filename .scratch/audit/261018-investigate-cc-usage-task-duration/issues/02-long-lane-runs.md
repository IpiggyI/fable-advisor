# 超时的车道一轮要走 60 到 120 多步模型调用

Status: wontfix

## 问题

2026-10-15 三份超时的 Grok 契约（C1、C3、C6），被杀前分别走了 61、124、80 步模型调用，模型时间 28 到 34 分钟，单步平均 10 到 28 秒。按时完成的 C2 只用了 13.6 分钟。六份契约正文 4.3K 到 6.2K 字符，改动 5 到 9 个文件，规模相近。步数为什么差这么多，没有查实。

压缩不是主因。Grok Build 的上下文窗口是 256,000 令牌，用到 85% 左右（约 218K）自动压缩，压缩后降到 21K 到 34K，任务接着做。每次压缩本身耗时 62 到 216 秒，期间不吐事件，回执里的 `max_idle_ms` 就是这段时间。压缩说明这一轮跑得长，它本身只占几分钟。

上下文变大后单步是否变慢，证据不一致：C3 在 150K 以上时单步从约 10 秒升到 15 到 22 秒；C1 没有这个趋势。

有一处纯浪费：C3 在 05:27:17（UTC）开始压缩，60 秒后被 `timeout_sec` 杀掉，续跑时又从头压缩一遍，耗时 216 秒。

## 证据

- 上下文窗口与压缩：各会话 `updates.jsonl` 里的 `auto_compact_started`（`tokens_used`、`context_window`、`percentage`）与 `auto_compact_completed`（`tokens_before`、`tokens_after`、`elapsed_ms`）。
- 步数与单步耗时：`events.jsonl` 里从 `waiting_for_model` 到下一次 `tool_execution` 的区间。上下文大小取 `updates.jsonl` 里 `_meta.totalTokens`。
- 对照表见 [问题报告 3.2 节](../problem-report.md)。

## 待定

- 步数差异的来源：契约本身的工作量、探索与重读、Grok 的推理风格。先跑问题报告第 6 节第 1 条探针。
- 可能的修法：契约增加「已知入口」一项，减少探索；同一契约里有两块互不依赖的工作时，按天然分界拆开。
- 验收线索：同类契约的步数与车道时长下降。

## 处理记录

- 2026-10-18：6.6.0 没有处理本单，原因没有查实（ADR 0035「未采纳」）。

## Comments

- 2026-12-13 文档整理清账：状态由 `needs-triage` 改为 `wontfix`。针对的 grok 车道已随 7.0.0 删除（ADR 0042），依据见 `.scratch/refactor/261213-reorganize-process-docs/issues/01-converge-statuses.md` B 组。
