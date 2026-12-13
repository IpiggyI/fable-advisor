---
name: render-verification-via-headless-chrome
description: "本机可直接跑渲染验收——playwright 缓存里的 chrome-headless-shell + 一个 CDP 脚本,能截亮暗两模式、点按钮、触发悬停"
metadata: 
  node_type: memory
  type: project
  originSessionId: 3ca1541f-6126-468f-afac-43e37907a43f
  modified: 2026-09-05T10:51:05.623Z
---

2026-07-28 P1.5 视觉打磨期间打通的渲染验收路径(此前 P1 因「看不到渲染页面」而交出毛坯房,见 [[ui-tickets-need-render-verification]]):

- 浏览器:`~/.cache/ms-playwright/chromium_headless_shell-1234/chrome-headless-shell-linux64/chrome-headless-shell`(Chrome for Testing 151),系统里没有 chrome/chromium,`which` 查不到,别据此判定「本机不能截图」。
- 单次截图够用时:`--headless --disable-gpu --no-sandbox --hide-scrollbars --virtual-time-budget=6000 --window-size=W,H --screenshot=out.png <url>`;暗色加 `--blink-settings=preferredColorScheme=0`。
- 要点按钮 / 触发悬停 / 取 DOM 证据时:`--remote-debugging-port=9333` 起常驻实例,用 bun 写十几行 CDP(`fetch /json/new` → WebSocket → `Page.navigate` + `Runtime.evaluate` + `Page.captureScreenshot`);暗色用 `Emulation.setEmulatedMedia` 的 `prefers-color-scheme`。**脚本写在 /tmp 会随机器清掉,下次要重写**。
- 三个已验证的取巧:Chart.js 实例可用 `Chart.getChart('<canvasId>')` 取到再 `tooltip.setActiveElements(...)` 把浮层截下来;IIFE 闭包里的函数从 CDP 取不到,验加载占位要靠「点过滤按钮后**同一 tick** 同步读 DOM」(本机 SQLite 快,40ms 后数据就回来了);`pkill` 写在复合命令里会连自己的 shell 一起杀(exit 144),要单独一条并用 `setsid nohup` 起服务。

2026-09-05 P3.5 补一条硬教训:**取图脚本里不能用 `createApp` 把数据服务跑在同一个进程**。采集是同步扫描,一旦扫描量上来(6000 个文件约 28 秒),它会把脚本自己的事件循环一起堵死,CDP 消息收发全部停摆——于是「采集进行中」「扫描中」这类过程态根本采不到样,只能看到扫描前和扫描后两帧,还会误以为是页面没渲染。改成 `spawn` 一个独立进程起服务(生产入口靠 `HOME` + `CC_USAGE_PORT` 隔离,或写个十几行的 fixture-server 用 `sourceRoots` 精确构造),过程态立刻拍得到。**子进程的 stdout/stderr 必须持续排空**,否则写满管道缓冲又会挂死(`run-lifecycle.ps1` 的 `Start-IsolatedBun` 就重定向了却不读,子进程的报错因此全被丢掉)。
可复用的成品在 `.scratch/p3.5-wsl-scope-and-startup/evidence/`:`capture.mjs`(交互流程)、`capture-firstpaint.mjs`(首屏时序采样)、`fixture-server.mjs`。

**Why:** 渲染验收是 UI 票据的硬性关口,而这条路径不装任何新依赖就能跑通,不知道它就会退回「结构断言绿=界面完成」。观测器与被观测者同进程,则过程态永远采不到。

**How to apply:** UI 票据完成后由架构侧亲自跑:亮暗两模式各截一张,与 `docs/reference/prior-art.md` 第七节逐项对照,再交用户人工验收。
