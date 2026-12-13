# 契约 05 的验收（接手会话，2026-10-04）

车道：grok `grok-4.7[high]`（已提交，未观测），会话 `d59146e4-67c1-4381-9da7-15692ae7a261`，回执 `95eeebbc….json`，`complete`，17:25:05Z 至 17:32:10Z。在主工作目录运行，`dirty_baseline` 为 `true`，所以 `changed_files` 混有既有改动；本契约只新增了 `tests/test_routing_profile_parity.py`。

主会话的核对：

- 读了整份预期表，逐格对照档案原文（`routing-profile.md` 第 61 至 63 行、第 73 至 75 行）：Claude Code 与 Cursor 两张表的 18 格都一致，worker 行与 ADR 0030 决策 8 相同。预期表是字面量，不由任何解析器生成。
- 车道把四处 explorer 格的手写顺序改成了 `gpt` 在 `grok` 之前。候选集合没变，改的只是排序：契约要求每格按字典序排列，`p` 排在 `r` 前面。
- 变异检查：在档案副本里删掉 Claude Code 表 explorer `mainstay` 的 `haiku-4-5`，以及 Cursor 表同一格的 `composer-2.5-fast`。两个解析器的输出彼此一致，但都与预期表不同，测试失败（3、12、21 号，退出码 1）。这证明两个解析器一起漏读时测试也会失败。
- 车道检查：`python3 tests/test_routing_profile_parity.py` 29/29。
