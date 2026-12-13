# 05 — 修订判断卡、拆分按需 `plan-gate.md` 与 `agy-lane.md`、同步文档/词表/孪生

Status: resolved

依据：[ADR 0045](../../../../docs/adr/0045-swimlane-workflow-agy-lane-and-edit-gate.md) 决策 1、3、4、7、8、12；前置依赖：[工单 02](02-agy-runner-and-profile-plumbing.md) 与 [工单 03](03-edit-gate-and-plan-gate-hooks.md) 的路径、CLI 标志、条件钩子去留与回执口径定型，且 ADR 0045 经顾问复核后转为 `accepted`。

## Objective

将 7.1.0 四阶段泳道规则、收窄后的委派自做出口、显式拍板流程关口与 `Unit:` 分工表格式、决策门各项去向、保守文案顾问触发、单行 `dispatch.mjs` 快捷入口、第 3 层验收以插件 `advisor` 回执为准（随包文字不提宿主自带 `advisor`，ADR 0045 决策 13）、拍板细则（`plan-gate.md`）、`agy` 车道契约（`agy-lane.md`）以及 5 份场景模板（含二轮防发散条款）落地到随包散文与仓库文档中，严守上下文字符预算（当前实测基线 `SKILL.md` `25,949/26,000`、`routing-profile.md` `4,992/5,200`、`delegation-card.md` `2,886/3,000`）、中文孪生一一对应与用语规范。

## Files

- 修改：`plugin/skills/orchestration/delegation-card.md`
- 新增：`plugin/skills/orchestration/plan-gate.md`、`plugin/skills/orchestration/agy-lane.md`、场景模板 `plugin/skills/orchestration/scenes/{plan,check,ui-copy,review,work}.md`（按需由 `dispatch.mjs` 加载）
- 修改：`plugin/skills/orchestration/SKILL.md`、`plugin/skills/orchestration/runners.md`
- 修改：`plugin/.claude-plugin/plugin.json`、`README.md`
- 孪生同步：`docs/zh/skills/orchestration/delegation-card.md`、`plan-gate.md`、`agy-lane.md`、`SKILL.md`、`runners.md` 以及 `docs/zh/skills/orchestration/scenes/{plan,check,ui-copy,review,work}.md`
- 测试：`tests/test_context_budget.py`（新增 `agy-lane.md: 6000` 与 `plan-gate.md` 上限，后者在动笔前定；若 `routing-profile.md` 在工单 02 经决策门调整，同步校验）
- 协调件（主代理直接写）：`CONTEXT.md`、`docs/adr/0045-...` 状态转为 `accepted`、并在 ADR `0038`、`0039`、`0041`、`0042`、`0044` 的 `Status:` 括号内追加回指

## 详细要求

### 1. `plugin/skills/orchestration/delegation-card.md`（`≤ 3,000` 字符，基线 `2,886`，先删减冗余再增补，绝不上调 `3,000` 上限；本工单先写判断卡并过 `tests/test_session_start.py`，再写其他文档）
- **默认 1 收窄：** 把 `"Do edits, review fixes, few-dozen-line changes, and page-coupled features yourself."` 改为表达「局部几十行对已有逻辑的小改、修评审发现与页面及耦合界面」自己做；明确补写「横跨后端与界面的需求按层拆单元，独立后端单元仍派 `codex` 车道 `worker`」。
- **默认 3 补齐立源边界：** 在「无磁盘参照源工作自己做」后明确「先立源落盘，再委派衍生代码与测试」。
- **显式拍板流程关口（对齐全局 `CLAUDE.md` 的 `"explicit workflow gate"`），判断卡只加一行：** 新功能、跨两模块及以上或需派 GPT 车道的任务，**作为显式流程关口，先发带 `Unit:` 分工表的方案停下等待用户拍板后再改交付物**，细则读 `plan-gate.md`。小修写 `Unit:` 行后直接做沿用默认 1。下列细则写进 `plan-gate.md`，不进判断卡：
  - 决策类型门分工：规划阶段三项（`architecture`/`migration`/`API`/`refactor`；`overturning`；`public interface`/`cross-module dependency`）与用户点名由 `agy` 车道与主代理盲双轨出稿、四栏合并完成；执行中途两项：`relaxing acceptance` 交用户定，`failing twice` 派插件 `advisor`（`dispatch.mjs --scene check`）；
  - 新建页面、核心交互改动或成段空状态/引导/报错文案初稿经 `agy` 车道审阅（琐碎状态词微调除外）；
  - 利用 `session-start.py` 的 `{plugin_root}` 替换写入单行快捷派发入口：`node "{plugin_root}/scripts/dispatch.mjs" --scene <plan|check|ui-copy|work|review> ...`。
- **第 3 层验收硬区分（保留 `test_gate_list_parity.py` 全部触发关键词）：**
  - 保留 `**Decision-type gate.**` 标题与 5 项触发关键词一致；
  - 删去第 25 行「Consults use the host's built-in `advisor` tool; …」一句（`142` 字符），写明正确性关键的自写改动以插件 `advisor` 的回执为第 3 层验收；判断卡全文不提宿主自带 `advisor`。
- 保留 `mainstay` 档 `explorer` 直派写法与回执一致性检查要求（确保 `tests/test_session_start.py` 全部通过）。

### 2. 新增 `plugin/skills/orchestration/plan-gate.md`、`agy-lane.md`（硬上限 `6,000` 字符）与 5 份 `scenes/*.md` 场景模板
- **`plan-gate.md`** 承载主代理的拍板流程：下列前三项、第四项的触发条件、第五项中的 `dispatch.mjs` 与 `codex worker` 直派写法。**`agy-lane.md`** 只承载 `agy` 车道契约：`run-agy.mjs` 规格与回执、只读前言与写入检测、第四项的请求模板、续用。两份都遵守 `AGENTS.md`「Wording of shipped text」，不写历史演化叙述与已退役词：
  - **三级分级与 `Unit:` 分工表格式：** 小改 / 普通方案 / 复杂方案界定；分工表沿用 `Unit: <name> who=<self|explorer|worker|advisor> basis=<reason>`（`who != self` 加 `dial=`）；同时写明 `Plan: complex` 与 `Gemini: <spec_hash>` 约定（`plan-gate.py` 在 `ExitPlanMode` 时检查；对话式拍板没有这项机械检查）；
  - **盲双轨隔离契约规范：** `objective` / `files` 只放用户原话、需求约束与客观查码范围，禁止写入主代理草稿与偏好；要求 Gemini 将未经实测确认的判断显式标为「推测」；
  - **四栏对照合并格式：** 一致结论 / 采纳对方与理由 / 经真实代码或环境证伪排除的项与依据 / 分歧交用户拍板（连同 `Unit:` 分工表呈交用户）；
  - **界面文案与交互顾问规范（保守触发）：** 仅在新建页面、调整核心交互流程或编写成段空状态/引导/报错文案时触发，传入页面面向谁、要完成什么任务、当前文案与交互，主代理对照功能核实后采纳；
  - **`agy` 与 `codex worker` 直派最简用法：** 涵盖 `dispatch.mjs`、`run-agy.mjs`（`gemini-4-neon[high]` / `xhigh`、`1 hour` 续用、原工作区只读运行、写入工具判 `unexpected_diff`、回执 `commands` 非空时主代理用 `git status` / `git diff` 核对工作区）以及按已批准分工表直派 `codex worker` 的最简契约与 `verification` 回执判定（保持不重跑已通过测试）。
- **5 份场景模板（`plugin/skills/orchestration/scenes/{plan,check,ui-copy,review,work}.md` 及 `docs/zh/` 孪生，不常驻主会话上下文）：**
  - 统一紧凑 frontmatter（`scene`、`lane`、`role`、`mode`、`default_tier`、`default_dial`、`max_rounds`、`auto_diff`、`after`，每行一个 `key: value` 标量，格式以 ADR 0045 决策 12「场景文件格式」为准，`dispatch.mjs` 按它解析）加执行侧正文；借鉴 `agent-cast` 提示结构的模板（`plan.md`、`check.md`、`review.md`）在文件头标注来源与 MIT 许可；`ui-copy.md` 为本插件原创模板；
  - `plan.md`（盲双轨，`agy` `gemini-4-neon[high]`）：强制写明结论、每条建议依据（「查过」还是「推测」）、风险、「要用户拍板的」与「没查到的」；
  - `check.md`（方案事实核查顾问，`codex` `gpt-6.3-astra[medium]`）：逐条回查文件与行号核验事实与同类遗漏，含 `=== Round 2 ===` 轻量复核；
  - `ui-copy.md`（界面文案与交互顾问，`agy` `gemini-4-neon[high]`）：面向目标用户与操作目标审定文案与交互；
  - `review.md`（第 3 层跨厂商代码审查，`codex` `gpt-6.3-astra[medium]`，高危升 `crux` `gpt-6.3-astra[high]`）：遵循 `blocking`/`suggestion` 二分与触发路径要求；`=== Round 2 ===` 明文约束「已写明不改和理由的条目标为结案不再重提、不翻上一轮未报旧代码、不报低风险」；
  - `work.md`（独立后端 `codex` 实现，`gpt-6.3-astra[medium]`）：保留本仓底线——由 `run-codex.mjs` 执行 `verification` 并写入回执，主代理验收读回执与差异、不重跑已通过测试。

### 3. `SKILL.md`、`runners.md`、`README.md` 与 `CONTEXT.md`
- `SKILL.md`（守住 `26,000` 字符硬上限，当前 `25,949` 余 `51`）：在「Lanes」「Harness mechanics」「Decision-type gate」与「Verification」中添加至 `plan-gate.md` 与 `agy-lane.md` 的单行指针，改写第 159 行：删去宿主 `advisor` 的用法，决策类型门各项去向与第 3 层验收归属按 ADR 0045 决策 13（同时精简局部可被 `agy-lane.md` 或钩子接管的冗余措辞，不删独立规则，守住 `26,000`）。
- `runners.md`（守住 `15,000` 字符硬上限，当前 `11,047`）：注明只读 `agy` 运行器、`runner-common.mjs`、`agy` 原工作区只读运行与写入检测、以及 `run-codex.mjs` 支持中文分组发现计数。
- `README.md` 第 94 行与第 135 行删去宿主 `advisor` 的说法；`README.md` 与全部 `docs/zh/**` 孪生同步更新（`docs/zh/**` 与 `README.md` 经同模派发完成；英文准则散文由主代理编写）。
- `CONTEXT.md`：更新「决策类型门」「advisor」「lane」「判断卡」「台账」词条，并补充 `agy` 车道与盲双轨相关定义。
- 历史 ADR 回指：（2026-12-12 ADR 0045 转为 `accepted` 时已完成，本工单不再做）在 ADR `0038`、`0039`、`0041`、`0042`、`0044` 的 `Status:` 括号末尾补充由 ADR 0045 修订/扩展的精确回指，并将 ADR 0045 改为 `accepted`。

## Verification

1. `python3 tests/test_session_start.py`（验证判断卡 `≤ 3,000` 字符与 `explorer` 默认拨盘一致性）；
2. `python3 tests/test_context_budget.py`（验证 `SKILL.md ≤ 26,000`、`runners.md ≤ 15,000`、`batch-scheduler.md ≤ 5,200`、`lanes-claude-code.md ≤ 4,000`、`routing-profile.md ≤ 5,200` 及新增 `agy-lane.md ≤ 6,000` 与 `plan-gate.md` 上限）；
3. `python3 tests/test_gate_list_parity.py`（验证判断卡与 `SKILL.md` 描述的决策类型门 5 项一一对齐）；
4. `python3 tests/test_zh_mirror.py`（验证 `plugin/**/*.md` 含 `scenes/*.md` 与 `docs/zh/**/*.md` 一一对应存在）；
5. `grep -rn "built-in" plugin README.md docs/zh` 无宿主 `advisor` 的说法；
6. `python3 tests/test_shipped_wording.py`（验证含 `scenes/*.md` 及其孪生在内无退役词、无禁写元叙述、模型与拨盘全为规范记法）。

## Comments

### 2026-12-12 交付与验收

- **主代理写的英文文字：**
  - 判断卡 2,989/3,000：默认 1 收窄并按层拆单元；默认 3 补「先存源再派衍生」；新增「Plan approval」一段，指向 `{plugin_root}/skills/orchestration/plan-gate.md`；决策类型门改为「按 `plan-gate.md` 处理」，删去宿主 `advisor` 一句；「Self-written changes」写明第 3 层是插件 `advisor` 的回执。为守预算删去两处与 `SKILL.md` 重复的短语（「Skill not needed:」与「finishing a runner contract yourself follows `SKILL.md`」）。
  - 新增 `plan-gate.md`（上限 5,000）与 `agy-lane.md`（上限 6,000），两个上限已写进 `tests/test_context_budget.py`。
  - 新增 5 个场景文件。`check`、`review`、`work` 的默认拨盘都是 `gpt-6.3-astra[medium]`；`max_rounds` 顾问类为 2，`work` 为 3。
  - `SKILL.md` 改为 25,997/26,000：加了 agy 车道行与 `plan-gate.md`、`agy-lane.md` 指针；决策类型门按 `plan-gate.md` 定去向；「Declarations」里与判断卡重复的声明来源改为指向判断卡；删去「No mechanical enforcement」一句，因为 `plan-gate.py` 已是机械检查。
  - `runners.md` 加了台账计数一段与「The agy runner」一节。
  - 另改了 `plugin.json` 的 description 与 `CONTEXT.md` 词条（agy lane、盲双轨、方案拍板、决策类型门、台账、判断卡）。
- **同模派发（claude 车道 `worker-h`，`opus-5-5[high]`）：** 新增 7 个中文孪生，更新判断卡、`SKILL.md`、`runners.md` 的孪生，重写 `README.md` 的相关段落；README 每条新说法都附了源文件行号，主代理抽查一致。
- **场景文件的实测：** 用 `dispatch.mjs` 加一个非法档位加载 5 个真实场景文件，都在路由检查处停下，没有写任何文件；说明 5 个文件都能解析，默认拨盘都在档案格内。
- **第 3 层：** codex 报告模式 `advisor`，`gpt-6.3-astra[medium]`，会话 `01a26add`，`ACCEPT-WITH-REWORK`，3 条阻断加 1 条建议，主代理逐条核对都成立并修补：
  1. `agy-lane.md` 的规格键漏了 `basis`，`crux` 时照文档省略会 `spec_invalid`。已补 `basis` 一条，并同步孪生。
  2. `agy-lane.md`、README 说「每一个 `worker` 都走 codex」，与同模派发的 claude 车道 `worker` 冲突。已改为「`agy` 车道不跑 `worker`」。
  3. `SKILL.md`「Verification」缺按需文档指针（工单要求）。已在第 3 层一段加 `dispatch.mjs --scene review` 与 `plan-gate.md` 指针。
  4. （建议）派发命令的参数清单漏 `--slug`。已补到 `plan-gate.md` 与孪生。
- **修补后检查：** `test_context_budget` 7/7、`test_zh_mirror` 28/28、`test_shipped_wording` 78/78、`test_gate_list_parity` 10/10、`test_session_start` 11/11。
- **未做：** 修补后没有派第二轮第 3 层。修补都是文字与代码的对应，已逐条对照 `run-agy.mjs:23,100`、`routing-profile.mjs`、`SKILL.md` 的同模派发与 `dispatch.mjs` 的参数表。契约与回执存档 `.fable-advisor/review/05/`。
- 全量测试与 Windows 原生生命周期测试留给工单 06 的批次检查。
