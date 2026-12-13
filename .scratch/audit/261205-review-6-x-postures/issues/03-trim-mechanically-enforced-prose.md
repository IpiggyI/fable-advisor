# 03 — 删减机械检查守住的散文

Status: resolved

上游：[spec](../spec.md)；[ADR 0039](../../../../docs/adr/0039-review-severity-and-mechanical-checks.md) 决策 5、[ADR 0038](../../../../docs/adr/0038-per-unit-delegation-judgment.md) 决策 14 有约束力。依赖工单 02（两张工单改同一批文件）与工单 05（调度器接口以验收后的实现为准）验收通过。

## 第一步：删减清单（`explorer`）

扫描 `plugin/**` 下的运行时 md，找出由以下检查强制执行的规则：
- `plugin/hooks/route-gate.py`；
- `plugin/scripts/run-codex.mjs` 与 `run-grok.mjs` 的 spec 校验（`spec_invalid`）；
- `plugin/scripts/routing-profile.mjs` 的 `validateRoute`；
- `plugin/hooks/receipt-gate.py`。

每条规则返回四项：
1. 规则原文的 `file:line` 与原句；
2. 守它的检查的 `file:line`；
3. 拒绝信息原文；
4. 拒绝信息是否写明了怎么改。

主代理核对后，把清单写进下方「删减清单」。

## 契约（同模派发）

**Objective**：按清单删减。验收标准：

1. 拒绝信息写明了怎么改的规则，删除文字。
2. 只部分守住的规则，只留一句，并写明由哪个检查守着。
3. 没有拒绝信息，或拒绝信息不说明怎么改的规则，原样保留。
4. 每处删改都对应清单里的一行；清单以外的文字不动（第 6 条新增的用法除外）。
5. `docs/zh/` 孪生同步。
6. `runners.md` 新增批次调度器用法：何时用（同一批有两份以上 runner 契约）、后台 Bash 调用、读批次回执、隔离契约的工作树由主代理合并、每份契约的验收仍归主代理。用法按工单 05 验收后的实际接口写。

**Files**：清单涉及的 `plugin/skills/orchestration/*.md`（`routing-profile.md` 只删散文，不动表格与映射）、`plugin/skills/orchestration/runners.md`（第 6 条），及其孪生。

**Interfaces**：钩子与 runner 的代码不改。

**Constraints**：不改判断卡；不改工单 02 新写的规则。

**Verification**：`python3 tests/test_zh_mirror.py`；`python3 tests/test_shipped_wording.py`；`python3 tests/test_route_gate.py`；`python3 tests/test_routing_profile_parity.py`。

## 删减清单

2026-12-05，`explorer`（`haiku-5-5[medium]`）列出原始清单，共 43 行。主代理抽查了路由门的合法拨盘后缀、两个 runner 与 `routing-profile.mjs` 的 `must be one of` 信息和回执门的提示语，都与代码一致。行号以提交 `6030d32` 为准，执行时按引文定位。

**判定口径。**
- 拒绝信息写明了怎么改（列出合法取值、给出要抄的拨盘、说明怎么处理），删去被守住的那部分文字。
- 只部分守住的规则：被守住的部分最多留一句并写明由哪个检查守着；没被守住的部分原样保留。
- 拒绝信息只指出字段或原因、不说明怎么改，或者没有拒绝信息：原样保留。
- 表格和映射是数据，不删。

| # | 规则（文件:行，引文） | 检查 | 判定 |
|---|---|---|---|
| D1 | `lanes-claude-code.md:36`「The route's dial equals the derived dial.」 | `route-gate.py:493-495`，附合法拨盘 | 删这一句；拨盘的推导说明保留 |
| D2 | `lanes-claude-code.md:38`「Above `mainstay`, the basis is a kind SKILL.md accepts, with a non-empty ref.」 | `route-gate.py:453-458`；依据种类列出允许值，ref 为空只报「basis ref is empty」 | 缩成一句，写明由路由门检查；「ref 非空」保留 |
| D3 | `lanes-claude-code.md:41`「A message to a role-pool subagent has the route line as its first line.」以及后面的拨盘来源 | `route-gate.py:637-658`，附目标拨盘 | 删「拨盘取目标实际配置」的推导细节，只留一句写明由路由门检查并给出要抄的拨盘；通过与放行的情形（订阅、名字目标、非本池类型）保留 |
| D4 | `SKILL.md:97`「`dial` is one concrete dial … never a cell's list of efforts.」 | `route-gate.py:494-495`、`routing-profile.mjs:83`，附合法拨盘 | 删 |
| D5 | `runners.md:26`「`role` — implement mode takes `worker`; report mode takes `explorer` or `advisor`.」 | `run-codex.mjs:156-158`、`run-grok.mjs:136-138` | 删取值说明；键名仍须出现在 runner 的 spec 键列表里 |
| D6 | `runners.md:27`「`tier` — `mainstay`, `crux` or `rescue`. The runners reject `same-model` …」 | `run-codex.mjs:160-161`、`run-grok.mjs:140-141` | 删取值列表；保留「same-model dispatch is a claude-lane dial」这一理由 |
| D7 | `runners.md:28`「`basis` — … required above `mainstay` and optional at it: a kind SKILL.md accepts …, and a non-empty ref.」 | `routing-profile.mjs:67-78`（经 runner 包装） | 缩成一句：键形 `{"kind","ref"}` 由 runner 校验 |
| D8 | `runners.md:29`「The dial … sits in the profile's cell for that role and tier, taken as the union of the Claude Code and Cursor tables」 | `routing-profile.mjs:80-83`，附合法拨盘 | 删「在格内」这一条；「两张表取并集」不在拒绝信息里，保留为一句 |
| D9 | `runners.md:35` codex `model` 白名单那句「the codex catalog is a static whitelist, so any other name is `spec_invalid`.」 | `run-codex.mjs:174-176`，列出白名单 | 删这一句；旧型号按哪个档案型号检查（不在拒绝信息里）保留 |
| D10 | `runners.md:36`「`effort` — `model_reasoning_effort`: `low \| medium \| high \| xhigh \| max`.」 | `run-codex.mjs:180-181` | 删取值列表；省略时的默认值说明保留 |
| D11 | `runners.md:38` `service_tier` 的取值约束 | `run-codex.mjs:184-188` | 删取值约束；`fast` 的速度和额度说明保留 |
| D12 | `runners.md:43`「`mode` — `implement` (default) or `report`」与 `runners.md:138`「An unknown `mode` value is `spec_invalid`.」 | `run-codex.mjs:149-154`、`run-grok.mjs:129-133` | 删 `:138` 一句；`:43` 只留「默认 `implement`」并指向「Report mode」 |
| D13 | `runners.md:149` grok「`effort` — required, whitelist `low \| medium \| high \| xhigh`; a value outside it is `spec_invalid`.」 | `run-grok.mjs:153-155` | 删白名单与越界那半句；「必填」保留，因为省略时的信息「effort must be a string」不说明怎么改 |
| D14 | `runners.md:150` grok「a model not in the catalog is `spec_invalid`」 | `run-grok.mjs:903-904`，列出目录 | 删这半句；「必填」和「目录读不到时跳过」保留 |
| D15 | `runners.md:117`「If you abandon or re-route a pending task, delete its pending file and say so explicitly」 | `receipt-gate.py:70-80`，提示语原文写明了处理方法 | 删这一句；回执门是什么、新鲜标记放行、「你仍要判断内容」保留 |

**保留（原样）：**
- 拒绝信息不说明怎么改：清单第 1、2、6、7、8、10、11、12、16、27、36 行，即角色与 agent 文件匹配、`model` 必填、same-model 限 worker、首个回复里的 same-model、`name` 禁用、路由行在首行（Agent）、档案不可读、每次派发写路由行、路由行格式、未知键、grok 键集合。
- 只守了类型或是否为空，规则本身没被守住：第 13、15、17–22、30、32–34、40 行。其中包括交付契约的五部分（第 18–22 行），检查只看键在不在、类型对不对，Objective 写结果不写步骤这些内容规则都没被守住。
- 表格与映射：第 5 行（依据种类表）、`routing-profile.md` 的映射段。
- 无检查或无拒绝信息的规则：原始清单第二节列出的全部条目。

**清单以外、不在本工单范围（记录待处理）：**
1. `lanes-claude-code.md:33` 说拒绝信息都会「list the legal dials」，但解析阶段的拒绝（`route-gate.py:518`，没解析出路由行时）不带拨盘列表，这句说多了。
2. `routing-profile.md:53` 说按次指定的 `model` 只接受四个别名，但 `route-gate.py:383-386` 也接受完整 id，这句说多了。
3. `runners.md:117`「The gate enforces the receipt's existence」说少了：回执门要求 `error_class == "complete"`（`receipt-gate.py:67`）。

## Comments

- 2026-12-05 执行：同模派发，`opus-5-5[high]`。D4 不删：路由行写成格内列表时，路由门报「route line is malformed」，不附合法拨盘，所以这段文字是唯一能告诉读者怎么改的地方。D11 是空操作：原文里没有取值列表可删。第 1 轮返工：调度器用法改为可选，并写明调度器的宽检查怎么和「Run each check once」对上。第 3 层验收（插件 `advisor`，codex 车道，`gpt-6.2-sol[medium]`）结论 `ACCEPT-WITH-REWORK`：
  - D15 判错了，是主代理清单的错：有新鲜标记时回执门会放行，所以这条规则只是部分守住，改为保留原句；
  - `needs` 按 `complete` 回执排序，不按验收排序，用法要写明，要等验收结果的契约不放进同一批；
  - 两处运行标记的说法超出了代码实际做的。

  这三项已在第 2 轮返工里修。主代理不同意一项意见：`advisor` 认为验收前跑的宽检查不能算批次检查。主代理保留原规则，即覆盖的契约随后都验收通过、没有返工时才算。理由是：没有返工，验收通过的代码就是检查跑的那份代码，而 `SKILL.md`「Run each check once」写明证据在代码不变时一直有效。这项分歧记在这里，请椰椰知悉。
- 2026-12-05 验收通过。第 2 轮返工把 D15 原句恢复，与 `6030d32` 逐字一致；`needs`、宽检查的理由、运行标记、`--batch` 加引号四处都已改好，由主代理逐行核对。五项检查都通过：`test_zh_mirror` 20/20、`test_shipped_wording` 53/53、`test_route_gate` 45/45、`test_routing_profile_parity` 29/29、`test_gate_list_parity` 10/10。实际执行了 12 行（D1–D3、D5–D10、D12–D14）；D4 和 D15 保留原文，D11 没有可删的内容。
- 2026-12-06 椰椰对上面那项分歧的决定：维持现规则。调度器在验收之前跑的宽检查，在它覆盖的契约随后都验收通过、且没有返工时，算作批次检查；有返工时按 `SKILL.md`「Run each check once」重跑。`runners.md` 的现行写法不变。
