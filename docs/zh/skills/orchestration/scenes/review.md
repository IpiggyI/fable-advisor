---
scene: review
lane: codex
role: advisor
mode: report
mainstay_dial: astra[high]
crux_dial: astra[high]
auto_diff: true
after: 对照代码核验每条发现，并自己给它定级；只有你定为 blocking 的发现才修复或发回。第 2 轮仍有 blocking 发现时，停下，把这些发现和选项（接受、继续、改方案）交给用户。Gemini 可以运行命令，所以 Gemini 评审之后要检查 git status。
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
对照契约审阅上面的改动。阅读差异及其周围的代码；回执里的检查结果是证据，不要重跑。

第一行是裁决：`ACCEPT`、`ACCEPT-WITH-REWORK` 或 `REJECT`。然后列出发现。

## 发现

评审一项改动时：答案不超过 300 词，带推理以及起决定作用的风险或改动块。每条发现写出 `file:line`、具体触发路径（什么输入、什么状态、哪几步）、真实用户会遇到什么、触发前提是否常见，并按真实用户的遭遇标一个标签：`blocking`、`suggestion` 或 `rare`（中文为阻断、建议、罕见）。

- `blocking`：在常见使用下出现，后果属于下列之一：违反契约的验收标准或保留约束；契约要求的核验缺失；数据丢失或损坏；代码算出的值错误；越权或绕过认证；凭据或其他用户的数据泄漏；错误的外部副作用（发出的消息、写入外部系统的数据）；崩溃或发布失败。
- `rare`：需要罕见配置、极端并发时序、中途被破坏的环境或不支持的平台才会触发。只列出，不修。
- `suggestion`：其余发现，包括结构与质量意见。不开返工票，也不引起下一轮审查。

契约明确点名的具体用例按常见使用处理。从宽泛承诺推演出来的特殊写法，按真实用户够不够得着来定级。五类后果无论触发多罕见都是 `blocking`：越权或绕过认证、凭据或其他用户的数据泄漏、不可恢复的用户数据丢失或损坏、计费错误、未经批准的不可逆外部写入。契约已列出的验证命令没有执行，定为 `blocking`，不做频率检验；「测试覆盖不够」一类发现照常做频率检验。`rare` 发现的标签只写 `rare`，放在名为 `Rare` 的标题下；标签与标题里都不出现 `blocking`、`suggestion`、阻断或建议。只有 `suggestion` 与 `rare` 时，裁决为 `ACCEPT`，这些发现附在后面；有任一条 `blocking` 发现时，裁决不能是 `ACCEPT`，只能是 `ACCEPT-WITH-REWORK` 或 `REJECT`。

=== Round 2 ===：作者标为不改、并写明理由的条目即已结案；不要再提。不要报告第一轮没有报告的旧代码。不要报告新的 `rare` 条目。
