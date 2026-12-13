# 06 — `README.md`、`plugin.json` 描述、`AGENTS.md`

Status: resolved

上游：[spec](../spec.md)；[ADR 0038](../../../../docs/adr/0038-per-unit-delegation-judgment.md)、[ADR 0039](../../../../docs/adr/0039-review-severity-and-mechanical-checks.md)。依赖工单 02、05 验收通过。

## 契约（`worker`）

**Objective**：对外说明与 7.0.0 的行为一致。验收标准：

1. `README.md`：
   - 第 3–12 行的姿态介绍、第 31 行的第一原则、第 69–112 行的流程、示例与「Implementing posture」一节，改为逐单元判断、三条委派默认、判断卡与判断行；姿态只作为声明出现。
   - 决策门清单改为指向判断卡。
   - 审查两级与两轮封顶各写一句。
   - 第 127 行起的升级说明加 7.0.0 一段：默认行为从按任务件选姿态改为逐单元判断；新增开场注入的判断卡；新增 `run-batch.mjs`；审查发现分两级。
2. `plugin/.claude-plugin/plugin.json` 的 `description` 不再写「two postures」，改为逐单元委派判断。
3. 遵守 `AGENTS.md`「Wording of shipped text」与「Canonical notation」。

**Files**：`README.md`、`plugin/.claude-plugin/plugin.json`（只改 `description`；`version` 字段属于工单 07）。

**Constraints**：不改 `plugin/**` 下的 md。

**Verification**：`python3 tests/test_shipped_wording.py`；`python3 -c "import json; json.load(open('plugin/.claude-plugin/plugin.json'))"`。

## 协调件（主代理）

- `AGENTS.md`：把首段与「Delegation boundary by artifact class」里按姿态写的句子，按 spec「椰椰的决定」第 2 项改写：不保留常设的「全程编排」声明，交付物按工作单元判断谁来改。
- `AGENTS.md` 的「Agent skills」下加一行判断卡的位置：判断卡与它的中文孪生同样适用「Chinese mirror of runtime docs」。

## Comments

- 2026-12-05 契约（`worker`）部分验收通过。执行：claude 车道 `worker`，`sonnet-5-5[high]`，在独立工作树里改。第 3 层验收由插件 `advisor` 做（codex 车道报告模式，`gpt-6.2-sol[medium]`），给出四项阻断：决策门复述弱化了触发条件，也没写咨询入口；判断行、返工和第 3 层的概述不全；升级说明里写的「一次宽检查」与调度器的行为不符；注入条件写成了「交互会话」。同一会话返工一轮，四项都改为逐字引用或指向源文件，由主代理逐行核对（两轮封顶那句与 `SKILL.md:177` 一致）。`test_shipped_wording.py` 53/53，`plugin.json` 能解析。README 的「Implementing posture」一节改名为「When the main agent does the work itself」。协调件部分（`AGENTS.md`）待工单 03 验收后由主代理写。
- 2026-12-05 协调件部分完成（主代理）：`AGENTS.md` 首段改为逐单元判断，姿态只作为声明出现；「Delegation boundary by artifact class」写明本仓库不保留常设姿态，产物类别边界只在声明「全程编排」时生效；同模派发改为凡委派准则散文都适用；「Agent skills」下新增「Delegation card」一节，写明判断卡的位置、字符上限检查、中文孪生和门清单一致性测试。
