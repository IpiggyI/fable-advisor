# 7.0.0 以来随包文字自检

Status: resolved

椰椰 2026-12-21：「自7.0.0版本后就再也没有对插件的文字部分自检过了，我怀疑有膨胀的风险，需要进行自检」。同日经选择题选定处理方式「删复述并下调上限」。决定见 [ADR 0053](../../../docs/adr/0053-text-self-check-and-manual-visible-tables.md)。

单位是字符。各版本取发布提交：7.0.0 `e179e6d`、7.1.0 `dccd4c6`、7.2.0 `0ea9170`、7.3.0 `ceb12af`、7.4.0 `3bd992b`。7.4.1 一列取 2026-12-21 的工作区。

## 结论

膨胀属实，但总量看不出来。随包 Markdown 的总量在 7.0.0 与 7.4.0 之间持平，因为 7.4.0 删掉了整份文件。留下来的文件里，一次委派要读的五份合计多了 15%，`README.md` 多了 56%。

| 项目 | 7.0.0 | 7.1.0 | 7.2.0 | 7.3.0 | 7.4.0 | 7.4.1 |
|---|---:|---:|---:|---:|---:|---:|
| 随包 Markdown 份数 | 21 | 28 | 28 | 28 | 18 | 18 |
| 随包 Markdown 总量 | 77,757 | 93,556 | 95,072 | 96,404 | 77,680 | 71,817 |
| 一次委派的读取量 | 44,874 | 50,406 | 49,925 | 51,257 | 51,641 | 49,186 |
| `SKILL.md` | 25,949 | 25,997 | 25,996 | 25,984 | 25,830 | 24,993 |
| `runners.md` | 11,047 | 11,923 | 12,178 | 13,168 | 13,592 | 12,183 |
| `routing-profile.md` | 4,992 | 4,961 | 3,927 | 4,140 | 4,243 | 4,396 |
| `plan-gate.md` | 无 | 4,536 | 4,847 | 4,988 | 4,999 | 4,637 |
| `delegation-card.md` | 2,886 | 2,989 | 2,977 | 2,977 | 2,977 | 2,977 |
| `README.md` | 27,371 | 37,087 | 37,654 | 41,043 | 42,710 | 33,624 |
| `docs/zh/` | 35,465 | 44,174 | 44,690 | 45,514 | 35,995 | 33,087 |

「一次委派的读取量」是判断卡、`SKILL.md`、`routing-profile.md`、`plan-gate.md` 与 `runners.md` 的合计。7.4.1 比 7.4.0 少 5%，仍比 7.0.0 多 10%；多出的 4,312 个字符不到新增的 `plan-gate.md` 一份的长度。

`SKILL.md` 每一版都停在 26,000 的上限之下几十个字符。上限挡住了它继续变长，也让新规则转而写进没有顶到上限的 `runners.md` 和没有上限的 `README.md`。

## 复述与处理

| 规则 | 原来写在 | 现在只写在 |
|---|---|---|
| 工作树槽位的命名、复用、清理与返工位置 | `runners.md`、`lanes-claude-code.md` | `SKILL.md`「Parallelism」的 Worktree slots 段 |
| 车道的改动要有另一位读者 | `SKILL.md` 两处 | `SKILL.md`「Verification」 |
| 工作流技能与任务件不作声明 | 判断卡、`SKILL.md` | 判断卡 |
| `role`、`tier`、`basis` 是标签 | `SKILL.md`、`runners.md`、`agy-lane.md` | `runners.md` 第 1 节 |
| 两个提醒的读法 | 判断卡、`SKILL.md` | 判断卡 |
| 决策类型门各项的去向 | `SKILL.md`、`plan-gate.md` | `plan-gate.md` |
| 执行侧前言由运行器或钩子注入 | `SKILL.md`、`runners.md` 第 0 节 | `SKILL.md`「Lanes」 |
| `--help` 的说明 | `runners.md`、`plan-gate.md` | 命令自己的输出 |
| 摘要各行的含义 | `plan-gate.md` | 命令自己的输出 |
| Claude 候选怎样到达 | `routing-profile.md`、`lanes-claude-code.md` | `lanes-claude-code.md` |
| 首个 Claude 拨盘由代理文件携带 | 六个代理文件的描述、`lanes-claude-code.md` | `lanes-claude-code.md` |
| 发现的标签与写法 | 前言、`scenes/review.md`、两个 advisor 文件 | `lane-preamble-report.md`「Answer」 |
| agy 的错误类处理表 | `agy-lane.md`、回执的 `next_action` | 回执的 `next_action`；两类硬停仍写在 `agy-lane.md` |
| 历次升级说明 | `README.md`、`docs/manuals/` | `docs/manuals/`；`README.md` 留最近两版 |

没有删除规则本身。删减只改变规则写在哪里；一条规则移到别处之后，原处留指向，或原处的读者本来就会读到新位置。

## 判断方法

- 口径沿用 [ADR 0044](../../../docs/adr/0044-code-over-prose-round-two.md) 决策 1：代码已经处理的不写，不重复，不解释不言自明的事。
- 上限在裁剪之前写进 `tests/test_context_budget.py`。

- 删减后由 Gemini 逐条核对（`dispatch.mjs --scene review`，回执 `178fcc03`）：判词 `ACCEPT`，没有丢失的规则，工作区没有变化。它有一条建议：`plan-gate.md` 不再写「派发入口不检查轮次」。未采纳，两轮封顶仍在 `SKILL.md`「Review rounds」。
- 主代理另行复核时发现一处 Gemini 没有指出的问题：`crux` 的评审改用 GPT 时，只加 `--model` 会取 `medium`。路由档案的「Advisor mapping」已写明还要加 `--effort high`。

## 留给下次

- 判断卡 2,977 个字符，离 3,000 的上限只有 23 个。下一条要进卡的规则必须先换出一条。
- `SKILL.md` 24,993 个字符，离 25,000 的上限只有 7 个，情况相同。

## Comments

- 2026-12-21：处理结果随 7.4.1 发布。本目录没有 `evidence/`，不需要清理。
