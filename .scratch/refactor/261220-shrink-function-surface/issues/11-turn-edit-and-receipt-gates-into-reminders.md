# 11 — 判断行提醒与收尾提醒

Status: resolved

Blocked by: 03, 05

依据：[规格](../spec.md)实现决定第 2、4、5、7、39 条；自检报告第十二节；椰椰 2026-12-21 的两项选择（「写交付物时提醒一次」「每份规格提醒一次」）。

## 要做什么

把编辑关口和收尾关口从拒绝改成提醒。改完之后，插件的钩子不拒绝任何工具调用，也不拦收尾。

### 判断行提醒

- `edit-gate.py` 改名为 `judgment-reminder.py`，`test_edit_gate.py` 改名为 `test_judgment_reminder.py`。
- 钩子清单里，`Edit|Write|MultiEdit|NotebookEdit` 的条目从 `PreToolUse` 移到 `PostToolUse`。清单不再有 `PreToolUse` 一节。
- 钩子从会话记录末尾往回找本会话主线程最近一条判断行，解析规则不变。
- 最近一条判断行是 `who=self` 时输出提醒甲；本会话还没有判断行时输出提醒乙。其他 `who` 取值不输出。
- 不提醒的范围不变：子代理的写入、SDK 入口的会话、协调路径、启动目录之外的路径。
- 删除只读关键词规则、问答之后必须重判的规则、获批方案的识别，以及只为它们服务的代码。
- 输出只有 `hookSpecificOutput.hookEventName` 和 `hookSpecificOutput.additionalContext` 两个字段。钩子出错时输出空对象，退出码总是 0。

提醒甲的文字：

```text
fable-advisor judgment reminder: this unit is marked who=self and you are editing a deliverable yourself. If a delegation default or a user declaration gives this unit to a role, dispatch it. If the unit is yours, carry on; when you skip a default that applies, say why in one sentence. This reminder appears once for each judgment line.
```

提醒乙的文字：

```text
fable-advisor judgment reminder: you are editing a deliverable and this session has no judgment line. The delegation card asks for one line at the start of each work unit that names who does it and why. If a delegation default or a user declaration gives this unit to a role, dispatch it. If the unit is yours, carry on. This reminder appears once in this session.
```

### 收尾提醒

- `receipt-gate.py` 改名为 `receipt-reminder.py`，`test_receipt_gate.py` 改名为 `test_receipt_reminder.py`。钩子清单里的命令和状态文字随之改写。
- 判断条件、目录收集和运行中标记的处理都不变。
- 发现没有完整回执、也没有运行器在跑的待验收规格时，输出 `hookSpecificOutput.additionalContext`，事件名是 `Stop`。钩子不再写标准错误，不再以退出码 2 结束。
- `stop_hook_active` 为真时照旧输出空对象。

提醒的文字由三部分拼成，括号里的部分按规格的状态填写：

```text
fable-advisor receipt reminder: pending spec(s) without a complete receipt and with no runner in flight: <规格与状态的清单>. <每份规格的做法，沿用现有的四种：运行器命令、冷却中、账号受限、需要登录> If the work was re-routed or abandoned, delete the pending spec file and tell the user. If this session did not queue a listed spec, leave it as it is and tell the user. This reminder appears once for each spec in this session.
```

### 提醒标记

- 标记目录是用户主目录下的 `.fable-advisor/reminded/`。
- 文件名由三段组成：钩子输入的会话编号、提醒种类（`judgment` 或 `receipt`）、提醒对象的摘要。判断行提醒的对象是判断行所在记录的编号加该行文字；没有判断行时用固定值。收尾提醒的对象是规格的摘要加状态（没有回执，或回执的类别）。
- 钩子先以独占方式创建标记，创建成功才输出提醒。标记已经存在时不输出。标记写不进去或钩子输入里没有会话编号时不输出，并在标准错误里说明原因。
- 会话开始钩子清理 30 天前的标记。

### 文字

钩子清单的描述、两个钩子脚本的文档字符串按新行为改写。技能正文和判断卡里的句子由工单 08 改写。

## 验收标准

- [x] 两个钩子在任何输入下都不输出 `permissionDecision` 和 `decision`，退出码都是 0。测试对两类输入各断言一次：满足提醒条件的输入，和格式损坏的输入。
- [x] 钩子清单没有 `PreToolUse` 一节；清单的测试在加回任意一个工具调用前的条目时失败。
- [x] 判断行是 `who=self` 时，第一次写交付物输出提醒甲；同一行判断行之下第二次写入不输出；新写一行 `who=self` 之后再输出一次。
- [x] 本会话没有判断行时，第一次写交付物输出提醒乙；之后的写入不输出。
- [x] 判断行是 `who=worker` 时写交付物不输出；写协调路径不输出；子代理的写入不输出。
- [x] 有遗留规格时，第一次收尾输出收尾提醒，文字里有「If this session did not queue a listed spec」一句；同一份规格同一种状态第二次收尾不输出；状态变了之后再输出一次。
- [x] 有运行器在跑的规格不提醒；`stop_hook_active` 为真时输出空对象。
- [x] 标记目录不可写时两个钩子都不输出提醒，标准错误里有原因。
- [x] 会话开始钩子删除 30 天前的标记，保留更新的标记。
- [x] 测试把用户主目录指到临时目录，不在真实的主目录下留文件。
- [x] `python3 tests/test_judgment_reminder.py`、`test_receipt_reminder.py`、`test_hook_launcher.py`、`test_session_start.py`、`test_shipped_wording.py` 通过。

## 备注

- 两个提醒依赖宿主把 `additionalContext` 送到主代理面前。依据是 2026-12-21 读到的官方钩子文档：写入之后的事件把它放在工具结果旁边；收尾事件把它放在这一轮末尾，并让对话继续一轮。两侧已安装的宿主版本没有实测。规格「Batch checks」第 3 条用一次端到端运行核实。
- 宿主不送达时，停下来告诉椰椰，不改用拒绝。
- 端到端运行时记下两种提醒在会话记录里留下的形式，交给工单 10 写进复盘提示词。

## Comments

- 2026-12-21：codex 车道 `gpt-6.3-astra[medium]` 续用工单 03 的会话完成，回执 `complete`，8 条验证全部通过。同一张契约还做了工单 05 的钩子部分：收尾提醒的运行器名单去掉 `run-batch.mjs`，会话开始钩子不再清理批次文件。第 1 层验收读了 `judgment-reminder.py`、`receipt-reminder.py` 与旧版的差异和 `session-start.py` 的差异：两个钩子只输出 `hookSpecificOutput.additionalContext` 或空对象；标记以独占方式创建，目录写不进去时整体放行并写标准错误；`stop_hook_active` 照旧输出空对象。宿主是否把提醒送到主代理面前，由规格「Batch checks」第 3 条核实。
- 已知行为：一条助手消息的同一个文字块里有多行判断行时，钩子取块里的最后一行（`judgment-reminder.py` 的 `judgments` 从块尾往前读），与 7.3.0 编辑关口的解析一致。
