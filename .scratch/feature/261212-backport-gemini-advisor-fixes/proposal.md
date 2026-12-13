# 来自 `gemini-advisor` 自查的可反哺项提案

Status: needs-triage

日期：`2026-12-12`。来源：对 `gemini-advisor 1.0.0` 对照 `fable-advisor` 7.1.0/7.2.0 规划文档做交叉自查后的核实结果；以下条目均已对照 `fable-advisor` 当前工作区源码（基线 `fed33f0`）逐行核验，不改动任何已交付代码，供后续排期分拣。

关联文档：[ADR 0003](../../../docs/adr/0003-codex-lane-param-policy.md)、[ADR 0034](../../../docs/adr/0034-lane-session-title-marker.md)、[ADR 0044](../../../docs/adr/0044-code-over-prose-round-two.md)、[ADR 0046](../../../docs/adr/0046-two-tiers-review-triage-worktree-slots.md)。

## 一、建议优先纳入的减法与修复

### 1. 移除 `run-codex.mjs` 硬编码模型白名单与多代兼容表（解耦模型换代）

- **现状（已核实）：** `plugin/scripts/run-codex.mjs` 第 19–47 行与第 162–163 行硬编码维护着 `DEFAULT_EFFORTS`（6 个模型）、`ROUTE_MODELS`（5 条旧代映射）与 `VALID_MODELS` 拦截；`plugin/scripts/dispatch.mjs` 第 300 行又按 `routing-profile.md` 校验路由。
- **问题：** 每次 OpenAI 发布新模型（例如从 `gpt-6.2-*` 升至 `gpt-6.3-astra`，或后续推出 `gpt-6.3-sol`），在修改代码、更新档案并重装双端插件前，连用户当面点名的真实模型都会被门禁拦成 `spec_invalid`。而模型是否存在由 Codex 服务端本身裁定，静态白名单维护摩擦远高于防拼写错误的低频收益。
- **建议改法：** 删除硬编码的 `VALID_MODELS`、`ROUTE_MODELS` 与多代 `DEFAULT_EFFORTS` 表。省略 `model` / `effort` 时仍按 `routing-profile.md` 取默认拨盘；显式传入档案外的新型号或强度时，仅校验基本非空标识符格式并要求合法依据（如 `user-declaration` 或对应档位依据），随后直接透传给 `codex` CLI，由服务端决定是否支持。

### 2. 解耦车道会话标题与待处理文件名、为 `dispatch.mjs` 补可读标题并放宽 `validateTitle`

- **现状（已核实）：**
  - `plugin/scripts/dispatch.mjs` 第 17–21 行不含 `--title` 选项；省略 `--slug` 时第 246 行默认生成 `${scene.scene}-${Date.now()}`（如 `review-1765548000000`）。
  - `plugin/scripts/run-codex.mjs` 第 749 行与 `plugin/scripts/run-agy.mjs` 第 141 行在 `spec.title` 省略时直接将 `[车道] ${slug}` 写入提示词首行，导致经 `dispatch.mjs` 派发且未手填 `--slug` 的会话在列表里呈现纯时间戳。
  - `plugin/scripts/runner-common.mjs` 第 51–64 行的 `validateTitle` 禁止数字与任何标点符号，传入正常短语（如含版本号、工单号或连字符）即判 `spec_invalid` 拒跑。
- **建议改法：**
  1. 待处理文件名继续保留 `slug`（带时间戳防冲突），不再充当会话显示标题的默认兜底；
  2. 为 `dispatch.mjs` 增加 `--title` 选项，并将 `validateTitle` 放宽为仅检查非空单行与合理长度上限；
  3. 省略 `title` 时，由运行器自动从 `spec.objective` 提取首行简短可读短语（保留中英文，截断至约 24–36 字符）拼入 `[车道] <可读短语>`。

### 3. 删去 `run-codex.mjs` 无效的临时提示词文件写盘再读盘往返

- **现状（已核实）：** `plugin/scripts/run-codex.mjs` 第 642 行与第 746–770 行先调用 `writePromptFile(prompt)` 把内存中的提示词写入系统临时文件，紧接着第 751 行立刻 `readFile(promptPath)` 读回内存 `Buffer` 喂给 `child.stdin`，`finally` 再调用 `removePromptFile` 删除。
- **问题：** `promptPath` 从未传给 `codex` 子进程，白白增加跨平台临时文件 I/O、权限与清理失败路径。
- **建议改法：** 直接将 `Buffer.from(prompt, "utf8")` 传给 `executeCodex`，删除 `writePromptFile` 与 `removePromptFile`。

### 4. 修复 `run-codex.mjs` 规格校验失败时台账错记 `mode`

- **现状（已核实）：** `plugin/scripts/run-codex.mjs` 第 472 行 `initialState` 将 `mode` 默认设为 `"implement"`。若报告模式（`mode: "report"`）规格在 `normalizeSpec` 中失败，回执与台账会错记为 `mode: "implement"`。
- **建议改法：** 在 `loadSpec` 解析 JSON 后、`normalizeSpec` 校验前，若原始字段 `value.mode` 为 `"implement"` 或 `"report"` 即先写入 `state.mode`。

## 二、按需可选的小能力（不预先堆叠，有真实需求再立项）

1. **`--images` 图片附件透传：** `gemini-advisor` 的 `run-codex.mjs` 与 `dispatch.mjs` 已支持校验本地图片常规文件并透传 `--image=<abs_path>` 给 `codex exec` / `resume`；如后续在 `fable-advisor` 中频繁需要让 GPT 复核前端截图或报错截图，可按需移植。
2. **只读环境体检脚本（`doctor`）：** 参考 `gemini-advisor` 的 `advisor_doctor` 只读检查 `node` / `codex` / `git` / Python、路由档案解析与冷却态（绝不执行 `codex exec` 探测，绝不打印环境变量值），仅在跨机排障高频出现时考虑引入。

## 三、仓外联动备注（不属本仓代码）

- **`cc-usage` 的 Antigravity 子代理显示名：** `cc-usage` 中 `src/collector/agy.ts` 第 284 行当前读取 `.system_generated/subagents/<child>.json` 时仅取 `subagentDescriptor.typeName`（常为泛化值 `research`），漏读同对象内的 `subagentDescriptor.role`。改该行为优先取 `role` 后，Antigravity 原生子代理在复盘视图里的可读性问题即可根治，无需在插件内叠钩子或 HTTP 回调。

## Comments

- `2026-12-12`：由 `gemini-advisor` 会话整理并写入，状态为 `needs-triage`。建议在 7.2.0 落地后再评估是否合并进入后续小版本（例如 7.2.1 或 7.3.0），避免干扰 7.2.0 既有基线。
- `2026-12-12` 主代理分拣（`fable-advisor` 会话，基线 `314b385`，逐项对照当前源码核实；正文未改）：
  - 一.1 移除型号白名单并透传：现状属实（`run-codex.mjs:20-46`、`:162-163`）。不建议采纳。删掉 `VALID_MODELS` 后，档案外的型号仍会在 `run-codex.mjs:696-697` 的 `validateRoute` 格子校验与路由门被拒，所以透传要改路由检查的语义（`routing-profile.mjs`、`route-gate.py` 及其测试），并与 `SKILL.md`「A declared family or model only filters candidates」、`AGENTS.md`「A changed cell is a minor version」冲突。它推翻 ADR 0003 决策表的「model 白名单 ①」（「白名单+逃生舱」当时以 YAGNI 不采纳）与 ADR 0037 的旧型号代读；也与 `simplify-7-2` spec「不做清单」第 18 项冲突。属于决策类型门（推翻既定方案、改公共接口）；若椰椰要做，需另立 ADR 并先做 advisor 咨询，建议排到 7.3.0 再议。
  - 一.2 会话标题：现状属实（`dispatch.mjs` 无 `--title`；`:246` 默认 slug 为 `<scene>-<时间戳>`；`run-codex.mjs:749`、`run-agy.mjs:141` 缺 `title` 时用 slug；`runner-common.mjs:51-64` 禁数字与标点）。拆成三部分：
    - (a) `dispatch.mjs` 增加 `--title`，用现行 `validateTitle` 校验：兼容现有规则，能解决会话名是时间戳的问题。建议采纳。
    - (b) 放宽 `validateTitle`：推翻 ADR 0034 决策 4。那一条是因为实际出现过带票号、冒号细节的会话名才定的，`runners.md`「title」条目随包发布。不建议采纳。
    - (c) 从 `objective` 自动截取标题：与 `runners.md`「The user is its reader: one noun phrase in the user's language」冲突，因为 objective 是英文契约文字；概括标题属于判断，交给写 `--title` 的主代理。不建议采纳。
  - 一.3 删除临时提示词文件往返：现状属实（`run-codex.mjs:642-654`、`:746-772`）。`executeCodex(spec, cwd, promptContents)`（`:324`）只把内容写入 stdin，`promptPath` 不传给子进程；`writePromptFile` 自 runner 初版 `fb30ac8` 起就有，没有 ADR 说明理由；没有测试引用该文件。`run-agy.mjs:149` 的提示词文件另有原因（ADR 0045 决策中的长提示词与 Windows `.cmd` 截断防线），不在此项内。建议采纳。
  - 一.4 规格校验失败时 `mode` 错记：现状属实（`run-codex.mjs:472` 初值 `implement`，`:670` 才写入 `spec.mode`，`loadSpec` 在 `:626-628` 只提前记了 `role`、`tier`、`basis`）。同类入口 `run-agy.mjs` 的回执 `mode` 初值为 `null` 并取自原始规格，不受影响。后果只是复盘把被拒的报告模式派发算成实现模式，定为 `suggestion`；改动一行，先写一个会失败的检查（被拒的报告规格须记 `mode: "report"`）。建议采纳。
  - 二（图片附件、`doctor`）：保持 `needs-triage`，没有真实需求前不立项。
  - 三（`cc-usage` 的显示名）：不属于本仓库。
