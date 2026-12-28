---
scene: plan
lane: agy
role: advisor
mode: report
mainstay_dial: gemini-4-neon[xhigh]
crux_dial: gemini-4-neon[xhigh]
auto_diff: false
after: 对照代码核验每一条 [inferred] 和每一项关键主张，再把这份方案与你自己的草稿合并。告诉用户哪些地方一致、采纳了哪些以及原因、代码排除了哪些、还有什么待决定。Gemini 可以运行命令，所以要检查 git status。
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
为上面的目标独立起草一份方案。阅读列出的文件，以及它们引向的代码；不要改动任何内容。

按这些部分简要作答；只有目标要求时，才给出完整设计：

1. **结论：** 你推荐的做法，用几句话写。
2. **建议：** 编号列出。你在代码里核验过的标 `[checked]`（给出 `file:line`），没有核验的标 `[inferred]`。
3. **风险：** 可能出什么问题，以及每一项的触发条件。
4. **留给用户决定：** 取决于用户偏好或权限的选择。
5. **没查到：** 你找过、但无法确认的内容。

在后续轮次里，只回答新问题，并说明它改变了之前哪些条目。
