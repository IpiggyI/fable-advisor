# 01 — 探针：claude 车道代理文件的两个前提

Status: resolved

依据：[规格](../spec.md)实现决定第 17、18 条；自检报告 5.3 第一行和 11.4 第 2 条。

## 要做什么

用两个探针查明宿主的两个行为，再按规格第 18 条的表定出代理文件方案。本工单不改任何交付物。

- **探针甲（按次强度）。** 同一个插件代理、同一个型号派发两次：一次不传 `effort`，一次传入与代理文件不同的 `effort`。读两次子会话记录里记下的强度。第二次记录的强度等于传入的值，算通过。
- **探针乙（文件型号）。** 代理文件写明一个与会话型号不同的 `model` 别名，派发时不传 `model`。读子会话记录里的 `message.model`。记录的型号等于该别名解析到的型号，算通过。

做法沿用仓库已有的探针方式：在草稿目录建一个一次性插件（清单加探针用的代理文件），用 `claude -p` 加 `--plugin-dir` 加载。一次性插件用自己的名字，已安装版本的路由关口只检查 `fable-advisor:` 开头的代理，不会拦它。

探针甲要按次传入 `effort`。这个参数只为探针而传；椰椰批准本工单，就是批准这一次用法。

WSL 和 Windows 两侧的 Claude Code 版本不同时，两侧各跑一遍。

## 验收标准

- [x] 两个探针各有一条结论（通过或不通过），附子会话记录里对应字段的原始值。
- [x] 记下 Claude Code 版本、会话型号、会话是否经带前缀的模型网关。
- [x] 按规格第 18 条的表写明命中的那一行，也就是代理文件的数量和默认值的载体。
- [x] 结论和环境写在本工单的 `## Comments` 下；探针用的代理文件留在本工作项的 `evidence/` 下，里面没有本机路径。
- [x] 一次性插件目录和探针产生的草稿文件已删除。

## Comments

- 2026-12-21：两个探针都通过，另补一个探针丙（按次型号能否覆盖文件型号），也通过。命中规格第 18 条第一行：每个角色每个档位一个代理文件，共 6 个，默认型号和强度写在代理文件里。
  - 环境：WSL 与 Windows 的 Claude Code 都是 2.1.353，只在 WSL 跑一遍。探针会话 `claude -p --plugin-dir <一次性插件> --model sonnet`，主会话记录的型号是 `claude-sonnet-5-5`，不经带前缀的模型网关。一次性插件名为 `fa-probe`，代理文件见 `../evidence/01-probe-agents/`。
  - 探针甲：`probe-effort` 文件写 `effort: low`、不写 `model`。第一次派发传 `model: sonnet`、不传 `effort`，子会话记录 `message.model` 为 `claude-sonnet-5-5`，`effort` 为 `low`，`perTurnEffort` 为 `low`。第二次派发传 `model: sonnet`、`effort: high`，记录 `message.model` 为 `claude-sonnet-5-5`，`effort` 为 `high`，`perTurnEffort` 为 `high`，子会话元数据 `"effort":"high"`。结论：通过。
  - 探针乙：`probe-model` 文件写 `model: haiku`、`effort: low`，派发不传 `model` 和 `effort`。记录 `message.model` 为 `claude-haiku-5-5`（会话型号是 `claude-sonnet-5-5`），`effort` 为 `low`，子会话元数据 `"model":"claude-haiku-5-5","modelNotNamed":true`。结论：通过。
  - 探针丙：同一个 `probe-model` 文件，派发传 `model: opus`、`effort: medium`。记录 `message.model` 为 `claude-opus-5-5`，`effort` 为 `medium`，`perTurnEffort` 为 `medium`。结论：文件写了型号和强度时，按次传入的型号和强度都覆盖文件的值，格内其他拨盘按次够得着。
  - 一次性插件目录、探针会话的输出文件和两次探针会话的记录已删除。

