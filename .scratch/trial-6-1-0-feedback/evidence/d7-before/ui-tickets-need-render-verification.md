---
name: ui-tickets-need-render-verification
description: P1 界面被用户判为毛坯房的复盘结论——视觉要求从未进规格、验证链从未看过渲染页面;UI 票据必须补渲染验收环节
metadata: 
  node_type: memory
  type: feedback
  originSessionId: cf9e9994-b8d9-4a93-b331-acf8bdd76ed1
  modified: 2026-07-27T14:47:51.723Z
---

2026-07-27 用户对 P1 十张票据的成品界面不满(「毛坯房」,趋势图与明细较参照物 sub2api 差距大)。复盘定位偏差在架构侧而非实现 lane:

1. 规格里数据契约精确到字节,视觉条款只有「照既有卡片同构」「不新造控件样式」——P0 的毛坯基线被逐票契约锁死。
2. prior-art 调研只收录交互机制,视觉语言零记录(已补:`docs/reference/prior-art.md` 第七节)。
3. 全链验证 = typecheck + bun test 结构断言,十张票据没有任何一环看过渲染页面。

**Why:** 「结构断言绿」冒充了「界面完成」;lane 按图施工,图纸上就是毛坯。

**How to apply:** 任何 UI 票据的验收必须包含「启动应用 → 截图/亲眼看 → 与参照物对照」;UI 契约的视觉条款要与数据条款同精度(尺寸/间距/动效/hover),或直接给参照截图 + 截图对照验收。视觉打磨票据(P1.5)先读 prior-art 第七节。ADR-0007「不引图表库」是否重议属用户决策,截至本条写下时未定。关联 [[p1-handoff-pointer]]。
