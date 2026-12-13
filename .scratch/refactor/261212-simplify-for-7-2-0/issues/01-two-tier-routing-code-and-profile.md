# 01 — 路由代码、路由档案与测试改为两档

Status: resolved

依据：[ADR 0046](../../../../docs/adr/0046-two-tiers-review-triage-worktree-slots.md) 决策 1、2、3（档案示例升级路径）、4、5（档案部分与 `tests/test_shipped_wording.py`）。前置依赖：无。入口与全局约束见 [spec.md](../spec.md)。

## Objective

路由门、codex runner、agy runner 与 `dispatch.mjs` 只接受 `mainstay` 与 `crux` 两档，`same-model` 路由不变。`tier=rescue` 一律拒绝，拒绝信息说明改写为 `mainstay` 或 `crux`，不设别名。路由档案的填充表与 ADR 0046 决策 2 逐格相同。档案不再声明价格、速度、段位与假设。

## Files

- 01a 路由档案、路由代码与测试，是同一份 `codex` 车道 `worker` 契约。档案与孪生经普通 `worker` 改（`AGENTS.md`「User routing profile」），`codex` 车道的 `worker` 符合这一条。档案与解析器必须在同一份契约里改：仓库内的 `run-codex.mjs`、`run-agy.mjs` 与 `dispatch.mjs` 在启动时用 `routing-profile.mjs` 解析这份档案，而它只认一种表头（`fed33f0` 第 9 行，三列）。档案先改、解析器未改，或者顺序相反，所有仓库内的 runner 都在启动时报 `spec_invalid`，后一份契约就派不出去。
  - `plugin/skills/orchestration/routing-profile.md`、`docs/zh/skills/orchestration/routing-profile.md`
  - `plugin/hooks/route-gate.py`
  - `plugin/scripts/routing-profile.mjs`
  - `plugin/scripts/run-codex.mjs`（只改 `tier` 白名单与它的报错）
  - `tests/test_route_gate.py`、`tests/test_routing_profile_parity.py`、`tests/test_runner_contract.py`、`tests/test_runner_lifecycle_windows.cjs`、`tests/test_shipped_wording.py`
  - `tests/test_dispatch.py`、`tests/test_agy_runner.py`（各在已有的拒绝用例表里加一行，见「详细要求」3）
- 01b 协调件（主代理）：`AGENTS.md` 开头一段的「at `mainstay` / `crux` / `rescue` tiers」，与「User routing profile」一节的「The profile's columns are the three tiers」。
- 只作回归、预计不改：`plugin/scripts/dispatch.mjs`、`plugin/scripts/run-agy.mjs`。它们经 `routing-profile.mjs` 取档位与填充表。

## 详细要求

### 1. 路由档案

英文档案按下列各项改，中文孪生逐项对应：

1. 第一段的声明日期仍为 `2026-12-12`：这是椰椰在 ADR 0046 中确认新格子的日期。锚点列表不变。
2. 「Tiers and choosing inside a cell」：
   - 「Three columns…」一条改为两列：`mainstay` 承担大多数日常工作，`crux` 处理难点；`crux` 失败后交给我（档案以椰椰的第一人称写）。保留「A tier is a set of dials for each role…」一句。
   - 「not by capability or price」删去「or price」。
   - 擅长点一条删去「a lower price」；「each family's specialty in the ranking table」改为指向改名后的擅长点表。
   - 示例升级路径改为 `sonnet-5-5[high]` → `gpt-6.3-astra[high]` → me。
3. 「Model ranking」一节：
   - 删去段位说明一条（「Capability is ranked by segment…」）。
   - 表改为 `| Family | Specialty |` 两列三行：Claude → frontend；GPT → backend, complex work；Gemini → planning divergence, UI copy & interaction。
   - 删去 Price 行与速度行。
   - 节标题改为不含 ranking 的名字，例如「Family specialties」，因为表里不再有排名。
4. 删除「Declared assumptions」整节：标题、两条假设与到期说明。两条假设已移到 ADR 0046「设计格子的依据」。
5. 「Advisor mapping」只删「`rescue`: only on my declaration.」一行，其余各行一字不改。
6. 「Session reuse windows」不改。
7. 「Claude Code candidates」：表头改为 `| Role | \`mainstay\` | \`crux\` |`，分隔行改为 `|---|---|---|`，三行抄 ADR 0046 决策 2，候选顺序与强度一字不差：

   | Role | `mainstay` | `crux` |
   |---|---|---|
   | explorer | haiku-5-5[medium*, high] | sonnet-5-5[medium*, high] › opus-5-5[high*, xhigh] |
   | worker | sonnet-5-5[high] › gpt-6.3-astra[medium] | opus-5-5[medium*, high, xhigh] › gpt-6.3-astra[high*, xhigh] |
   | advisor | gpt-6.3-astra[medium] › opus-5-5[medium*, high] › fable-5-2[low*, medium] › gemini-4-neon[high] | gpt-6.3-astra[high*, xhigh] › opus-5-5[xhigh] › fable-5-2[high*, xhigh] › gemini-4-neon[xhigh] |

   表上方那段「Reach: …」不改。

### 2. 路由代码

- `route-gate.py`：
  - `TIERS` 为 `("mainstay", "crux")`，`HEADER` 为三列；
  - `BASIS` 删去三条 `rescue` 项，`crux` 两项不变；
  - 模块文档字符串里的档位清单同步；
  - 未知档位的拒绝信息写明改为 `mainstay` 或 `crux`；
  - 档案表的解析按三列。`same-model` 分支不变。
- `routing-profile.mjs`：
  - `TIERS`、`HEADER` 改为两档三列；
  - 分隔行的正则、`cells.length` 的列数检查改为三列，报错里的「three tier cells」与分隔行示例同步；
  - `validateRoute` 删去 `rescue` 的依据分支：`mainstay` 不要依据；`crux` 的 advisor 接受 `low-confidence`、`user-declaration`，worker 与 explorer 接受 `key-difficulty`、`failure`、`user-declaration`；
  - 未知档位的报错列出 `mainstay`、`crux`。
- `run-codex.mjs`：只改 `tier` 白名单（`["mainstay", "crux"]`）与报错「Set tier to mainstay or crux」。变更检测、`no_diff`、`changed_files`、`dirty_baseline` 都不动（spec「不做清单」第 11 项）。
- 不对 `crux` 格内的 `xhigh` 加任何依据限制（决策 4）。
- 档位的拒绝信息只列合法值，不回显被拒的值，`routing-profile.mjs` 现有的「Set tier to one of: …」就是这样。「详细要求」3 的拒绝断言依赖这一点。
- R1 返工时，如果上一轮留下的档案与解析器不一致，仓库内的 runner 启动即报 `spec_invalid`。这时把 `fed33f0` 的插件导出到草稿目录（`git archive fed33f0 plugin | tar -x -C <草稿目录>`），用那份的 `run-codex.mjs` 运行返工票，`--cwd` 指向主工作区；不为此建工作树。

### 3. 测试

- 夹具里的档案表都改为三列，删去 `rescue` 列。
- `tests/test_routing_profile_parity.py`：
  - `TIERS` 改为两档。
  - 期望表 `CLAUDE_CODE` 按 ADR 0046 决策 2 手抄，不由档案或任一解析器生成。抄写结果（每格排序后）如下：
    - explorer：`mainstay` = `haiku-5-5[high]`、`haiku-5-5[medium]`；`crux` = `opus-5-5[high]`、`opus-5-5[xhigh]`、`sonnet-5-5[high]`、`sonnet-5-5[medium]`
    - worker：`mainstay` = `gpt-6.3-astra[medium]`、`sonnet-5-5[high]`；`crux` = `gpt-6.3-astra[high]`、`gpt-6.3-astra[xhigh]`、`opus-5-5[high]`、`opus-5-5[medium]`、`opus-5-5[xhigh]`
    - advisor：`mainstay` = `fable-5-2[low]`、`fable-5-2[medium]`、`gemini-4-neon[high]`、`gpt-6.3-astra[medium]`、`opus-5-5[high]`、`opus-5-5[medium]`；`crux` = `fable-5-2[high]`、`fable-5-2[xhigh]`、`gemini-4-neon[xhigh]`、`gpt-6.3-astra[high]`、`gpt-6.3-astra[xhigh]`、`opus-5-5[xhigh]`
- `tests/test_shipped_wording.py`：`table_cells` 删去段位表（表头 `Family` 或「家族」）的分支与文档字符串里的提法，因为新表没有型号格；填充表的检查不变。
- 删除或改写依赖 `rescue` 的用例，例如 `test_route_gate.py` 的「advisor rescue kind failure denies」、`test_runner_contract.py` 的「rescue advisor failure」与档位集合断言。
- 新增或改写下列用例。`test_route_gate.py` 与 `test_runner_contract.py` 用自己的夹具档案，不读真实档案，所以检查格子内容的用例放在读真实档案的 `test_routing_profile_parity.py`；夹具测试只放与格子内容无关的档位拒绝与依据规则。拒绝信息的断言要求含 `mainstay` 与 `crux`、且不含 `rescue`：只查前两个词时，旧代码读新夹具报出的表头错误也含这两个词，用例会因为错误的原因通过。

  | 编号 | 放在 | 输入 | 期望 | 在 `fed33f0` 上为什么得到相反结果 |
  |---|---|---|---|---|
  | S1 | `test_route_gate.py` | `Agent` 路由行 `tier=rescue`，explorer，拨盘取夹具 `crux` 格里的一个 Claude 拨盘，依据 `user-declaration` | 拒绝；原因含 `mainstay` 与 `crux`，不含 `rescue` | `TIERS` 含 `rescue` |
  | S2 | `test_runner_contract.py` | codex runner spec：`tier: "rescue"`，advisor，报告模式，GPT 拨盘，依据 `user-declaration` | `spec_invalid`；信息含 `mainstay` 与 `crux`，不含 `rescue` | `tier` 白名单含 `rescue` |
  | S3 | `test_routing_profile_parity.py`，新增一段，像 `assert_agy_routes` 一样用 `routing-profile.mjs` 读真实档案 | `validateRoute` 检查 advisor `crux` `gpt-6.3-astra[xhigh]`（依据 `low-confidence`）与 worker `crux` `gpt-6.3-astra[xhigh]`（依据 `key-difficulty`） | 都合法 | 档案的这两格只有 `gpt-6.3-astra[high]` |
  | S4 | `test_routing_profile_parity.py` 的手抄期望表 | 两个解析器读真实档案得到的全部格子，其中包括：worker `crux` 含 `opus-5-5[xhigh]`，explorer `crux` 含 `opus-5-5[high]`，advisor `crux` 含 `fable-5-2[xhigh]`，worker `mainstay` 不含 `sonnet-5-5[xhigh]` | 与期望表逐格相等 | 档案的这些格子不同 |
  | S5 | `test_route_gate.py` | 夹具的 worker `crux` 格含 `opus-5-5[xhigh]`；路由行 worker `crux` `opus-5-5[xhigh]`，依据 `key-difficulty` | 放行 | 守卫用例：`fed33f0` 的代码本来就没有 `xhigh` 限制，以后有人加了限制，它会失败 |
  | S6 | `test_dispatch.py` 已有的拒绝用例表 | `--scene check --tier rescue --effort xhigh`，带 `user-declaration` 依据 | 写待处理规格之前退出；信息含 `mainstay` 与 `crux`，不含 `rescue` | 真实档案有 `rescue` 列，`gpt-6.3-astra[xhigh]` 在 advisor 的 `rescue` 格里 |

  `validateRoute` 在 codex 车道只检查 GPT 拨盘，Claude 拨盘由 `route-gate.py` 检查，所以 Claude 拨盘的格子内容由 S4 的期望表守住。S3 与 S5 守住「不做清单」第 2 项：`crux` 格内的 `xhigh` 不需要专门依据，JS 与 Python 两侧各一条。
- `tests/test_agy_runner.py` 的 `spec_invalid` 用例表加一行 `tier="rescue"`。旧档案的 `rescue` 格没有 Gemini 拨盘，所以这一行在 `fed33f0` 上同样是 `spec_invalid`；它守的是拒绝路径：`run-agy.mjs` 在 `validateRoute` 之前读取格子，删掉 `rescue` 列后它必须仍报 `spec_invalid`，不能抛出类型错误。

### 4. `AGENTS.md`（01b）

两处改为两档：开头一段「explorer / worker / advisor at `mainstay` / `crux` tiers」；「User routing profile」一节「The profile's columns are the two tiers」。

## 不做

spec「不做清单」第 1、2、3、11、17、18 项与本工单直接相关。另外：

- 不改「Advisor mapping」中其余各行的拨盘与说法，包括「A verdict that reports low confidence: `crux`」。
- 不为档案的字符预算删减表格以外的规则。

## Verification

1. `python3 tests/test_route_gate.py`
2. `python3 tests/test_routing_profile_parity.py`
3. `python3 tests/test_runner_contract.py`
4. `python3 tests/test_dispatch.py`
5. `python3 tests/test_agy_runner.py`
6. `python3 tests/test_shipped_wording.py`
7. `python3 tests/test_context_budget.py`（`routing-profile.md` ≤ 5,200）
8. `python3 tests/test_zh_mirror.py`
9. `node --check plugin/scripts/routing-profile.mjs`、`node --check plugin/scripts/run-codex.mjs`、`python3 -m py_compile plugin/hooks/route-gate.py`
10. `grep -rn -i rescue plugin/hooks plugin/scripts plugin/skills/orchestration/routing-profile.md docs/zh/skills/orchestration/routing-profile.md AGENTS.md` 无命中；`grep -rn -i rescue tests` 只命中两类：S1、S2、S6 与 `test_agy_runner.py` 那一行等断言拒绝的用例；`test_route_gate.py` 里检验 `SendMessage` 的 `content` 字段被忽略的用例，`tier=rescue` 在那里只是一个非法值，可以保留。
11. `git diff fed33f0 -- plugin/scripts/run-codex.mjs` 只含 `tier` 白名单与报错一处改动。
12. Windows 原生的 `tests/test_runner_lifecycle_windows.cjs` 归批次检查 B2，本工单只做 `node --check tests/test_runner_lifecycle_windows.cjs`。

主代理验收时另做三件事（Tier 1，不能由测试代替）：

- 把档案的填充表与 ADR 0046 决策 2 逐格对照，包括候选顺序与 `*` 的位置。
- 把 `test_routing_profile_parity.py` 的期望表与上面「详细要求」3 的抄写结果逐格对照，确认它不是从档案生成的。
- 读档案的路径范围 `git diff`，确认改动只落在「详细要求」1 列出的位置。

## Comments

- 2026-12-12 交付。01a 由 `codex` 车道 `worker` 完成（`gpt-6.3-astra[medium]`，`mainstay`，会话 `01a26b88-8791-7a30-80ce-5b1f754a8158`，回执 `.fable-advisor/receipts/334417549cf2336aa258463c931baab4ee980c5ab1f05caef076ace149d1490c.json`，`complete`）。契约在主工作区运行：主工作区有开工前就存在的协调件改动，契约的 12 个文件开工前干净（ADR 0046 决策 12、14）。回执 `dirty_baseline: true`，`changed_files` 混入了既有改动，验收不依据它。01b（`AGENTS.md` 两处）由主代理完成。
- 车道验证：Verification 1–9 与第 10 项的前半段（`plugin/hooks`、`plugin/scripts` 与两份档案无 `rescue`）共 10 条命令，全部退出 0：`test_route_gate` 53/53，`test_routing_profile_parity` 17/17，`test_runner_contract` 28/28，`test_dispatch` 17 OK，`test_agy_runner` 23 OK，`test_shipped_wording` 78/78，`test_context_budget` 7/7（`routing-profile.md` 3,927 字符），`test_zh_mirror` 28/28，语法检查通过。
- 第 1 层（主代理）：
  - 逐文件读 `git diff fed33f0` 的 12 个文件，`git status` 确认 Files 外没有改动、没有新建文件。
  - 档案填充表与 ADR 0046 决策 2 逐格相同，包括候选顺序与 `*`；详细要求 1 的各项删改都在，「Advisor mapping」只删 `rescue` 一行，「Session reuse windows」与声明日期未动；中文孪生对应。
  - `test_routing_profile_parity.py` 的期望表注明手抄自 ADR 决策 2，各格与详细要求 3 一致。
  - S1–S6 位置与断言符合表格；拒绝信息只列合法值，不回显被拒的值。
  - `run-codex.mjs` 只改白名单与报错一处（Verification 11）。
  - Verification 10 后半段：`grep -rn -i rescue tests` 只命中 S1、S2、S6、agy 一行与 `test_route_gate.py` 检验 `content` 字段被忽略的用例；`AGENTS.md` 无命中。
- 第 3 层：插件 advisor 报告模式（`gpt-6.3-astra[medium]`，会话 `01a26b8e-3d6c-76f0-b28b-a79c1532680a`，回执 `.fable-advisor/receipts/230301dc54b3645877d427a3caba21850e6f67469a1d679bd8270c078178e7f8.json`），裁决 `ACCEPT`，无发现。审查材料是契约 12 个文件相对 `fed33f0` 的路径范围差异，没有用 `dispatch.mjs --scene review`：它的自动差异收集整个工作区与全部未跟踪文件，脏工作区下会混入无关改动。
- 未做：Windows 原生的 `tests/test_runner_lifecycle_windows.cjs` 只做了语法检查，归批次检查 B2。
