# 方案拍板

判断卡把下文「普通方案」一类的工作送进这道关口。先发方案，请用户批准，用户批准之后才改交付物。

## 分级

- **小改：** 对一个模块里已有逻辑的几十行局部修改，结果唯一，不命中决策类型门任何一项。写出 `Unit:` 行直接做；不出方案。
- **普通方案：** 新功能、横跨两个及以上模块的改动，或需要派发 GPT 车道的工作。发带分工表的方案，然后等待。
- **决策方案：** 命中决策类型门前三项之一（架构、数据迁移、API 形态或重构策略；推翻既定计划；改动公共接口或跨模块依赖）。发方案，然后等待；你判断值得做或用户点名时，先按下文做盲双轨。

执行中范围扩大、分工随之改变时，重新判断，并把改动再交用户批准。

## 批准

用宿主的选择题工具请用户批准；用户选中的选项就是结论。用户改为直接打字回答时，由你自己读：撤销先停下受影响的工作，再回答；遇到否定、条件，或读不准时，先复述你的理解，等用户确认。插件不解析回答，不保存批准状态，也不检查方案的格式。

## 分工表

每个单元一行，沿用判断行的形式：`Unit: <name> who=<self|explorer|worker|advisor> basis=<basis>`，`who` 不是 `self` 时加上档位和 `dial=<model>[<effort>]`，上 `crux` 时附理由。

## 盲双轨

1. 先在后台启动 Gemini 方案：`dispatch.mjs --scene plan`。它的 objective 与 files 只带用户原话、需求、硬约束与查码范围；绝不带你的草稿、倾向或结论。
2. 它运行期间，起草你自己的方案。
3. 对照代码与环境，核验 Gemini 标为 `[inferred]` 的每一条和每一个关键论断。
4. 合并时说明：双方一致的部分，取自 Gemini 的部分及理由，被代码或环境驳倒的部分及证据，以及留给用户的开放选择。连同分工表一并发出。

## 执行中的关口项

- 放宽验收标准：由用户决定，因为验收标准是用户批准的。
- 同一问题已失败两次，指实现失败，例如同一个检查修了两次仍失败：请一位上下文干净的插件 `advisor` 复核诊断，用只读契约写明两次失败的证据。
- 同一处代码或同一个机制在连续两轮审查中都有 `blocking` 发现，不属于这一项：按 SKILL.md「审查轮次」处理。
- 满足 SKILL.md 第 3 层的触发条件时请上下文干净的验收读者：通常用 `--scene review`，拨盘取路由档案的「advisor 映射」。
- 界面文案评审和诊断复核没有专用场景；需要时在只读契约里提出。

## 派发命令

```
node "<plugin root>/scripts/dispatch.mjs" --scene <plan|review|work> --cwd <repo> (--objective <text> | --objective-file <path>) [--files <path>]... [--interfaces <text>] [--constraints <text>] [--verification <command>]... [--diff <base>] [--resume <session id>] [--tier <mainstay|crux>] [--model <id>] [--effort <effort>] [--basis-kind <kind> --basis-ref <text>] [--slug <name>] [--title <text>] [--force]
```

- 插件根目录包含 `scripts/` 与 `skills/`。把这条命令单独放在一次后台 Bash 调用里运行；它写出 `.fable-advisor/pending/<slug>.json`，运行该车道的 runner，并以一行要照做的 `[Next]` 结尾。
- 场景决定车道、角色、模式和两档默认拨盘；`--tier crux` 取 `crux` 档那一个。`--effort` 替换强度，`--model` 替换型号；换成另一个型号而没有传 `--effort` 时，用 runner 给这个型号的默认强度。依据在任何档位都可以省略，写了就作为标签记下。
- 带 `--files` 时，审查 diff 按文件取：在 `--diff` 基准里被跟踪的文件取 diff，其余附全文；不带时取整树 diff（不在 Git 里时没有 diff）。
- `--help` 打印用法，以 0 退出，不写任何文件。
- `--resume` 续接一个车道会话。runner 既不检查续用窗口，也不数轮次；两者由 SKILL.md「会话续用」和「审查轮次」管。
- `plan` 和 `review` 不执行 `--verification` 命令，并写明没有执行；要让读者看到已有的检查结果，把 receipt 或输出文件的路径放进 `--files` 或写进 objective。
- 来自已批准分工表的 `worker`：用 `--scene work`，带上该单元的 files、interfaces、constraints 与 `--verification` 命令。runner 运行这些检查并记进 receipt；验收读 receipt，不重跑这些检查；没带检查时照常运行，摘要写明这次改动没有经 runner 验证。
- 摘要写 `run:` 和 `verification:` 两行；`plan` 和 `review` 另有 `verdict:` 一行。
- 自己写 pending JSON 再运行 `run-codex.mjs` 或 `run-agy.mjs`，效果相同（[runners.md](runners.md)、[agy-lane.md](agy-lane.md)）。
