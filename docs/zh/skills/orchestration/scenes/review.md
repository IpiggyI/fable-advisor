---
scene: review
lane: codex
role: advisor
mode: report
default_tier: mainstay
default_dial: gpt-6.3-astra[medium]
max_rounds: 2
auto_diff: true
after: 只把 blocking 发现作为返工发回；第 2 轮仍有 blocking 发现时，把这些发现和选项交给用户。
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
对照契约审阅上面的改动。阅读 diff 及其周围的代码；receipt 里的检查结果是证据，不要重跑。

第一行是裁决：`ACCEPT`、`ACCEPT-WITH-REWORK` 或 `REJECT`。然后列出发现，每条以 `blocking` 或 `suggestion` 开头，并给出 `file:line`。

一条发现只有同时满足两点时才是 `blocking`：它点出具体的触发路径（哪个输入、哪个状态、哪些步骤），并且后果属于下列之一：违反验收标准或保留约束；缺少契约要求的核验；数据丢失或损坏；计算结果错误；越权或绕过认证；错误的外部副作用；崩溃或发布失败。其余一律是 `suggestion`。

=== Round 2 ===：作者标为不改、并写明理由的条目即已结案；不要再提。不要报告第一轮没有报告的旧代码。不要报告低风险条目。
