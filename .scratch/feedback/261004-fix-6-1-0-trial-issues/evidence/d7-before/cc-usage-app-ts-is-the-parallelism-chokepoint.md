---
name: cc-usage-app-ts-is-the-parallelism-chokepoint
description: "cc-usage 里 src/app.ts 是唯一装配点,几乎每张票都要改它,所以并发车道在这个仓库基本不可用;同区域的票并成一份契约、验收一次,不逐票往返"
metadata: 
  node_type: memory
  type: project
  originSessionId: 80ecd917-339f-428e-9c1a-01daf4fe5178
  modified: 2026-10-01T17:41:39.000Z
---

`src/app.ts` 的 `createApp(config)` 是这个仓库的唯一装配点,也是测试的唯一接缝:数据库、
价表、来源根注册、采集器、sidecar 路径、全部 HTTP 路由都在这一个文件里组装。到 P5 结束
它约 1300 行(已越过 `code-standards.md` 的 1000 行阈值,尚未拆)。

后果:**几乎每张功能票都要改它**。P5 那五张标着「可立即开始」的票(01 打标摄取、02 价表
读取、05 账号区间、07 Codex 主体分槽),看着互不相干,实际全都要动 `src/app.ts` ——
01 改第 109 行的 sidecar 接线,02/05/07 各加自己的路由与装配。`src/web/scripts/` 与
`src/db/schema.ts` 也有同样的性质。

两条车道同时跑就是在同一棵工作树上整文件读写,后写的覆盖先写的,而且 runner 靠
`git status` 判定改动归属,并发时归属也会糊掉。

**Why:** 「按依赖图并行」在这个仓库是空头支票——不相交的文件所有权集合基本是空集。
按依赖图排期时如果不先查装配点,会排出一个跑不通的并行计划。

**How to apply:**
- 同一区域的多张票(都要动 `src/app.ts`、`src/web/scripts/`、`src/db/schema.ts` 这类
  共用文件)并成一份契约,交给一个执行者;每张票各带一条判定检查,报告逐票一行。这份
  契约验收一次,不逐票往返;提交只在授权或回滚边界处拆分(fable-advisor ADR 0029 决策 3)。
- 只有三种情况分开派发:契约超出一条车道的上下文;一张票需要另一张票已验证的结果;
  一张票需要单独授权。分开的契约在这个仓库默认串行;串行下 grok 车道可以放宽到 40 分钟
  (见 [[grok-lane-20-minute-session-wall]])。
- 真要并行,先 `grep -n '"/api/' src/app.ts` 与各票的文件清单对一遍,确认没有共同文件
  再开;`git worktree` 隔离不划算,四条分支都改 `app.ts`,合并冲突要架构侧手改交付物。
- 先后派发的两份契约,前一份验收并提交后再派下一份,让下一条车道从干净工作树起步,
  回执的 `changed_files` 才可信。

相关:[[concurrent-lane-verification-scoping]]、[[codex-lane-is-primary-implementation-lane]]、[[test-run-budget]]
