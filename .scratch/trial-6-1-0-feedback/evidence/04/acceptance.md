# 契约 04 的验收（接手会话，2026-10-04）

车道：grok `grok-4.7[high]`（已提交，未观测），会话 `6b4de34c-f5dd-4064-93b8-7a6f38920fc3`，回执 `735b0bd8….json`，`complete`，`finished_at` 2026-10-03T17:20:16Z。契约原文从 grok 的 `prompt_history.jsonl` 取回，存为 `contract-04-prompt.md`，因为 runner 在 `complete` 时删除了 pending 文件。

按 D1 第 3 条核对：

- 主会话完整读了 `route-gate.py`，对照契约 A 至 H 与 D2 规则 1 至 8。规则 1 至 8 都有实现。拒绝理由统一以 `fable-advisor route gate:` 开头。解析函数 `parse_routing_profile` 是纯函数。
- 读了 `tests/test_route_gate.py` 的夹具和主要用例（2、3、13 至 21）。夹具按阶段零的样本搭建，断言区分放行（stdout 为空）与拒绝（`deny` 加理由片段）。用例 14 的会话记录含一行 80KB 的填充，因此覆盖了按 64KB 分块倒读的边界。
- 车道的变异检查：关掉格子校验后，用例 10 失败。
- 主会话另做的检查（车道看不到契约 01 的新档案）：两个解析器对主工作目录的真实档案输出相同的 `claude_code` 表。

合入：`contract-04.patch`（`hooks.json` 的差异和两份新文件）已应用到主工作目录，`cmp` 与 c04 一致。

修正契约（契约缺口，同一 grok 会话续跑，窗口之内）：

1. 宿主会写 `message.model` 为 `<synthetic>` 的助手记录。本仓库 42 份会话记录里有 2 份，内容是 API 错误提示。钩子把它当成会话型号，API 报错后的下一条回复里的同模派发会被误拒。
2. D2 规则 8 要求拒绝理由列出该角色、该档位的合法拨盘。契约 G 只要求拨盘或档位出错时列出，缺少 `model` 等情况没有列出。

留给批次 advisor 验收：同模派发不查格子，所以会话型号不是锚点型号时，钩子放行（契约 E6，用例 16 用的就是 `haiku-9-9`）。`lanes-claude-code.md` 规则 2 写的是「不能规范化为锚点的型号一律拒绝」。规则 5 是同模派发的专门规定，它的写法比规则 2 具体。所以要判断：是改条文，还是改机制。

## 修正契约的验收

回执 `01fd385e….json`，`complete`，`resumed_from` 等于原会话 id，17:25:05Z 至 17:29:51Z。`changed_files` 含 `hooks.json`，因为 c04 在本轮开始前已有第一轮的改动；`cmp` 确认 `hooks.json` 没变。

主会话读了 `route-gate.py` 的修正差异（`contract-04-fix.patch`）：

- 倒读时跳过 `message.model` 为 `<synthetic>` 的记录，全是合成记录时按没有助手记录处理；
- `with_legal_dials` 给可解析的 `mainstay`、`crux`、`rescue` 路由的拒绝理由补上合法拨盘，只补一次；缺路由、坏路由和 `same-model` 的理由不变；
- `parse_routing_profile` 没改。

新增用例 7b、16b、21b 读过，各自在缺少对应修正时会失败。`test_route_gate.py` 40/40，`test_shipped_wording.py` 42/42。两份文件已整份复制到主工作目录。

## 批次 advisor 验收后的返工

advisor 第一轮（`evidence/batch/advisor-acceptance-1.json`）指出钩子的两处缺陷，作为返工票发给同一 grok 会话（窗口之内）：

- 同模派发只比较会话型号，没有要求推出的型号在档案里。D2 规则 2 要求非锚点型号一律拒绝，规则 5 只免去格子校验。
- `name` 为空字符串或 `null` 时被放行（D2 规则 6）。

回执 `ce4cba02….json`，`complete`，`resumed_from` 等于原会话 id，17:42:37Z 至 17:48:06Z。主会话读了差异（`contract-04-rework.patch`）：

- 新增 `models_in_profile`，型号从档案的 Claude Code 表取；
- 同模派发在会话型号比较之后，检查推出的型号是否在这张表里；
- `name_is_set` 改为判断字段是否存在。

用例 16 和 16b 改用 `sonnet-5-5[high]`，它在档案里，但不在夹具的 worker 格里，所以「免去格子校验」仍被覆盖。新增 16c（`haiku-9-9` 被拒）、6b（`name` 为 `""`）、6c（`name` 为 `null`）。`test_route_gate.py` 43/43，`test_shipped_wording.py` 42/42。两份文件已整份复制到主工作目录。
