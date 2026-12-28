---
scene: work
lane: codex
role: worker
mode: implement
mainstay_dial: astra[medium]
crux_dial: astra[high]
auto_diff: false
after: 先读报告里的 GAPS；因事实有误而停下的 worker 没有完成任务。然后根据回执的核验结果与契约文件限定路径的差异验收；不要重跑已通过的检查。
---
在上面单元的 `Files` 之内实现它。你完成之后，运行器运行 `Verification` 命令，并把它们的退出码与输出记进回执。

- 新增或更新一个测试，使它在目标所述行为缺失时失败。
- 报告改了什么、你看到的检查证据，以及没做完的内容。
