# 03 — 删除路由关口、方案关口与 Bash 轮询检查

Status: resolved

Blocked by: 02

依据：[规格](../spec.md)实现决定第 1、3、4 条；自检报告第三节。

## 要做什么

删除两个关口和 Bash 轮询检查。编辑关口和收尾关口不在本工单里，它们由工单 11 改成提醒。

- 删除两个关口的钩子脚本：`route-gate.py`、`plan-gate.py`。
- 钩子清单去掉工具调用前的三个条目（`Agent|SendMessage`、`Bash`、`ExitPlanMode`）。`Edit|Write|MultiEdit|NotebookEdit` 的条目留给工单 11。描述文字去掉这两个关口和 Bash 轮询检查。
- 删除两个关口的测试：`test_route_gate.py`、`test_plan_gate.py`。`test_routing_profile_parity.py` 读的是路由关口里的档案解析器，一并删除。
- 钩子清单的测试增加一条断言：清单里没有匹配 `Agent`、`SendMessage`、`Bash`、`ExitPlanMode` 的条目。
- 编辑关口、收尾关口、会话开始钩子、子代理开始钩子的行为不变。

技能正文和车道文档里描述这两个关口的句子，由工单 08 和 09 统一改写，本工单不改。

## 验收标准

- [x] 钩子清单是合法的 JSON；工具调用前只剩 `Edit|Write|MultiEdit|NotebookEdit` 一个条目；描述文字里没有路由关口、方案关口和 Bash 轮询检查。
- [x] 清单的测试在加回路由关口、方案关口或 Bash 轮询检查的条目时失败。
- [x] `plugin/hooks/` 和 `tests/` 里没有对已删除脚本的引用。
- [x] `python3 tests/test_hook_launcher.py`、`test_edit_gate.py`、`test_receipt_gate.py`、`test_session_start.py`、`test_subagent_start.py` 通过。

## 备注

本工单和工单 04 的文件不相交，可以并行。两张工单都会让 `test_routing_profile_parity.py` 失败，这份测试归本工单删除，工单 04 的验证清单不含它。

## Comments

- 2026-12-21：codex 车道 `gpt-6.3-astra[medium]` 完成，回执 `complete`（会话 `01a29902-76e9-7d72-9062-cc007446cd27`），8 条验证全部通过。第 1 层验收：保留的四个钩子条目与 HEAD 逐字相同；把 `Agent|SendMessage` 条目临时加回清单，`test_hook_launcher.py` 的清单测试失败 2 项，已还原。`test_subagent_start.py` 原先从 `test_route_gate.py` 引入的两个辅助函数移进了它自己的文件。
