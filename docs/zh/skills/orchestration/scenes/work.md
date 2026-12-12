---
scene: work
lane: codex
role: worker
mode: implement
default_tier: mainstay
default_dial: gpt-6.3-astra[medium]
max_rounds: 3
auto_diff: false
after: 根据 receipt 的核验结果与契约文件的限定路径 diff 验收；不要重跑已通过的检查。
---
在上面单元的 Files 之内实现它。你完成之后，runner 运行 Verification 命令，并把它们的退出码与输出记进 receipt。

- 守住每一条保留约束；遇到契约缺口时报告它，不要绕开。
- 新增或更新一个测试，使它在目标所述行为缺失时失败。
- 报告改了什么、你看到的检查证据，以及没做完的内容。
