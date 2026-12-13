# 过程文档分类重组、结项裁剪与多仓库文档治理提案

Status: ready-for-human

日期：2026-12-13。本仓基线：`7ee693d`。参照样本：同级仓库 `cc-usage`（提交 `8450e29`、`3ec32ba`、`75d8faf`），以及本机技能目录 `~/.agents/skills/` 中的 `setup-matt-pocock-skills` 与 `mem-sync`。

关联文档：[AGENTS.md](../../../AGENTS.md)、[issue-tracker.md](../../../docs/agents/issue-tracker.md)、[triage-labels.md](../../../docs/agents/triage-labels.md)、[periodic-review.md](../../../docs/agents/periodic-review.md)、[ADR 0004](../../../docs/adr/0004-adr-store-in-repo.md)。

## 一、称呼定名与软件工程基准

### 1. 称呼定名与近义词边界

对 `cc-usage` 仓库所做整理的准确总称为**过程文档分类重组与结项裁剪**。按实际沟通与落地场景，可配套使用三个细分称呼：

- **工作项文档规范化整理**：用于口头沟通或发起单次存量整理，强调统一目录层级、命名格式、状态行与过程附件边界，同时不改动历史正文。
- **验收后清理**（或**工作项结项裁剪**）：用于写入项目规范的常态收尾动作，对应 `cc-usage` 在工作项规约中的自带小节，指每个工作项完结时顺手执行的收尾裁剪与脱敏。
- **按生命周期分层的仓库文档治理**：用于把长期稳定文档、架构决策记录与临时工作项文档一并纳入统筹时的整体治理称呼。

该做法需与三个常见近义词区分边界：

- **文档归档**：通常指把旧文档整体搬入独立归档目录封存；本方案让已结项工作项保留在原分类路径下，依靠受控状态行区分活跃项与终态项，便于按类型和开始时间检索。
- **文档清理**：通常指删除冗余文件，无法涵盖类型分桶、动词化命名、跨文件断链修复与项目规约固化。
- **文档重构**：通常指重写正文结论、合并拆分或重组知识体系；本方案冻结历史规格与决策正文，只调整容器目录、状态标记、过程附件与引用路径。

### 2. `cc-usage` 实证机制

核查 `cc-usage` 的仓库规范与提交 `8450e29`、`3ec32ba`、`75d8faf` 后，其机制由五项落地措施构成：

1. **两级分桶与动词命名**：工作项目录从一级平铺迁至 `.scratch/<type>/<MMDD>-<slug>/`，类型桶固定为 `feature`、`fix`、`feedback`、`ui`、`refactor`、`build` 六类，名称采用动词开头的英文短语。
2. **已验收项收敛终态**：随发行版本完成实机验收的规格文档与全部票据统一改写为 `Status: resolved` 或 `Status: wontfix`，仅真实未完结的遗留票保留活跃状态。
3. **证据裁剪、脱敏与忽略屏蔽**：工作项关闭时只保留 `evidence/` 下的 `Markdown` 结论报告和被外部长期文档明确指名复用的脚本，删除截图、原始日志、`JSON`、浏览器配置与回执副本；保留文件中的真实邮箱、用户名与公司名替换为占位值，脚本改用相对路径或 `homedir()`；`.gitignore` 显式屏蔽 `.scratch/**/*.png`，防止大图再次入库。
4. **同步重写跨文档引用**：在迁移目录的同时，同步更新 `docs/adr/`、外部参考文档、源码注释与验证脚本中的旧路径引用，消除断链。
5. **规约固化收尾清单**：在 `AGENTS.md` 与 `docs/agents/issue-tracker.md` 中新增 `"When a work item closes"` 清单，要求在写出最后一个终态状态词的同一步执行裁剪与脱敏，并在规格文档的 `## Comments` 下追加一行记录裁剪日期与范围。

### 3. 软件工程通用基准

对照软件工程中的成熟文档治理实践（如 `ADR` / `RFC` 流程与 `Diátaxis` 体系），可在 `cc-usage` 基础上明确五条通用基准：

1. **严格区分「现态文档」与「时点记录」**：现态文档（入口手册、词汇表、操作规程）作为当前真相的单一事实来源，随代码变更在同一次提交中同步更新；时点记录（`ADR`、`RFC`、工作项规格、故障复盘）定稿或结项后冻结正文，后续推翻结论时新建记录并将旧记录明确标为已被替代，同时建立双向引用。
2. **长期现态文档按读者意图分类**：参考 `Diátaxis` 四象限，将长期文档明确拆为教程、操作指南、参考资料与原理解释四类，避免操作规程混入临时排查流水账。
3. **实行「文档即代码」的机械门禁**：使用轻量脚本自动校验目录命名、受控状态词表、跨文档断链以及过程大文件入库拦截，将规约从人工记忆升级为自动检查。
4. **建立明确的退出机制**：为提案、决策和工作项设定有限的受控状态机；长期操作文档登记最后核验日期与归属人以便到期复审；已完成使命且不承载现行规则或决策依据的临时交接与草稿直接从工作树删除，由 `Git` 历史留档。
5. **保持薄索引与结项沉淀漏斗**：仓库根目录入口只放高频硬规则与下级指针；工作项结项时把已验证的长期规则、新术语与关键决定沉淀回现态手册、词汇表与 `ADR`，再裁剪过程工作项。

## 二、本仓现状核查与五步调整方案

### 1. 保持不动的部分

本仓长期文档骨架已较清晰，以下部分维持原有结构不变：

- 根目录入口与总览文件：`AGENTS.md`（69 行）、`CONTEXT.md`（185 行）、`README.md`（185 行）。
- 现有长期文档与同步目录：`docs/agents/` 下的 5 份操作规约、`docs/upstream-sync/`、`docs/zh/` 中文镜像树以及 `tests/` 下的现有守护测试。

### 2. 基线核查数据（基于 `7ee693d`）

- **工作项目录平铺膨胀**：`.scratch/` 现平铺 27 个目录（26 个已入库，1 个未跟踪 `investigate-request-auto-fix`），混用版本号前缀、名词主题与动作短语。
- **已发版工作项未收口与状态行格式漂移**：`6.0.0` 至 `7.2.0` 均已发布并产出版本手册，但多个对应工作项仍停留在活跃态（如 `tiers-and-routing-6-0` 仍有 6 张票与规格为 `Status: ready-for-agent`，另有 `global-orchestration-handoff`、`host-classes`、`verification-batching`、`simplify-7-2`、`posture-review-6-x`、`swimlane-7-1`、`drop-grok-cursor` 尚未落终态）；`trial-6-1-0-feedback/spec.md` 与 `verification-defaults/spec.md` 在 `Status:` 行末尾附带长段括号说明。
- **过程附件已入库且存在本机未跟踪杂物**：
  - 已入库过程附件：`tiers-and-routing-6-0/visual/` 含 12 张 `PNG` 截图（约 2.1 MB），`cc-usage-task-duration/evidence/full-suite-2026-10-18.junit.xml` 为测试 `XML` 报告；另有若干统计与抓取脚本需核对是否仍被外部文档指名复用。
  - 工作树未跟踪杂物：`trial-6-1-0-feedback/evidence/`（约 2.3 MB 原始日志、补丁与回执样本）、根目录 `outputs/`（5 个旧演示 `HTML`，共 276 KB），以及 `.git/info/exclude` 中隐藏的 3 条本机排除规则（`.scratch/audit/261205-review-6-x-postures/problem-report.md`、`.scratch/audit/261205-review-6-x-postures/evidence/`、`docs/多模型协助.md`）。
- **文档根目录未入库文件导致跨机断链**：`docs/` 根目录存在 6 个未入库文件（5 个未跟踪，1 个仅被本机排除），包括 3 份 2026-09 历史交接稿（`fable-advisor-healthcheck-2026-09.md`、`fable-advisor-orchestration-handoff-2026-09.md`、`fable-advisor-tier-and-consult-handoff-2026-09.md`）、2 篇外部文章剪藏（`分享一个我自己的Agent调度Skill.md`、`多模型协助.md`）与 1 份审计提示词（`会话残留审计与清理.md`）。这些文件已被已入库的 `ADR 0015`、`0023`、`0038`、`0039`、`0043`、`0045` 引用，在全新克隆仓库时全部表现为死链。
- **本机敏感路径未脱敏**：已入库的 19 个文件（18 个位于 `.scratch/`，1 个为 `docs/adr/0011-cursor-lane-family-gate-user-level.md`）仍含本机绝对路径或本机用户名。
- **跨文档引用分布**：在 `.scratch/` 之外，`.scratch/` 路径共被引用 115 处以上，其中主分布为 `docs/adr/` 49 处、`docs/manuals/` 40 处、`docs/agents/` 11 处、`AGENTS.md` 2 处、`README.md` 1 处（另有 `docs/issues/` 12 处与 `tests/test_edit_gate.py` 2 处）。
- **架构决策记录终态词未区分**：全仓 47 份 `ADR` 中，有 5 份已在状态括号备注中写明整篇被后续决策取代（`0009`、`0010`、`0011`、`0025` 被 `0042` 取代，`0041` 被 `0047` 取代），但 `Status` 字段仍标为 `accepted`。

### 3. 五步调整方案

1. **按插件与规范仓库特征定制五类桶，重组工作项目录**
   采用 `.scratch/<type>/<MMDD>-<slug>/` 两级目录与动词开头的英文短语命名，并将类型桶定制为以下五类：
   - `feature`：新能力、新车道与新规则体系（例如 `handoff-lane`、`tiers-and-routing-6-0`、`swimlane-7-1`、`backport-from-gemini-advisor`）。
   - `fix`：缺陷与门禁漏洞修复（例如 `cursor-lane-family-gate`、`lane-idle-deadline`、`worktree-isolation-discipline`、`investigate-request-auto-fix`）。
   - `feedback`：发版或试用后的反馈调优轮（例如 `post-5-1-tuning`、`trial-6-1-0-feedback`、`post-7-0-0-feedback`）。
   - `refactor`：删减、精简与结构重构（例如 `drop-grok-cursor`、`simplify-7-2`、`host-classes`、`orchestration-lazy-load`）。
   - `audit`：体检、耗时调研、姿态复盘与措辞审计（例如 `doc-healthcheck-6-0`、`posture-review-6-x`、`cc-usage-task-duration`、`shipped-text-audit`）。
2. **工作项终态清账与单状态词格式化**
   对照 `6.0.0` 至 `7.2.0` 的版本手册与已落地代码，逐项核实并把已交付项的规格与票据收敛为 `Status: resolved`（或 `wontfix`）；仅将尚未完结的少数遗留票保留活跃状态；将 `trial-6-1-0-feedback/spec.md` 与 `verification-defaults/spec.md` 状态行中的括号长说明迁至各自的 `## Comments` 小节，使 `Status:` 行恢复为受控词表中的单一词。
3. **裁剪过程附件、清理未跟踪杂物、消除断链并脱敏**
   - 删除已入库的 12 张视觉验证 `PNG` 截图与 `full-suite-2026-10-18.junit.xml`，逐一核对脚本目录并仅保留被外部长期文档指名复用的脚本。
   - 清理工作树未跟踪的 `trial-6-1-0-feedback/evidence/` 与根目录 `outputs/`；清出 `.git/info/exclude` 中的 3 条本地临时排除规则。
   - 按文件性质分流 `docs/` 根目录 6 个未入库文件并修复相关 `ADR` 链接：外部剪藏移出仓库并改写 `ADR 0038`、`0039`、`0045` 为原帖外部链接与结论摘要；历史交接稿与审计提示词按决策决定迁入指定位置或移出并同步修正引用。
   - 替换上述 19 个已入库文件中的本机绝对路径与用户名，保留脚本改用相对路径或 `homedir()`；在 `.gitignore` 中落地 `.agent-discuss/` 并补充屏蔽 `.scratch/**/*.png`、`.scratch/**/*.log`、`.scratch/**/*.patch` 与 `.scratch/**/*.junit.xml`。
4. **架构决策记录终态规范化与跨文档路径重写**
   将整篇已被取代的 5 份 `ADR`（`0009`、`0010`、`0011`、`0025`、`0041`）的 `Status` 状态词由 `accepted` 改为 `superseded`（保留原有替代备注与链接），其余仅修订部分条款的记录维持 `accepted`；同步重写 `docs/adr/`（49 处）与 `docs/agents/`（11 处）以及 `AGENTS.md`、`README.md` 中的旧 `.scratch/` 路径。
5. **规约固化与机械门禁落地**
   在 `AGENTS.md` 与 `docs/agents/issue-tracker.md` 中补入五类桶命名规则与 `"When a work item closes"` 结项清理清单（保留本仓现有的批次验收条款），并在 `tests/` 下新增 `tests/test_doc_hygiene.py`，自动校验四条红线：
   - 已入库工作项目录全部符合 `.scratch/<type>/<MMDD>-<slug>/` 命名且类型属于白名单五桶；
   - 规格文档与票据的 `Status:` 行仅含受控词表中的单个状态词；
   - `.scratch/` 中不存在已入库的截图、原始日志、补丁或测试 `XML`；
   - `docs/adr/` 与 `docs/agents/` 中指向仓内文件的相对路径全部存在，零死链。

### 4. 实施前待确认的三项决策

1. **已发布历史版本手册中的 40 处旧路径**：`docs/manuals/*.html` 属于版本交付物，需确定是按历史发行快照冻结不回改，还是随本次整理批量改写为新 `.scratch/` 路径。
2. **`docs/` 根目录 6 个未入库文件与根目录 `outputs/` 的去向**：确认 3 份 2026-09 历史交接稿是脱敏迁入对应历史工作项目录还是移出、确认 `会话残留审计与清理.md` 是正式迁入 `docs/agents/` 入库还是移出、确认 2 篇外部剪藏与根目录 `outputs/` 的 5 个旧演示 `HTML` 是否直接移出仓库。
3. **当前仍挂活跃状态的 5 处遗留项**：逐项确认 `cc-usage-task-duration` 的 `02` 与 `05` 号票、`post-7-0-0-feedback` 的 `01` 号票、`verification-defaults` 的 `01` 号票以及未入库的 `investigate-request-auto-fix` 哪些保持活跃、哪些转为 `resolved` 或 `wontfix`。

## 三、跨仓库可复用准则与多仓推广方案

### 1. 可复用准则结构：六条刚性内核与三处可配插槽

面向多个不同技术栈仓库推广时，准则分为所有仓库通用的六条刚性内核，以及建仓时按仓选定一次的三处插槽。

#### 六条刚性内核

1. **四层边界不混放**：根目录仅留入口索引与领域词汇表；长期文档目录按角色分目录存放稳定文档，不堆临时草稿与外部文章；工作项目录专门按工作项组织过程文档；本机记忆与运行回执走忽略目录不入库。
2. **工作项两级目录与动词命名**：全部工作项采用 `.scratch/<type>/<MMDD>-<slug>/` 两级目录与动词开头的英文短语命名，不用版本号或名词主题平铺。
3. **受控单一状态词**：规格与票据的 `Status:` 行只写受控词表里的单个词（含终态 `resolved` 与 `wontfix`），补充说明统一写入 `## Comments`；整篇被取代的架构决策记录将 `Status` 改为 `superseded` 并双向关联替代者。
4. **结项同一步执行验收后清理**：写出最后一个终态状态词时，同步执行裁剪过程附件（只留 `Markdown` 结论报告与外部文档指名复用的脚本）、敏感路径与账号脱敏、清空已无在途任务的运行回执、并在规格评论区追加裁剪记录。
5. **已入库文档零跨机断链**：已入库的 `ADR`、规格与长期文档禁止引用未跟踪或仅靠本地排除隐藏的文件；外部资料改为外链加摘要，历史交接稿在迁入工作项或提炼后清除本地残留。
6. **忽略规则提前拦截过程噪音**：启用本地工作项跟踪的仓库统一在 `.gitignore` 中屏蔽 `.scratch/**/*.png`、`.scratch/**/*.log`、`.scratch/**/*.patch` 与 `.scratch/**/*.junit.xml`。

#### 三处按仓可配插槽

- **类型桶集合**：所有仓库固定保留四个基础桶 `feature`、`fix`、`feedback`、`refactor`，再按仓库形态选配 0 至 2 个扩展桶。桌面端或前端应用仓追加 `ui`、`build`；插件、工具与规范仓追加 `audit` 或 `research`；底层库或服务仓追加 `perf`、`release`。选定后写入该仓的 `docs/agents/issue-tracker.md`。
- **历史发行快照口径**：有已发布版本手册或历史公告的仓库，在规约中声明发行快照默认冻结不回改，校验脚本只覆盖现行文档与 `ADR`。
- **可复用脚本认定条件**：默认仅保留被外部长期文档指名复用的脚本；有额外持久化工具目录需求时在该仓工作项规约中显式登记例外。

### 2. 三层复用载体与现有体系对接

本机现有 7 个仓库（`cc-usage`、`fable-advisor`、`gemini-advisor`、`codex-advisor`、`rustpad`、`codey`、`Linux-Do-read-later`）已共用 `setup-matt-pocock-skills` 生成的 `docs/agents/issue-tracker.md` 骨架，且本机已有 `mem-sync` 技能负责代理入口与 `.memory/` 面审计（`mem-sync` 明确将 `docs/` 与 `README.md` 划出范围）。推广方案分三层落地，互不重叠：

1. **源头模板升级（覆盖未来全部新仓）**：升级 `~/.agents/skills/setup-matt-pocock-skills/` 中的 `issue-tracker-local.md`、`triage-labels.md` 与 `SKILL.md` 初始化步骤，将扁平目录模板改为 `.scratch/<type>/<MMDD>-<slug>/`，补齐 `resolved` 终态词与 `"When a work item closes"` 清单，并在建仓时根据仓库形态选定扩展桶及同步写入过程附件忽略规则。
2. **新增独立整理技能 `doc-sync`（覆盖存量仓库与定期巡检）**：在 `~/.agents/skills/` 下新建与 `mem-sync` 互补的 `doc-sync` 技能，专门处理 `.scratch/`、`docs/`、跨文档断链、`ADR` 终态与工作树过程噪音，固化「盘点现状 -> 生成重命名映射 -> 分桶迁移与引用重写 -> 状态收敛 -> 裁剪与脱敏 -> 规约补齐」的标准工作流。
3. **附带零依赖通用校验脚本（防回退门禁）**：随 `doc-sync` 技能提供一份仅依赖标准库的 `Python` 校验脚本，覆盖目录白名单、单一受控状态词、过程附件入库拦截与仓内相对链接有效性四项检查；日常巡检时可直接对单仓执行，核心仓库可按需拷入自身测试套件作为长期门禁。

### 3. 边界约束与推进顺序

- **不放入全局提示词或全局用户规则**：类型桶细则、裁剪清单与命名规范不写入全局上下文，避免在外部开源仓或纯代码仓的日常会话中无谓消耗上下文预算，全部随技能与单仓 `docs/agents/issue-tracker.md` 按需加载。
- **建议推进顺序**：先升级 `setup-matt-pocock-skills` 模板并建成 `doc-sync` 技能与通用校验脚本，接着在 `fable-advisor` 拍板第二部分的三项决策并作为样板仓跑通全流程与打磨边界，最后用定型后的技能依次推向其余存量仓库。

## Comments

- 2026-12-13：汇总概念定名、软件工程基准、本仓现状核查与五步方案及多仓库推广准则，状态设为 `ready-for-human`，待确认第二部分末尾三项决策后再拆工单实施。
- 2026-12-13 主代理对照仓库核对本提案（基线 `7ee693d`）：
  - 属实：26 个已跟踪目录加未跟踪的 `investigate-request-auto-fix`；12 张 PNG（2.1 MB）与 1 份 `junit.xml` 已入库；`trial-6-1-0-feedback/evidence/`（2.3 MB）与 `outputs/`（5 个 HTML，276 KB）未跟踪；`.git/info/exclude` 的 3 条规则（其余条目由 Claude Code 写入，不动）；`docs/` 根目录 6 个未入库文件，其中 5 个被 ADR 0015、0023、0038、0039、0043、0045 引用；5 份整篇被取代的 ADR 状态词为 `accepted`；`cc-usage` 的三个提交与 `.scratch/**/*.png` 忽略规则。
  - 有出入：
    - 脱敏范围漏了 11 份已发布说明书（5.2.0、6.0.0 至 7.0.0，含 `/mnt/c/Users/<用户名>`）与 ADR 0016、0019（0019 第 10 行含公司名的本机路径）；`.scratch/` 内命中 24 个文件。这些内容已在推送的历史里，改工作树只防以后。
    - 非终态 `Status:` 行约 20 条，分布在 16 个目录，不止「待确认」第 3 项的 5 处；`simplify-7-2/spec.md` 仍为 `ready-for-agent`，是 7.2.0 发布时漏改。
    - 指向 `.scratch/` 的引用按出现次数：`docs/adr/` 66、`docs/manuals/` 55、`docs/agents/` 11、`.scratch/` 内部 116；`AGENTS.md`、`README.md`、`tests/test_edit_gate.py` 的命中是通用写法，不是具体路径。`docs/issues/` 不在 git 里。
    - `setup-matt-pocock-skills` 来自 `mattpocock/skills`（`~/.agents/.skill-lock.json`），原地修改会被更新覆盖；codey 与 Linux-Do-read-later 用 GitHub 跟踪工单，`.scratch/` 规则只适用于 5 个仓库。
  - 椰椰的决定：
    1. 先在本仓库试点，跑通后再把规则提炼成自建技能；不改 `setup-matt-pocock-skills`。
    2. 日期前缀用 `YYMMDD`（推广到 `cc-usage` 时它的目录一并改名）。
    3. 已发布说明书只改写 `.scratch/` 路径并脱敏，正文不动（「待确认」第 1 项）。
    4. ADR 保持 `docs/agents/domain.md:20` 的现行约定，状态词不改为 `superseded`；校验按括号里的「整篇已被…取代」识别。
- 2026-12-13 椰椰批准试点方案与重命名对照表（对照表与分工表见本会话方案；执行时写进本目录的工单）：
  - 类型 5 种：`feature`、`fix`、`feedback`、`refactor`、`audit`；`YYMMDD` 取目录首次入库日期，未入库的取文件日期。
  - 单元：01 清账盘点（explorer 汇总，主代理定案，遗留项交椰椰确认）；02 未入库文件去向（删除清单交椰椰一次授权）；03 目录重组与路径改写；04 裁剪与脱敏；05 规约；06 校验测试 `tests/test_doc_hygiene.py`（codex 车道 `worker`）。
  - 结项清单不照搬 `cc-usage` 第 3 步（清空 `.fable-advisor/receipts/`）：ADR 0047 决策 5 为定期复盘保留回执 30 天。推广时 `cc-usage` 的这一步要一并改。
  - `.gitignore` 的 `.agent-discuss/` 一行继续留在本地，不随本次提交；只提交 `.scratch/**/*.png`、`*.log`、`*.patch`、`*.junit.xml` 四条。
- 2026-12-13 执行记录（本地提交，未推送）：
  - `f81ec26` 工单 01、02：状态清账与未入库文件去向，见两张工单的 Comments。
  - `cc4e74e` 工单 03：28 个目录按批准的对照表改到 `.scratch/<类型>/<YYMMDD>-<名称>/`；ADR、说明书、`docs/agents/` 与工作项之间的路径一次改写。改写前后都是 47 处原本就打不开的链接，来源文件相同；`recount_1003.py` 改用新位置找兄弟目录的 `tools/`；作为证据原样保存的提示词保留原绝对路径。
  - `bccd01a` 工单 04、05：删除 12 张截图与 1 份测试 XML；工作项、ADR 0011/0016/0019 与 5.2.0 至 7.0.0 说明书里的本机用户名、用户目录（含 Claude Code 会话目录名与 URL 编码形式）和公司路径换成 `~`、`<user>`、`<客户仓库路径>`，保留的脚本改为由家目录拼路径；`.gitignore` 补四条规则（`.agent-discuss/` 一行仍只在本地）；`docs/agents/issue-tracker.md` 写入五类目录、`YYMMDD`、动词开头的名称、单词状态行、只链已跟踪文件与结项清单，`AGENTS.md` 与 `periodic-review.md` 同步。原计划 04、05、06 合为一个提交；为让 06 的 codex 车道不碰未提交的改动，04、05 先提交。
  - 06 `tests/test_doc_hygiene.py` 派给 codex 车道 `worker`（`gpt-6.3-astra[medium]`），等回执。
- 2026-12-13 工单 06 验收：codex 车道 `worker`（`gpt-6.3-astra[medium]`），回执 `.fable-advisor/receipts/895b19bf….json`，`error_class: verification_failed`。主代理读测试文件（第 1 层）：四条规则与各自的正反自测齐全，只用标准库，输出与现有测试一致，lane 只改了 `tests/test_doc_hygiene.py`。失败来自仓库内容：ADR 0001 四处、ADR 0002 一处超链接指向被忽略的本机 `.memory/tasks/`，全新克隆时打不开；此前的链接检查只看磁盘上是否存在，漏掉了它们。主代理把这 5 处改成纯文字「本机，未入库」，删去 pending 规格，重跑 `python3 tests/test_doc_hygiene.py` 8/8 通过；全量 17 个测试文件通过。已知局限（`rare`）：一行里有未配对的反引号时，它会跨行与后面的反引号配对，其间的链接不被检查；只会漏报。`issue-tracker.md` 写明这项检查。工单 01、02 改为 `resolved`。本提案第三部分（提炼成自建技能、推广到其余仓库）尚未开始，本文件保持 `ready-for-human`。
