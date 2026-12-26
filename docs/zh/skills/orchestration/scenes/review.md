---
scene: review
lane: codex
role: advisor
mode: report
mainstay_dial: gpt-6.3-astra[high]
crux_dial: gpt-6.3-astra[high]
auto_diff: true
after: 对照代码核验每条发现，并自己给它定级；只有你定为 blocking 的发现才修复或发回。第 2 轮仍有 blocking 发现时，停下，把这些发现和选项（接受、继续、改方案）交给用户。Gemini 可以运行命令，所以 Gemini 评审之后要检查 git status。
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
对照契约审阅上面的改动。阅读差异及其周围的代码；回执里的检查结果是证据，不要重跑。

第一行是裁决：`ACCEPT`、`ACCEPT-WITH-REWORK` 或 `REJECT`。然后列出发现，标签与写法按上文「作答」。

=== Round 2 ===：作者标为不改、并写明理由的条目即已结案；不要再提。不要报告第一轮没有报告的旧代码。不要报告新的 `rare` 条目。
