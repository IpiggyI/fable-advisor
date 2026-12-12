---
scene: plan
lane: agy
role: advisor
mode: report
default_tier: mainstay
default_dial: gemini-4-neon[high]
max_rounds: 2
auto_diff: false
after: 对照代码核验每一条 [inferred]，按 plan-gate.md 的四个标题合并，并以 Gemini: <spec_hash> 引用这份 receipt。
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
为上面的目标独立起草一份方案。阅读列出的文件，以及它们引向的代码；不要改动任何内容。

按这些部分作答：

1. **结论：** 你推荐的做法，用几句话写。
2. **建议：** 编号列出。你在代码里核验过的标 `[checked]`（给出 `file:line`），没有核验的标 `[inferred]`。
3. **风险：** 可能出什么问题，以及每一项的触发条件。
4. **留给用户决定：** 取决于用户偏好或权限的选择。
5. **没查到：** 你找过、但无法确认的内容。

在后续轮次里，只回答新问题，并说明它改变了之前哪些条目。
