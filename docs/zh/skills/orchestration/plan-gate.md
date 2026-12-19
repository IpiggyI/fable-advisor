# 方案拍板

判断卡把下文「普通方案」一类的工作送进这道关口。先发方案，停下，用户批准之后才改交付物。

## 分级

- **小改：** 对一个模块里已有逻辑的几十行局部修改，结果唯一，不命中决策类型门任何一项。写出 `Unit:` 行直接做；不出方案。
- **普通方案：** 新功能、横跨两个及以上模块的改动，或需要派发 GPT 车道的工作。发带分工表的方案，然后等待。
- **复杂方案：** 命中决策类型门前三项之一（架构、数据迁移、API 形态或重构策略；推翻既定计划；改动公共接口或跨模块依赖），或用户要求出一份 Gemini 方案。按下文的盲双轨执行，再发合并后的方案，然后等待。

执行中范围扩大、分工随之改变时，重新判断，并把改动再交用户批准。

## 分工表

每个单元一行，沿用判断行的形式：`Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`，`who` 不是 `self` 时加 `dial=<model>[<effort>]`。跳过某条委派默认的单元，在 `basis` 里写明原因。

在宿主计划模式下，`plan-gate.py` 在 `ExitPlanMode` 时检查方案；缺少这些行，或某条派给代理的行没有 `dial`，就拒绝它。复杂方案还需要一行 `Plan: complex`、四个标题 `## 一致`、`## 采纳`、`## 排除`、`## 分歧`，以及一行点名一份完整 agy receipt 的 `Gemini: <spec_hash>`。在对话里批准的方案没有机械检查；它带同样的内容。

## 盲双轨

1. 先在后台启动 Gemini 方案：`dispatch.mjs --scene plan`。它的 objective 与 files 只带用户原话、需求、硬约束与查码范围；绝不带你的草稿、倾向或结论。
2. 它运行期间，起草你自己的方案。
3. 对照代码与环境，核验 Gemini 标为 `[inferred]` 的每一条和每一个关键论断。
4. 按四个标题合并：`## 一致`（双方一致）；`## 采纳`（取自 Gemini，附理由）；`## 排除`（被代码或环境驳倒，附证据）；`## 分歧`（留给用户的开放选择）。连同分工表一并发出。

## 界面文案与交互顾问

只在这些情况触发：新页面、核心交互流程的改动，或成段的空状态、引导或错误文案；琐碎的状态词与纯样式不触发，除非用户要求。你自己先写初稿，再派发 `--scene ui-copy`，带上页面服务的人群、它帮他们完成的任务，以及当前的文案与流程。采纳每条建议之前，先对照真实行为核验它。

## 执行中的关口项

- 放宽验收标准：由用户决定，因为验收标准是用户批准的。
- 同一问题已失败两次，指实现失败，例如同一个检查修了两次仍失败：派插件 `advisor`，用 `--scene check`，它从干净上下文开始。
- 同一处代码或同一个机制在连续两轮审查中都有 `blocking` 发现，不属于这一项，不派 `--scene check`：按 SKILL.md「审查轮次」处理。
- 第 3 层验收：以插件 `advisor` 的 receipt 为准，通常用 `--scene review`；GPT `worker` 的改动走 claude 车道（SKILL.md 第 3 层）。

## 派发命令

```
node "<plugin root>/scripts/dispatch.mjs" --scene <plan|check|ui-copy|work|review> --cwd <repo> (--objective <text> | --objective-file <path>) [--files <path>]... [--interfaces <text>] [--constraints <text>] [--verification <command>]... [--diff <base>] [--resume <session id>] [--tier <tier>] [--model <id>] [--effort <effort>] [--basis-kind <kind> --basis-ref <text>] [--slug <name>] [--title <text>] [--force]
```

- 插件根目录包含 `scripts/` 与 `skills/`。把这条命令单独放在一次后台 Bash 调用里运行；它写出 `.fable-advisor/pending/<slug>.json`，运行该车道的 runner，并以一行要照做的 `[Next]` 结尾。
- 场景决定车道、角色、模式与默认拨盘。`--tier`、`--model` 与 `--effort` 在路由档案的格内覆盖它们；高于 `mainstay` 时，传入依据。
- 带 `--files` 时，审查 diff 按文件取：在 `--diff` 基准里被跟踪的文件取 diff，其余附全文；不带时取整树 diff（不在 Git 里时没有 diff）。
- `--help` 打印用法，以 0 退出，不写任何文件。
- `--resume` 在车道会话的续用窗口之内续接它。场景的 `max_rounds` 限定轮数，只数车道跑完且未被中断的运行；到达上限时派发拒绝运行，交用户决定。
- 来自已批准分工表的 `worker`：用 `--scene work`，带上该单元的 files、interfaces、constraints 与至少一条 `--verification` 命令。runner 运行这些检查并记进 receipt；验收读 receipt，不重跑这些检查。
- 自己写 pending JSON 再运行 `run-codex.mjs`、`run-agy.mjs` 或 `run-batch.mjs`，效果相同（[runners.md](runners.md)、[agy-lane.md](agy-lane.md)）。
