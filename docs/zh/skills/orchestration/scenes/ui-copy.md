---
scene: ui-copy
lane: agy
role: advisor
mode: report
default_tier: mainstay
default_dial: gemini-4-neon[high]
max_rounds: 2
auto_diff: false
after: 采纳每条建议之前，先对照页面的真实行为核验它；保留站得住的那些。
---
针对页面服务的人群和它帮他们完成的任务，审阅上面描述的页面文案与交互流程。阅读列出的文件以了解真实行为；不要改动任何内容。

对每个问题给出：

- 它在哪里（界面、元素或 `file:line`）；
- 用户会误解什么或做不成什么，以及原因；
- 替换文案或改动后的步骤，用页面自己的语言写。

覆盖步骤顺序、标签与按钮、空状态、引导状态与错误状态，以及承诺了页面并不具备的行为的措辞。跳过纯样式。最后列出最重要的三处改动。
