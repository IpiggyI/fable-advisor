# 7.1.0 之后的五项改动：盲双轨合并稿

Status: resolved

日期：`2026-12-12`。两侧来源：[claude-draft.md](claude-draft.md)（先写成）、[gemini-plan.md](gemini-plan.md)（后读）。基线：`main` 的 `fed33f0`（7.1.0 已提交，行号与字符数按此核对）。

## 合并时补做的核验

- WSL 会话记录中工具调用里的路由行：`rescue` 2 次，都是 `user-declaration`；`basis=failure` 0 次。Gemini 的同类统计（350 次记录、`failure` 0 次）方向一致，计数口径略有不同。
- `scenes/review.md:19` 有 Round 2 条款，含「Do not report low-risk items」。
- `tests/test_telemetry.py:80-102` 保存的 GPT 审查原文全部标为 `blocking`，触发条件包括非 UTF-8 差异、UNC 混合斜杠路径、两个进程同时恢复旧锁。
- `tests/test_shipped_wording.py` 的 `table_cells` 按表头 `Family` 识别段位表并校验中间列的型号锚点。

## 一致

1. 档位改为两档：`mainstay` 与 `crux`，删除 `rescue`；`crux` 失败后交给椰椰；原 `rescue` 的 `xhigh` 拨盘并入 `crux`，作为非默认强度。
2. 删除路由档案的价格行、速度行、"a lower price"，以及 `SKILL.md:99` 的 "(price counts)"。
3. 代码改动面：`route-gate.py` 的 `HEADER`、`TIERS`、`BASIS` 与第 551 行提示；`routing-profile.mjs`；`run-codex.mjs` 的 `tier` 白名单；`delegation-card.md` 的「At crux or rescue」；`lanes-other-hosts.md`；相关测试。
4. 审查纪律四条都落地：修之前一句话说明真实用户后果与频率；罕见配置降级，只列不修；审查者的标签不算数，主代理重新定级；同一处连续两轮被标记就停止打补丁。现有「两轮封顶」保留。
5. advisor 答复格式（`scenes/review.md`、`lane-preamble-report.md`、`advisor-*.md`）要求每条发现写出真实用户后果和触发前提是否常见。
6. 工作树：P0-1、P0-2 采纳；P1-3 选 A。注意依赖：`SKILL.md:145` 的路径范围验收只覆盖共享目录；单独一个 runner 时，`runners.md:11` 仍要求干净工作区。所以「脏主工作区里的单一写入者不建树」必须改 `runners.md:11`。此时回执的 `no_diff` 失效，安全靠 Tier 1 的路径范围 `git diff` 与 `git status --porcelain -- <Files>`（`SKILL.md:167`）。见「分歧」5。
7. 顺序：先删（档位、档案），再加（审查、工作树），因为 `SKILL.md` 只余 3 字符。

## 采纳

1. 删除 R3 与 R2 的「不低于失败型号」下限，段位表缩成「家族 | 专长」。理由：两档之后只剩一次升档，R3 没有可计数的对象；只要 `crux` 格的拨盘与 `mainstay` 格不重叠，且同一型号在 `crux` 的强度高于它在 `mainstay` 的强度，表本身就保证「不降级、同型号必须提高强度」。补充（Claude）：这个不重叠条件写进 `tests/test_routing_profile_parity.py` 做机械检查，不写成散文。`test_shipped_wording.py` 的段位表校验随之调整。
2. `explorer` 的 `crux` 格保留 `opus-5-5` 作第二候选：`sonnet-5-5[medium*, high] › opus-5-5[high*, xhigh]`。
3. 固定槽位复用前清场：确认上轮改动已合入、没有未合入文件，再复位到新基线。补充（Claude）：同一任务内复位复用，不删除重建，保留构建缓存；任务结束再删除槽位。

## 排除

1. Gemini 风险 5（7.1.0 未完结导致基线漂移）：7.1.0 已在 `fed33f0` 提交；`plugin/`、`tests/`、`scripts/`、`README.md`、`CONTEXT.md` 在工作区没有未提交改动，本稿的行号与字符数按该提交核对。工单 01 动工前仍要重测一次。
2. Gemini 风险 6（astra 拒答安全审计提示词）：只有外部记录，本机没有复现，本方案没有任何一项依赖它。
3. Gemini 三档方案的停止条件有一处要补字：「`medium` 按修复代价决定修或说明」与「没有高于 `low` 的新问题才停止」同时成立时，主代理决定不修的 `medium` 会让循环继续。补一句定义即可消解：前几轮已定级的发现不算新问题。`scenes/review.md:19` 已有同类条款（作者标为不改并给出理由的项关闭，不再提出）。

## 分歧

0. **Gemini 报告里的「椰椰定案」。** 椰椰确认：是本人在 Gemini 会话中定的，要求 Claude 说明不同意见的理由再评估。
1. **版本号。** 已定 7.2.0。Claude 撤回 8.0.0：`docs/agents/plugin-release.md:14`（ADR 0030 决策 10）规定不兼容的 runner 字段与规则改动用次版本，主版本只用于破坏性改动且须椰椰确认。ADR 0021 决策 12 的先例已被这条规则取代。
2. **优先级分几级。** 已定三级。Claude 撤回两级：椰椰的规则有三种处理结果（默认修、酌情修、只列不修），两级标签表达不了「不要修」；罕见问题标为 `suggestion` 后仍可能被当作新单元修掉。代价是改 `runner-common.mjs` 的解析、遥测字段、`audit-telemetry.py` 的新旧兼容和测试。停止条件按「排除」第 3 条补定义。
2a. **降级规则的红线范围。** Gemini 提出无论触发条件多罕见都不降级的红线：越权或认证绕过、跨用户数据或凭据泄漏、不可恢复的数据丢失、未经批准的不可逆外部写入、计费错误、违反契约验收标准或保留约束、契约要求的验证缺失、发布失败。椰椰的第 2 条原本没有例外，加不加例外由椰椰决定。验算：`tests/test_telemetry.py` 的样本里约 22 条 `blocking` 发现，按 Gemini 原版红线约 18 到 20 条仍保持最高级（Claude 人工判断，不是程序统计），因为 GPT 习惯把发现挂到契约条目或「测试没覆盖」上。Claude 倾向：只有不可逆伤害（安全、凭据、数据丢失、计费、不可逆外部写入）无条件保留；「违反验收标准」「缺少验证」「崩溃」「发布失败」也要过频率检验，常见使用下触发才保持最高级。契约明文点名的场景按常见处理，所以契约要求支持的罕见配置不会被降级。**待椰椰评估。**
3. **`crux` 内 `xhigh` 的约束。** 不约束；散文约束；路由门硬校验（拨盘含 `xhigh` 时依据只能是 `failure` 或 `user-declaration`）。Claude 倾向路由门硬校验，符合 ADR 0044「能用代码守的规则不写散文」。
4. **档案的「Declared assumptions」节。** 已定：删除，迁入 ADR 与 `CONTEXT.md`。
5. **脏主工作区里的单一写入者。** 已定：本批做基线差分，删除「单独执行者必须从干净工作区开始」的前提（`runners.md:11`）。核查结论：这条前提只服务于变更检测。`run-codex.mjs` 不提交、不暂存、不切分支，干净工作区只影响三处：实现模式的 `no_diff`（脏工作区下空跑也显得有改动）、回执的 `changed_files`（混入开始前已有的改动）、报告模式的 `unexpected_diff`（脏工作区下跳过，`run-codex.mjs:787` 的 shortcut）。基线差分记录开始时每个未提交文件的状态与内容哈希，结束时只计变化的文件，三处都恢复可信，`:787` 的 shortcut 可以删除。没有可复用的现成函数：`run-agy.mjs` 按工具事件检测写入，不做快照。实现要点：未跟踪目录要逐文件列出（`--untracked-files=all`）；运行期间主代理写入的文件会被算作车道改动，所以共享目录第四个条件（报告模式运行期间没有其他写入者）保留。
6. **第 4 条与决策门「同一问题失败两次」的关系。** 现行规则此时派插件 `advisor`（`--scene check`）。再派一个 GPT advisor 可能重复保守循环。Claude 倾向：审查标记引起的「同处两次」不再派 advisor，主代理直接选删除或一次性简化，改变椰椰批准过的行为时才问椰椰；决策门这一项只管实现失败（如同一测试修两次仍失败）。Gemini 报告没有涉及这个冲突。


## 分派表（待分歧定案后确认）

已作废：其中「账本三级解析」「基线差分」两个单元已被 ADR 0046 决策 8、14 否决。实施分工以 [spec.md](spec.md)「分工表」为准。

```
Unit: ADR 0046、CONTEXT.md、AGENTS.md（第 31 行「三档」）、协调件 who=self basis=协调件
Unit: 两档路由代码（route-gate.py、routing-profile.mjs、run-codex.mjs 及测试） who=worker basis=后端模块，接口固定 dial=gpt-6.3-astra[medium]
Unit: 路由档案与中文孪生 who=worker basis=AGENTS.md 规定档案经普通 worker dial=sonnet-5-5[high]
Unit: 运行时散文（SKILL.md、delegation-card.md、lanes-*.md、runners.md、scenes/review.md、lane-preamble-report.md、advisor-*.md）与中文孪生 who=self basis=新规则没有落盘参照，ADR 0040 决策 2
Unit: 账本三级解析（runner-common.mjs、audit-telemetry.py 及测试，含解析缺陷排查） who=worker basis=后端模块 dial=gpt-6.3-astra[medium]
Unit: 基线差分（runner-common.mjs collectChangedFiles、run-codex.mjs no_diff 与报告模式检测及测试） who=worker basis=后端模块，接口固定 dial=gpt-6.3-astra[medium]
Unit: 运行时散文验收 who=advisor basis=关键行为规则自写，Tier 3 跨厂商 dial=gpt-6.3-astra[medium]
Unit: 版本说明书 who=worker basis=多源合成长文，ADR 0040 dial=opus-5-5[high]（same-model 路由）
```

## 待查缺陷（不需要椰椰决定）

账本解析：5 次裁决为 `ACCEPT-WITH-REWORK` 但阻断数与建议数都是 0，另有多次裁决词解析为 `None`。原因尚未查明，并入审查工单排查。

## Comments

- 2026-12-13 状态行原有说明移到此处：（分歧全部定案，记入 [ADR 0046](../../../docs/adr/0046-two-tiers-review-triage-worktree-slots.md)：2a 选窄红线；3、6 按 Claude 的倾向；随后按 `gemini-review-adr-0046.md` 精简，分歧 3 改为不设硬校验，分歧 5 改为本版不做基线差分）
