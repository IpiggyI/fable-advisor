# 7.0.0 上线后使用核查与问题汇总

Status: needs-triage

日期：`2026-12-11`。统计时间窗：`2026-12-07T08:04Z`（7.0.0 发布与双端插件更新完成）至 `2026-12-11T02:03Z`（UTC 时间；已排除 WSL 侧 `2026-12-07T06:31Z` 至 `06:36Z` 发布前 3 条无会话编号的 `route_gate` 拒绝测试记录）。

关联文档：[ADR 0038](../../../docs/adr/0038-per-unit-delegation-judgment.md)、[ADR 0039](../../../docs/adr/0039-review-severity-and-mechanical-checks.md)、[ADR 0041](../../../docs/adr/0041-telemetry-and-audit.md)、[ADR 0043](../../../docs/adr/0043-posture-retirement-and-code-over-prose.md)、[delegation-card.md](../../../plugin/skills/orchestration/delegation-card.md)、[run-codex.mjs](../../../plugin/scripts/run-codex.mjs)、[audit-telemetry.py](../../../scripts/audit-telemetry.py)、[排查类请求被直接修复](../../fix/261210-stop-fixing-on-investigation-requests/problem-report.md)。

说明：本文每项陈述标明「已核实」或「推断」。「已核实」指直接读取双侧台账、会话记录、配置与源码得到的结果；模型内部判断归因一律标为「推断」。客户项目名、工具目录名与代码标识符统一用占位符代替，会话编号保留前 8 位供本机复查。

## 1. 核心发现与问题索引

7.0.0 上线前 4 天内，`SessionStart` 注入与非交互跳过工作正常，编排技能空载降为 0，宿主自带 `advisor` 工具高频生效。与此同时，核查发现四项待跟进问题：

| 序号 | 问题摘要 | 当前状态 | 对应记录 |
|---|---|---|---|
| 1 | 排查类请求在无修改指示时直接改动源码或配置 | `needs-info` | [排查类请求被直接修复](../../fix/261210-stop-fixing-on-investigation-requests/problem-report.md) |
| 2 | 判断行缺写率达 50%、判断行全为 `who=self`、后端独立模块未委派且多文件核心修改缺少第 3 层验收 | `needs-triage` | [工单 01](issues/01-judgment-line-missing-and-delegation-drift.md) |
| 3 | `run-codex.mjs` 台账解析漏计中文分组格式的 `advisor` 发现数量 | `needs-triage` | [工单 02](issues/02-codex-advisor-chinese-finding-count.md) |
| 4 | `audit-telemetry.py` 忽略 `--since` 预过滤，WSL 跨盘扫描超时 | `needs-triage` | [工单 03](issues/03-audit-telemetry-since-prefilter.md) |

## 2. 总体触发与钩子运行（已核实）

数据来源：WSL 侧与 Windows 侧的 `~/.fable-advisor/telemetry.jsonl` 及对应会话记录。

- **开场钩子触发：** `session_start` 共记录 `53` 个独立会话、`67` 次事件，`0` 次报错。
- **非交互会话跳过：** `22` 个 `entrypoint` 为 `sdk-cli` 的定时任务或非交互会话（`default` `11` 个、`.claude-b` `11` 个，均为 `startup`）全部标记 `card: skipped`，ADR 0038 决策 15 正常生效。
- **交互会话注入：** `31` 个交互会话（`cli` `30` 个、`orca` `1` 个；按配置目录分布：`.claude-b` `22` 个、`default` `6` 个、`.claude-a` `3` 个、`.claude-l` `0` 个）全部标记 `card: injected`，累计注入 `45` 次（`startup` `25` 次、`clear` `6` 次、`compact` 压缩后重注入 `14` 次）。其中 `4` 个为空会话（`fe701916`、`891fad60`、`83b6ae1f`、`6da827d5`），实际产生对话记录的活跃交互会话共 `27` 个。

## 3. 委派与各机制运行明细（已核实）

- **插件角色派发仅 `2/27` 个活跃会话（`7.4%`）：**
  - **`808ce5ed`（12 月 8 日，客户项目丙）：** 未加载 `fable-advisor:orchestration` 技能，直接按判断卡规则派发 `explorer`（验证 ADR 0038 决策 19）。前 2 次并行调用误将 `explorer-md` 与 `sonnet` 搭配写入 `mainstay` 路由行，被路由门 `route-gate` 按规则拒绝并给出合法拨盘模板；`17` 秒后模型依提示改派 `2` 个 `haiku-5-5[high]` 的 `explorer-h` 并放行通过（验证 ADR 0043 拒绝信息写明改法的设计）。
  - **`c096f052`（12 月 9 日，客户项目甲）：** 自写正确性关键代码后主动加载 `fable-advisor:orchestration` 并读取 `routing-profile.md`，通过 `run-codex.mjs` 报告模式派发跨厂商插件 `advisor`（`gpt-6.2-sol[medium]`）执行 `2` 轮第 3 层验收，并在第 2 轮于 1 小时续用窗口内复用同一 `codex` 会话。两轮均返回 `ACCEPT-WITH-REWORK`，达到两轮上限后模型停下并调用 `AskUserQuestion` 交由椰椰拍板，椰椰决定将剩余 `1` 项阻断记为已知遗留。
- **零触发项：** `worker` 派发（`codex` 与 `claude` 车道）为 `0` 次；批次调度器 `run-batch.mjs` 调用为 `0` 次；绕过插件调用内置 `Explore` 或 `general-purpose` 子代理为 `0` 次；回执门 `receipt-gate` 拦截为 `0` 次；命令行打点 `flag.py` 为 `0` 条（双侧均尚未生成 `flags.jsonl`）。
- **技能空载降为 `0`：** 全期仅 `c096f052` 加载过 `1` 次 `fable-advisor:orchestration`，加载后即完成 `2` 轮跨厂商验收。
- **宿主自带 `advisor` 高频使用：** `27` 个活跃会话里有 `16` 个调用了宿主自带 `advisor` 工具（占比 `59.3%`），累计 `33` 次（验证 ADR 0038 决策 20）。

## 4. ADR 0038 与 ADR 0039 复盘条件进度表（已核实）

ADR 0038 复盘窗口为发布后两周或 `30` 个有交付物编辑的会话（先到为准）。截至 `2026-12-11`，已有 `18` 个活跃会话产生交付物编辑（进度过半）：

| 条件编号 | 判定口径与阈值 | 当前实测值 | 状态说明 |
|---|---|---|---|
| `0038-1` | 有交付物编辑却无判断行的会话 ≥ 3 | `9/18`（`50.0%`） | **已触发：** 5 例经 `Edit` 或 `Write`（`039b9fab`、`9ae320aa`、`339b42df`、`c096f052`、`bca4f0c1`），4 例经 `Bash` 或脚本（`05970455`、`643c7943`、`f35228a9`、`68dd0f95`）；另见 [工单 01](issues/01-judgment-line-missing-and-delegation-drift.md) |
| `0038-2` | 命中后端默认却自己做、判断行未写原因 ≥ 3 | `2` 个独立模块候选未写原因（另有 `6` 个排查转改码未重判） | 独立模块候选：`339b42df`（`<独立回放工具>` 5 文件 `424` 行）与 `039b9fab`（本机工具仓库 `<清理脚本>` `138` 行）均未写跳过原因且未派 `codex worker` |
| `0038-3` | 加载编排技能却零派发 ≥ 2 | `0/1` | 达标（仅 `c096f052` 加载并实际派发 `2` 轮） |
| `0038-4` | 单文件写入不超过 34 行的 `claude` 车道 `worker` ≥ 3 | `0` | 尚无 `worker` 派发样本 |
| `0038-5` | 同一工作区并发引起验收误判 ≥ 1 | `0` | 尚无并发 `runner` 样本 |
| `0038-6` | 判断卡字符数超过 7.0.0 基线（`2,886`） | `2,886 / 3,000` | 维持基线，剩 `114` 字符余量 |
| `0038-7` | `Grok Build` 实测不执行 `SessionStart` | 台账仅见 `cli`（30）、`orca`（1）、`sdk-cli`（22） | 尚无 `Grok Build` 入口记录 |
| `0038-8` | 按账号套餐分组对比执行率 | 未传入 `--plan` 映射 | 按配置目录分布，交互会话集中在 `.claude-b`（`22/31`），`2` 个插件派发会话均在 `.claude-b` |
| `0039-1` | 两轮封顶后交由椰椰带阻断接受 ≥ 2 | `1` 例（`c096f052`） | 距阈值差 `1` 例 |
| `0039-2` | 标为 `suggestion` 的问题后续造成缺陷 ≥ 1 | `0` 条打点；台账计数受缺陷影响 | `run-codex.mjs:935` 漏计中文分组建议项，见 [工单 02](issues/02-codex-advisor-chinese-finding-count.md) |
| `0039-3` | 删减文字规则被违反且检查未拦住 ≥ 2 | `0` 条打点 | 暂无样本 |
| `0039-4` | 椰椰指出同类遗漏 ≥ 2 | `0` 例命中 | 经遗漏关键词检索 27 个活跃会话为 `0` |

**判断行结构与第 3 层验收补充观测（已核实）：** `27` 个活跃会话共写出 `17` 条 `Unit:` 行，全部为 `who=self`（`0` 条委派判断行）；在写了判断行的 `9` 个交付物编辑会话中，有 `6` 个（`229b8914`、`20335999`、`cad4f736`、`f86dc2d1`、`0ef3ab99`、`cc30b674`）只在开场排查时写过 `who=self`，转入编辑代码时未重新判断。多文件核心逻辑自改会话（如客户项目己 `31b6e8d4` 改 `4` 个`<区域实现类>`共 `122` 行、客户项目甲 `0ef3ab99` 改 `3` 个`<核心算法类>`、`f86dc2d1` 改`<公共工具类>`）均只咨询了宿主自带 `advisor`，未派跨厂商插件 `advisor` 做第 3 层验收。详见 [工单 01](issues/01-judgment-line-missing-and-delegation-drift.md)。

## 5. 工具与台账缺陷摘要（已核实）

1. **`run-codex.mjs` 漏计中文分组评审发现：** `c096f052` 两轮跨厂商评审报告分别使用 `**阻断（blocking）**` 与 `**建议（suggestion）**` 分组标题，第 1 轮有 `4` 项阻断，第 2 轮有 `1` 项阻断与 `1` 项建议，但台账两轮均记为 `blocking_count: 0`、`suggestion_count: 0`。详见 [工单 02](issues/02-codex-advisor-chinese-finding-count.md)。
2. **`audit-telemetry.py` 跨盘扫描超时：** 在 WSL 下传入 `--since 2026-12-07` 扫描双侧家目录时，运行超过 `90` 秒仍未输出主体结果（中途取消），原因是 `read_homes` 遍历并逐行解析所有历史 `.jsonl` 会话文件而未按修改时间或台账预过滤。详见 [工单 03](issues/03-audit-telemetry-since-prefilter.md)。

## Comments

### 2026-12-12 补充：`0038-2` 达到阈值

统计窗口外的会话 `4f8b3868`（`2026-12-12`，Windows 侧 `.claude-b`，`<本机调度器仓库>`）是第 3 个「命中后端默认却自己做、未写原因」的独立模块样本，与 `339b42df`、`039b9fab` 合计 `3` 个，达到 ADR 0038 复盘条件 2 的 `≥ 3`（已核实）。该会话仍在 ADR 0038 的两周复盘窗口内。本文第 4 节的数字按原窗口保留不变。个案分析与更新后的待决策方向见 [工单 01](issues/01-judgment-line-missing-and-delegation-drift.md) 的「原因分析」「待决策方向」与 Comments。

### 2026-12-12 补充：截点后全期累计增量与全局 `CLAUDE.md` 旧规则

正文第 2 至 4 节仍保留 `2026-12-11` 原窗口基线。将核查范围延至 `2026-12-12T08:04Z`（排除元分析会话 `7e5fa321`，已核实）：

- **全期累计进展：** 活跃交互会话增至 `34` 个（`39` 个注入会话减去 `5` 个无对话记录的注入会话）；交付物编辑会话达 `24` 个（距 ADR 0038 的 `30` 会话门槛差 `6` 个）；`0038-1` 升至 `11/24`（`45.8%`）；`26` 条 `Unit:` 判断行全部为 `who=self`（`26/26`）；`worker` 派发与 `run-batch.mjs` 调用仍为 `0` 次；插件角色派发会话 `3/34`（含 `4552492e` 在大范围自改后通过 `run-codex.mjs` 派发 `4` 次 `codex` 插件 `advisor`）；宿主自带 `advisor` 使用会话升至 `23/34`（`67.6%`）。
- **双侧 `8` 份全局 `CLAUDE.md` 仍停留在 6.x 规则：** 核查 WSL 与 Windows 两侧全部 `8` 个账号目录的 `CLAUDE.md` 第 127 至 131 行，均仍保留 `"Read and follow it only when one of these happens; otherwise do not load it"` 与 6.x 任务件条件，尚未按 ADR 0038 决策 18 更新。明细与默认 3 样本 `4552492e` 见 [工单 01](issues/01-judgment-line-missing-and-delegation-drift.md) 的「原因分析」「待决策方向」与 Comments。
