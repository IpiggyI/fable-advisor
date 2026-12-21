# 0002 — codex 车道去 wrapper 化 + receipt gate 选型

- **Status**: accepted（「2026-08-12 追记」的 prompt 首行已被 [ADR 0018](./0018-post-5-1-tuning.md) 决策 2 修订；「决策」第 2 点的收尾关口已被 [ADR 0050](./0050-shrink-function-surface-reminders-not-refusals.md) 决策 3 修订为收尾提醒，见「2026-12-21 追记」）
- **Date**: 2026-07-15
- **影响范围**: `scripts/run-codex.mjs`、`hooks/`、`skills/orchestration/SKILL.md`、`agents/`（codex-implementer 已删）
- **Migrated**: 2026-07-25，从 `.memory/decisions/codex-lane-dewrapper-receipt-gate.md` 迁入（见 [ADR 0004](./0004-adr-store-in-repo.md)）

## 背景

07-08 / 07-12 两次"CLI lane 静默自实现"事故收敛出 final.md 整改路线（P0 hook 收编 → P1 确定性 runner → P1.5 封 wrapper → P2 去 wrapper）。P0/P1 完成后，P1.5 的两条路线（hook-allowlist、MCP 单工具）经实测均可行，需要决定：封 wrapper 还是直接删。receipt 的强制执行点也需在 Stop hook 与显式 command 之间选型。

## 选项对比

| 方案 | 优点 | 缺点 | 风险 |
|------|------|------|------|
| P1.5 MCP 单工具封 wrapper | 能力层封死最彻底（无 Bash） | wrapper 失去自验能力，只剩转发价值；多一层成本仍在 | 等于花钱维护一个已无判断价值的层 |
| P1.5 hook-allowlist 封 wrapper | 保留 wrapper 自验（Read/Grep） | 依赖 hook 输入 `agent_type` 字段的版本稳定性 | harness 更新字段变动则护栏静默退化 |
| **P2 直接去 wrapper（选定）** | 删除重复验证层；runner receipt 已承载执行与证据；每次派工省 ~25k token 的 Sonnet 启动基线 | codex 路径的可发现性依赖 orchestration skill 被加载（agent 列表里不再有 codex 项） | 未加载 doctrine 的会话不知道 codex 车道存在 |

## 决策

**选择**: 直接 P2 去 wrapper（architect → run-codex.mjs → Codex → architect），receipt 绑定 Stop hook（`hooks/receipt-gate.py`），用户明确"暂时不打算改成 MCP"。

**核心理由**:

1. MCP 封死后 wrapper 唯一剩余职责（自验）也消失，逻辑上已等价于去 wrapper——不如直接删，省掉每次派工的 wrapper 启动成本。
2. receipt gate 实测可机制化拦截"声称完成"（Stop hook `exit 2`，含无头模式），补上"主模型根本不路由给 Codex"这第三类威胁。
3. fail 方向分层：spawn 护栏（PreToolUse）fail closed 是主防线；receipt gate fail open 是棘轮——python 缺失时拦所有 Stop 的代价大于收益。

## 实施代价

- 删除 `agents/codex-implementer.md`；SKILL.md/README 全面改写为 runner 叙事；版本 3.2.0（commit `b114e78`）。
- 工作流约定新增：spec 排入 `.fable-advisor/pending/<slug>.json`，runner complete 后自清；放弃任务须手动删 pending 并向用户披露。
- 消费仓库需把 `.fable-advisor/` 加 `.gitignore`（receipt 内嵌命令输出）。

## 复盘条件

- 真实使用中发现"codex 路径不可发现"（doctrine 未加载导致 codex 长期闲置）→ 补显式 command 入口（如 `/codex-task`），claude-004 已论证该形态。
- harness 修复 named-teammate 白名单绕过，或 hook 输入字段变动 → 重新评估防线冗余度。
- grok 车道若也出现顶替事故 → 同法做 run-grok runner（当前 grok 仍是 wrapper agent + 无名 spawn 护栏）。

## 备注

- 依据实测：四项待验证项记录见 `.memory/tasks/2026-07/07-15-guardrail-mechanization/investigation.md`（本机保留，未入库）（Claude Code 2.1.210，环境假设注明在档）。
- 讨论归档：`.agent-discuss/codex-implementer-architecture/final.md`。
- commits: `fb30ac8`（P0+P1）、`b114e78`（P2）。

## 后续澄清（2026-07-25）

receipt gate 与 PreToolUse spawn 护栏针对的是**两类不同威胁**，容易记混：

- **spawn 护栏**（`hooks/block-named-cli-lane.py`，fail closed）针对 07-08 / 07-12 事故里的 **wrapper 子代理静默自实现**。wrapper 已随本 ADR 删除。
- **receipt gate**（`hooks/receipt-gate.py`，fail open）针对**主会话自己**——排了 spec 却不跑、或把非-complete receipt 当完成。去 wrapper 之后它是唯一还在盯主会话的机制。

"现在是主会话直派 Codex lane" 不是 gate 过时的理由，恰恰是它的适用场景。

## 追记（2026-08-12）— Windows spawn 修复与会话标题

- Windows 下两处 `spawn("codex", …)` 无 shell 恒失败：PATH 里只有 npm shim（无 `codex.exe`），直接 spawn 得 ENOENT；显式 spawn `.cmd` 被 Node 20.12+（CVE-2024-27980）拒为 EINVAL。修复：仅 win32 下 `codexIsAvailable()` 与 `executeCodex()` 带 `shell: true`，参数经 `quoteForShell` 手工加引号（`shell:true` 在 Windows 上原样拼接、不做转义）。`killProcessTree` 的 `taskkill /T` 分支不变，恰好收掉 cmd.exe 整树。2026-08-09 已在 Windows 端到端实测（见 `docs/handoff-fable-advisor-codex-windows-2026-08-09.md`）。
- `codex resume` 列表以会话首条用户消息为显示名；runner 的 prompt 以 `# Objective` 开头，lane 会话名因此不可辨。`renderPrompt` 现于首行加 `[fable-advisor] <spec slug>`（slug 取 spec 文件名去 `.json`；`codex exec` 0.147 无命名 flag，prompt 首行是唯一可控点）。`run-grok.mjs` 同步同款标题行（镜像维护，ADR 0009）。
- 补充实测（2026-08-12，codex 0.147）：`codex exec --json` 不再向 `~/.codex/sessions/` 落盘 rollout（未传 `--ephemeral` 亦然），lane 会话因此不进 `codex resume` 列表；标题行对仍落盘的 codex 版本/调用形态生效，e2e 以假 codex 捕获 stdin 验证 prompt 首行。
- 版本 3.8.0（同批含 grok 目录预检降级，见 ADR 0009 追记）。

## 2026-12-21 追记：收尾关口改为收尾提醒

[ADR 0050](./0050-shrink-function-surface-reminders-not-refusals.md) 修订「决策」第 2 点，随 7.4.0 发布：钩子改名为 `receipt-reminder.py`。发现没有完整回执、也没有运行器在跑的待验收规格时，它向主代理输出一次提醒（收尾事件的 `additionalContext`），不再以退出码 2 拦截收尾；同一份规格的同一种状态在一个会话里只提醒一次（ADR 0050 决策 3、4）。缺少 python 时放行的方向不变。
