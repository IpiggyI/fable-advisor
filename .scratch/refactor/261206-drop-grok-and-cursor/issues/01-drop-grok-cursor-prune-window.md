# 01 — 移除 grok 车道与 Cursor、清理 `.fable-advisor/` 过期文件、codex 续用窗口 1 小时（并入 7.0.0）

Status: resolved

决策：[ADR 0042](../../../../docs/adr/0042-drop-grok-cursor-prune-codex-window.md)。发布流程见 `docs/agents/plugin-release.md`；版本说明书与发布步骤归 [posture-review-6-x 工单 07](../../../audit/261205-review-6-x-postures/issues/07-release-7-0-0.md)。

## 椰椰的要求（2026-12-06，原话）

1. 目前我已经没有在使用grok车道和cursor了……我准备将它们从正式安装的插件中移除出去，可以继续留在仓库或者仓库中也删掉。
2. 目前不会及时回收插件产生的文件，在`.fable-advisor/`目录下会持续有文件堆积，需要有清理逻辑
3. 延长GPT车道缓存时长为1h

## 验收标准

1. `plugin/**`、`docs/zh/**`、两个清单文件里没有 grok 车道、grok runner、Cursor 宿主或 Cursor 表的内容；`README.md` 只在升级说明里提到它们。
2. 路由档案只有 Claude Code 表；两个解析器只读这张表；codex 车道续用窗口是 1 小时；声明日期是 2026-12-06。
3. 批次清单的 `runner` 只接受 `codex`，其他取值判为 `batch_invalid`。
4. SessionStart 钩子按 ADR 0042 决策 5 清理；清理失败不影响判断卡注入。
5. 全量测试通过；`python3 tests/test_zh_mirror.py` 与 `python3 tests/test_shipped_wording.py` 通过；`plugin/**/*.md` 与 `docs/zh/**/*.md` 没有指向已删文件的链接。

## 单元与执行者

| 单元 | 执行者 | 文件 |
|---|---|---|
| 清理逻辑 | codex 车道 `worker`，`gpt-6.2-sol[medium]`，独立 worktree | `plugin/hooks/session-start.py`、`plugin/hooks/hooks.json`、`tests/test_session_start.py` |
| 测试去掉 grok 与 Cursor | codex 车道 `worker`，`gpt-6.2-sol[medium]`，主工作目录 | `tests/test_runner_contract.py`、`tests/test_runner_lifecycle.py`、`tests/test_runner_lifecycle_windows.cjs`、`tests/test_batch_scheduler.py`、`tests/test_route_gate.py`、`tests/test_routing_profile_parity.py`、`tests/test_receipt_gate.py` |
| 其余删除与修改 | 主代理 | 见 ADR 0042「影响范围」 |

## 留给椰椰

- 用户家目录里的 Cursor 活体由椰椰手动删除（WSL 与 Windows 两侧）：`~/.cursor/rules/fable-lane-pin.mdc`、`~/.cursor/hooks/fable-lane-family-gate.py`，以及 `~/.cursor/hooks.json` 里的对应条目。
- 本仓 `.fable-advisor/tmp/` 与 `.fable-advisor/stray-acceptance/` 是以前的会话手工写入的，清理逻辑不碰它们；是否删除由椰椰决定。
- 版本说明书 `docs/manuals/7.0.0.html` 第一、二部分要补写本工单的内容，执行者按工单 09 规则 A4。
- 工单 09（另一会话）的 Files 里有 `plugin/scripts/run-grok.mjs`，事件表的 `runner_receipt` 写入方也列了它；该文件已删除，工单 09 要相应修改。工单 09 还会改 `session-start.py`、`receipt-gate.py`、`run-batch.mjs`、`README.md`、`runners.md`，要基于本工单改过的版本。

## Batch checks

- 全量测试（`tests/` 下全部 `.py`，以及 `node tests/test_runner_lifecycle_windows.cjs`、`node tests/test_batch_lifecycle_windows.cjs`）：主代理执行，两个车道单元验收之后运行一次。结果：2026-12-06 passed。10 个 `.py` 全部退出 0，输出里没有 FAIL；两个 `.cjs` 在 WSL 上按设计跳过（需要 Windows 版 Node），Windows 侧未运行。

## Comments

- 2026-12-06 主代理：三个单元完成，随后经椰椰授权提交（未推送）。
  - 清理逻辑：codex 车道收据 `complete`（会话 `01a24be5-22da-7932-81ed-f625edcea331`），`test_session_start.py` 12/12、`test_receipt_gate.py` 12/12。主代理读过 `session-start.py` 的 diff，七条标准逐条对上，然后合入主工作目录。
  - 测试改造：codex 车道收据 `complete`（会话 `01a24be8-d53c-71c1-9cfd-3e31d7072ccd`），七项检查都退出 0。`test_runner_contract.py` 的 diff 很大，原因是去掉双 runner 循环后循环体减少了一级缩进；忽略空白后是 128 行新增、342 行删除。用例从 25 个减到 24 个，删掉的是 `grok effort`。主代理抽查了两个新用例：`batch_invalid` 用例放了一个 `run-grok.mjs` 桩，路由用例断言 Claude Code 格以外的拨盘被拒绝。
  - 其余：`test_zh_mirror.py` 与 `test_shipped_wording.py` 通过；`plugin/**`、`docs/zh/**` 与几份协调件没有断链。
  - 状态 `ready-for-human`：推送随 7.0.0 发布，由工单 07 处理；「留给椰椰」各项等椰椰处理。
  - 第 3 层判断：主代理自写的改动不另做第 3 层验收。理由：解析器与调度器的改动由跨厂商车道写的测试覆盖，包括 Claude Code 格以外的拨盘被拒绝、`grok` 判为 `batch_invalid`；散文改动以删除为主，靠 grep、链接检查和孪生检查核对。说明书定稿后的第 3 层验收归工单 07。
- 2026-12-13 文档整理清账：状态由 `ready-for-human` 改为 `resolved`。椰椰 2026-12-13 按建议定案，依据见 `.scratch/refactor/261213-reorganize-process-docs/issues/01-converge-statuses.md` D 组第 3 项。两侧家目录 Cursor 文件的手动删除是可选步骤，见 README 升级说明。
