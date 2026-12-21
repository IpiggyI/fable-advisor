# 06 — 传达修复：验证命令与三项摘要

Status: resolved

Blocked by: 04, 05

依据：[规格](../spec.md)实现决定第 13、14、42 条；自检报告 11.2 第二、第三条和第十二节。

## 要做什么

修掉两处已经核实的传达错误。两处都不新增拒绝。

- **验证命令不再被悄悄丢掉。** 报告类场景（`plan`、`review`）收到 `--verification` 时照常派发，不执行这些命令。派发入口在开始时的标准错误和结束时的摘要里各写明一次：报告类场景不执行验证命令，收到的几条没有执行；要让读者看到已有的检查结果，就把回执或输出文件的路径放进 `--files`，或写进目标文字。agy 运行器收到带验证命令的规格时同样照常运行，并写明没有执行。
- **三项分开。** 派发入口结束时的摘要分开给出运行状态、验证结果、判词三项，规则见规格第 14 条。实现类没有验证命令时，验证一行写明这次改动没有经运行器验证。其余摘要行不变。

每一处先写出会失败的测试，再改代码。现有测试里确认「悄悄丢掉」的那条断言改成：照常派发，并在标准错误和摘要里写明没有执行。

## 验收标准

- [x] 改代码之前，两处的新测试各有一次失败的运行记录。
- [x] `--scene review --verification <命令>` 照常写出待验收规格并运行车道；规格的验证列表是空的；标准错误和摘要里都有「没有执行」和改法两点说明。
- [x] 直接交给 agy 运行器的规格带验证命令时，运行照常完成，标准错误里写明没有执行。
- [x] 判词是 `ACCEPT` 而验证失败的回执，摘要里运行状态、验证结果、判词各占一行，读者不会把它读成通过。
- [x] 实现模式的摘要给出通过和失败的条数；没有验证命令的实现类运行写明这次改动没有经运行器验证；没有验证命令的报告类运行写明没有验证命令。
- [x] `python3 tests/test_dispatch.py`、`test_agy_runner.py` 通过。

## Comments

- 2026-12-21：与工单 05 合成一张契约，codex 车道 `gpt-6.3-astra[medium]`，会话 `01a29902-96ac-7632-8305-cfd711b15dc0`，回执 `complete`，11 条验证全部退出 0。车道报告的改代码前失败记录：`test_dispatch.py` 的 `test_each_scene_dispatches_legal_spec`（失败 2 项）和 `test_verdict_does_not_hide_failed_verification`（失败 1 项，输出是旧的 `error_class: verification_failed` 一行），`test_agy_runner.py` 的 `test_verification_commands_are_skipped_with_notice`（失败 1 项）。第 1 层验收读了 `dispatch.mjs` 的差异：报告类场景在派发开始时写一次「不执行验证命令」及改法（`RESULTS_ADVICE`），结束时由 `printOutcome` 分 `run:`、`verification:`、`verdict:` 三行输出，`error_class` 和 `reason` 两行并入 `run:`；`run-agy.mjs` 收到验证命令时照常运行并写明没有执行。Windows 实机未运行。
