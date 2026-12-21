# 07 — claude 车道代理文件按探针结果重排

Status: resolved

Blocked by: 02, 03, 04

依据：[规格](../spec.md)实现决定第 6、18 至 21 条；工单 01 的结论；决策记录 0050。

## 要做什么

按工单 01 命中的那一行重排代理文件，让路由档案的默认型号和强度不靠主代理手抄。

- 两个探针都通过时：每个角色每个档位一个代理文件，共 6 个，frontmatter 带规格第 19 条表里的默认型号别名和强度。
- 探针甲通过、探针乙不通过时：每个角色一个代理文件，共 3 个；默认拨盘由工单 08 写进判断卡。
- 探针甲不通过时：代理文件维持现有的 10 个；默认拨盘由工单 08 写进判断卡。本工单只做下面两项里仍然适用的部分。
- 子代理开始钩子按角色认出新的代理文件名，注入对应的执行侧前言。
- 工单 04 的一致性测试扩到代理文件：默认值在代理文件里时，逐个文件对照路由档案的表格。
- 代理文件的描述文字和中文孪生同步；改名或删除的文件，孪生随之改名或删除。

## 验收标准

- [x] 代理文件的数量、名字和 frontmatter 与工单 01 命中的那一行一致。
- [x] 每个角色的代理都能拿到执行侧前言：`worker` 拿实现前言，`explorer` 和 `advisor` 拿报告前言。
- [x] 一致性测试在代理文件的默认值偏离路由档案时失败。
- [x] 代理文件的描述文字不再要求派发时写路由行。
- [x] `python3 tests/test_subagent_start.py`、`test_zh_mirror.py`、`test_shipped_wording.py` 和一致性测试通过。

## 备注

代理文件只在会话启动时加载。改名之后，端到端检查要开新会话。

## Comments

- 2026-12-21：主代理自己做。工单 01 命中第一行：`plugin/agents/` 改为 `explorer-mainstay`（`haiku`、`medium`）、`explorer-crux`（`sonnet`、`medium`）、`worker-mainstay`（`sonnet`、`high`）、`worker-crux`（`opus`、`medium`）、`advisor-mainstay`（`opus`、`medium`）、`advisor-crux`（`opus`、`xhigh`），旧的 10 个文件和中文孪生删除。`mainstay` 文件沿用原 `medium` 版正文，`crux` 文件沿用原 `xhigh` 版正文，`advisor-crux` 的「At this effort」改为「At this tier」。子代理开始钩子按 `fable-advisor:worker-`、`explorer-`、`advisor-` 前缀认角色，新文件名照样认出，代码不改；`tests/test_subagent_start.py` 的名单改为 6 个。`tests/test_routing_defaults.py` 新增 `test_agent_files`，把 `advisor-crux` 的强度临时改成 `high` 时它失败，已还原。
- 验证：`test_routing_defaults.py` 3 项通过；`test_subagent_start.py` 4/4；`test_zh_mirror.py` 21/21；`test_shipped_wording.py` 57/57；`test_session_start.py`、`test_context_budget.py` 通过。

