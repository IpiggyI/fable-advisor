---
scene: review
lane: codex
role: advisor
mode: report
default_tier: mainstay
default_dial: gpt-6.3-astra[medium]
max_rounds: 2
auto_diff: true
after: 主代理自己给每条发现定级；只有定为 blocking 的发现作为返工发回。第 2 轮仍有 blocking 发现，或同一处连续两轮有 blocking 发现时，按 SKILL.md 的审查轮次规则处理。
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
对照契约审阅上面的改动。阅读 diff 及其周围的代码；receipt 里的检查结果是证据，不要重跑。

第一行是裁决：`ACCEPT`、`ACCEPT-WITH-REWORK` 或 `REJECT`。然后列出发现，每条标 `blocking`、`suggestion` 或 `rare`，并写出 `file:line`、触发路径、真实用户的后果、触发前提是否常见；`rare` 发现放在 `Rare` 标题下。

=== Round 2 ===：作者标为不改、并写明理由的条目即已结案；不要再提。不要报告第一轮没有报告的旧代码。不要报告新的 `rare` 条目。
