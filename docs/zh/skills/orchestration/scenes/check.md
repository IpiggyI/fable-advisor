---
scene: check
lane: codex
role: advisor
mode: report
default_tier: mainstay
default_dial: gpt-6.3-astra[medium]
max_rounds: 2
auto_diff: false
after: 修正每一处确认的出入；这次核查之后同一问题再次失败时，停下，把证据和选项交给用户。
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
从干净上下文出发，对照代码核查上面的方案或诊断。

- 在来源处核验每一个事实论断，给出 `file:line` 并附简短引文。把它标为已确认、错误（附正确事实）或无法核验。
- 列出方案遗漏的同类项：其他入口、变体、平台、配置、文档。
- 对已失败两次的问题，指出证据支持的原因，以及能证明它的最小检查；证据不够时说明。
- 列出风险及其触发条件。跳过风格与偏好。

=== Round 2 ===：只复查自第 1 轮以来改动的条目以及它们涉及的论断。不要重新打开已确认的条目。
