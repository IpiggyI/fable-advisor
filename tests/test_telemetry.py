#!/usr/bin/env python3
"""Process-boundary tests for the home-directory telemetry ledger."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_route_gate import MODEL_ENV, agent_call, bash_call, send_call
from test_agy_runner import BASE as AGY_SPEC, install_fake_agy
from test_runner_contract import base_spec


PLUGIN = Path(__file__).resolve().parents[1] / "plugin"
VERSION = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_bytes())["version"]
NODE = shutil.which("node")
PRIVATE = "private-payload-marker"
REPORT = f"""**ACCEPT-WITH-REWORK.** REJECT
- **blocking**: {PRIVATE}
1. `suggestion`: {PRIVATE}
- blocking: A second finding.
This prose mentions blocking and suggestion without marking a finding.
"""
ADVISOR_REPORTS = (
    ("78a379df", 4, 0, r"""椰椰，**`ACCEPT-WITH-REWORK`**。第 1–4、6–7、11–13、15–17 项的指定改写符合契约。11 对中英文改动语义一致。第 5、8–10、14 项仍有以下阻断。

- **`blocking` · 5。** 用户声明「全程编排」后，主代理仍可按 R1 自修车道交回的一行交付物，越过只准 `worker` 修改的边界。建议项的自修分支也有同一冲突。[边界](/example/workspace/plugin/skills/orchestration/SKILL.md:35) · [R1](/example/workspace/plugin/skills/orchestration/SKILL.md:107) · [返工票](/example/workspace/plugin/skills/orchestration/SKILL.md:139)
- **`blocking` · 8。** 两份契约满足四项共享条件时，第二条 runner 若在第一条已写入后启动，会被「干净工作树」规则挡住。Cursor 主代理也会被要求隔离或串行。共享验收还依赖普通 `git diff`，会漏读未跟踪的新文件，本次新增测试就是实例。[runner](/example/workspace/plugin/skills/orchestration/runners.md:11) · [Cursor](/example/workspace/plugin/skills/orchestration/lanes-cursor.md:16) · [验收](/example/workspace/plugin/skills/orchestration/SKILL.md:171)
- **`blocking` · 9、唯一规则源。** `advisor-{h,md,xh}` 的决策段会把私有接口改动也纳入门清单。`explorer-*` 的派发描述让调用方可以绕过判断卡，直接按另一份清单选角色。两处都应在 02 同步。`explorer-*` 及其镜像超出工单 `Files`，需补契约。[顾问](/example/workspace/plugin/agents/advisor-h.md:18) · [检索角色](/example/workspace/plugin/agents/explorer-md.md:3) · [判断卡](/example/workspace/plugin/skills/orchestration/delegation-card.md:17)
- **`blocking` · 10、14。** 首轮高风险验收必须用 `crux`，但没有低置信裁决或用户声明时，无合法路由依据。这是保留路由接口下的契约缺口。主代理自写改动也没有车道回执，现有验收形状仍要求读取回执。四份顾问裁决格式还需明确，有 `blocking` 时只能返工或拒绝。[路由依据](/example/workspace/plugin/skills/orchestration/SKILL.md:87) · [验收映射](/example/workspace/plugin/skills/orchestration/routing-profile.md:34) · [裁决格式](/example/workspace/plugin/agents/advisor-h.md:27)

两处覆盖措辞收窄符合决策 13。无任务件时把计划写进派发前的用户回复，符合决策 11。除契约指定的替换外，未发现被删掉且缺少机械保障的规则。四类同类都应在 02 处理。03 可接手调度器用法和有拒绝证据的文字删减。[工单 03](/example/workspace/.scratch/posture-review-6-x/issues/03-trim-mechanically-enforced-prose.md:23)

只读复验通过门清单 10 项和内存删词反例 10 项。其余测试采用车道回执。"""),
    ("f9aa9b84", 4, 1, r"""椰椰，裁决为 **ACCEPT-WITH-REWORK**。

- **阻断｜D15。** 清单要求删掉改道或放弃时的清理与告知规则，但回执门遇到新鲜标记会直接放行。主代理此时可以结束本轮，既留下待处理文件，也漏掉告知。D15 的逐行决定与契约第 2、3 条有冲突，需要保留检查未覆盖的要求。[工单 03](.scratch/posture-review-6-x/issues/03-trim-mechanically-enforced-prose.md#删减清单) · [receipt-gate.py](/example/workspace/plugin/hooks/receipt-gate.py:58)
- **阻断｜依赖。** 主代理把需要已验收接口的下游契约写进 `needs` 后，上游一写出 `complete`，下游就会启动。此时上游还可能被退回返工。用法须说明这类依赖要等主代理验收后再派发。[run-batch.mjs](/example/workspace/plugin/scripts/run-batch.mjs:371) · [SKILL.md](/example/workspace/plugin/skills/orchestration/SKILL.md:155)
- **阻断｜宽检查。** 主代理按新增说明，可把验收前执行的检查在事后计为正式批次检查。`SKILL.md` 要求覆盖的契约落地并通过验收后才执行。随后验收通过也无法满足执行时点要求。[runners.md](/example/workspace/plugin/skills/orchestration/runners.md:190) · [SKILL.md](/example/workspace/plugin/skills/orchestration/SKILL.md:179)
- **阻断｜运行标记。** 隔离执行器退出时，调度器先停止刷新标记，再复制回执。若复制期间标记过期，回执门可能提前拦停。遇到 `marker_conflict` 时，已有的新鲜标记也可能在批次退出后继续放行。文档写成了两项保证。[runners.md](/example/workspace/plugin/skills/orchestration/runners.md:200) · [run-batch.mjs](/example/workspace/plugin/scripts/run-batch.mjs:306) · [run-batch.mjs](/example/workspace/plugin/scripts/run-batch.mjs:348)
- **建议｜调用示例。** 给 `--batch` 的路径加引号，含空格的合法批次名才能作为一个参数传入。[runners.md](/example/workspace/plugin/skills/orchestration/runners.md:160)

其余 D 行与清单及校验相符，D4 保留，D11 无需修改。中英文改动一致，上述问题在两版均存在。差异限于清单和新增章节，`git diff --check` 通过。五组测试结果来自所附回执，本轮未重跑。"""),
    ("c86053cf", 4, 1, r"""椰椰，**`ACCEPT-WITH-REWORK`。** `197b8e0` 的说明书需要修正清理范围、旧规格迁移和运行器并发保证。

**阻断项**

- **第 2 节低估了清理范围。** `receipts/notes.txt` 超过七天也会被删除。我用内存样例确认了删除选择。`pending` 的摘要扫描还会解析目录链接、跟随规格文件链接。悬空的 `.json` 链接会中止本轮清理。手册应明确实际删除范围和链接例外。 [说明书第 2 节](/example/workspace/docs/manuals/7.0.0.html:292) · [清理实现](/example/workspace/plugin/hooks/session-start.py:32)
- **第 23 节漏掉旧 Codex 规格的迁移。** 6.7.0 的 GPT `explorer` 规格升级后会得到 `spec_invalid`，并继续触发回执门。应移除旧待处理规格，改走 `claude` 车道。旧 Grok 批次也须先转换规格和拨盘，再改 `runner` 字段。 [升级步骤](/example/workspace/docs/manuals/7.0.0.html:937) · [旧拨盘的拒绝路径](/example/workspace/plugin/scripts/run-codex.mjs:959) · [回执门](/example/workspace/plugin/hooks/receipt-gate.py:63)
- **第 11 节把运行标记写成了并发保证。** `running/` 不可写时，运行器打印诊断后继续。同一规格的两次启动可以同时进入 CLI，并写同一个回执。超时或中断路径也跳过验证，手册应明确这类回执缺少验证证据。 [说明书第 11 节](/example/workspace/docs/manuals/7.0.0.html:555) · [运行标记](/example/workspace/plugin/scripts/run-codex.mjs:896) · [验证分支](/example/workspace/plugin/scripts/run-codex.mjs:1024)
- **第 7、14 节漏掉其他宿主的升级规则。** 同一个型号还可提高强度时，其他宿主按拨盘计升级次数。照手册按完整型号计数，会提前停止升级。 [说明书第 7 节](/example/workspace/docs/manuals/7.0.0.html:438) · [其他宿主规则](/example/workspace/plugin/skills/orchestration/lanes-other-hosts.md:15)

**建议项**

- 第 17、18 节可明确脱敏边界。我用合成备注确认，加引号的带空格绝对路径也会被替换。第 19 节声称列出全部文件变化，表中漏列说明书自身。 [脱敏实现](/example/workspace/scripts/audit-telemetry.py:88) · [变更总览](/example/workspace/docs/manuals/7.0.0.html:818)

第一部分没有把 Grok 车道、Grok 运行器或 Cursor 专用支持列为现行行为。第二部分覆盖 ADR 0040 的 5 项、0041 的 7 项和 0042 的 7 项决策。手册正确标明复盘脚本仅在仓库内。判断卡实测为 2,995 字符，页内链接均有目标。本次只读验收未运行测试套件或实机升级，也未读取台账或会话记录。"""),
    ("db5f5896", 3, 1, r"""椰椰，**`ACCEPT-WITH-REWORK`。** `7ccbbdd` 修正了第 2 节的删除范围和链接例外，也补齐了第 7、14 节的其他宿主升级规则。第 11 节正确补上四条跳过验证的路径，第 23 节正确补上旧 GPT `explorer` 的改道。以下三项仍阻断验收。

- **阻断｜第 11 节，过期标记。** 独占创建只用于标记不存在时。我用内存替身调用了实际的 `claimMarker`。两个启动同时读到同一份过期标记时，两者都取得运行资格，随后可以同时启动 CLI，并写入同一份回执。 [手册](/example/workspace/docs/manuals/7.0.0.html:556) · [实现](/example/workspace/plugin/scripts/run-codex.mjs:868)
- **阻断｜第 23 节，Grok 迁移。** 6.7.0 接受 Grok `explorer` 拨盘，7.0.0 的同一角色没有 Codex 拨盘。此类工作须移出批次并改道，同时处理 `needs` 和 `covers` 中的引用。能迁到 Codex 的规格如果带旧 Grok `resume_session_id`，也须去掉它，否则运行器会把旧编号传给 `codex exec resume`。 [手册](/example/workspace/docs/manuals/7.0.0.html:941) · [候选表](/example/workspace/plugin/skills/orchestration/routing-profile.md:56) · [续用实现](/example/workspace/plugin/scripts/run-codex.mjs:494)
- **阻断｜第 23 节，回执门。** “其余结果都让回执门一直挡下”漏掉新鲜运行标记。待处理规格即使已有 `spec_invalid` 回执，只要同一摘要的标记仍新鲜，回执门就在读回执之前放行。 [手册](/example/workspace/docs/manuals/7.0.0.html:938) · [实现](/example/workspace/plugin/hooks/receipt-gate.py:53)
- **建议｜步骤编号。** 新增迁移步骤后，其他宿主的开场核对移到第 6 步，第 18 节仍指向第 5 步。 [交叉引用](/example/workspace/docs/manuals/7.0.0.html:798)

本轮仅核对手册改动、对应源码和只读探针。未修改文件、运行测试套件或读取台账与会话记录。按 ADR 0039 决策 3，复审到此结束。请决定接受已知问题、继续返工，或调整方案。 [ADR 0039](/example/workspace/docs/adr/0039-review-severity-and-mechanical-checks.md:33)"""),
    ("5dd8108c", 1, 0, r"""椰椰，**REWORK**。前 8 项已修复，第 9 项仍有阻断缺陷。

1. **已修复。** 账号检测只匹配标准错误、非 JSON 输出和 `error` 事件。报告与工具事件中的文字不会触发硬停。[run-agy.mjs:413](/example/workspace/plugin/scripts/run-agy.mjs:413)
2. **已修复。** 总时限按秒传入，缺省传 `0s`。空闲时限由运行器单独计时。[run-agy.mjs:338](/example/workspace/plugin/scripts/run-agy.mjs:338)
3. **已修复。** 末次快照失败时保留原目录备份，并在回执记录快照错误。[run-agy.mjs:602](/example/workspace/plugin/scripts/run-agy.mjs:602)
4. **已修复。** 检测到写入时，`unexpected_diff` 优先于中断。账号错误保留原错误类，并附上写入证据和备份路径。[run-agy.mjs:624](/example/workspace/plugin/scripts/run-agy.mjs:624) · [run-agy.mjs:682](/example/workspace/plugin/scripts/run-agy.mjs:682)
5. **已修复。** 即使 `MM` 状态和工作树字节相同，暂存区对象编号变化仍会被检出。[run-agy.mjs:237](/example/workspace/plugin/scripts/run-agy.mjs:237)
6. **已修复。** 回执写盘失败时保留待处理规格，输出诊断并以非零码退出。[run-agy.mjs:530](/example/workspace/plugin/scripts/run-agy.mjs:530)
7. **已修复。** `Agent` 带 `name` 时，修正建议会用 Claude 拨盘替换表内 Gemini 拨盘，并保留原有 GPT 行为。[route-gate.py:440](/example/workspace/plugin/hooks/route-gate.py:440)
8. **已修复。** 规格解析遇到 `RecursionError` 时回退到 Codex 命令。[receipt-gate.py:38](/example/workspace/plugin/hooks/receipt-gate.py:38)
9. **未修复完整，blocking。** 两个失败进程同时恢复残留锁时，甲读到旧锁时间后暂停，乙清理旧锁并获得新锁，甲恢复后仍会删除乙的新锁。内存探针复现了较旧的失败记录覆盖较新的记录，使冷却提前 55 秒结束。现有测试只覆盖顺序场景。[runner-common.mjs:531](/example/workspace/plugin/scripts/runner-common.mjs:531) · [tests/test_agy_runner.py:497](/example/workspace/tests/test_agy_runner.py:497)

本次独立复核使用源码和内存探针。全量测试通过由主代理报告。"""),
    ("92e9b6cb", 4, 0, r"""椰椰，**REWORK**。两份脚本的语法检查通过。工作回执记录了八项检查通过。本次验收另用内存探针核对了落盘顺序，未重跑会写文件的测试。

- **blocking** 同名待派发规格已存在且审查差异超过大小上限时，入口先创建并写入临时差异文件，再因同名退出。随后清理仍违反拒绝路径零写入的要求。现有同名测试使用不收集差异的 `check` 场景。[dispatch.mjs:237](/example/workspace/plugin/scripts/dispatch.mjs:237) · [test_dispatch.py:384](/example/workspace/tests/test_dispatch.py:384)
- **blocking** `--resume` 指向未知或过期会话且轮次未达上限时，入口写入规格并启动运行器。两条车道随后都以 `spec_invalid` 拒绝该规格。现有续用测试只使用近期回执。[dispatch.mjs:228](/example/workspace/plugin/scripts/dispatch.mjs:228) · [run-codex.mjs:699](/example/workspace/plugin/scripts/run-codex.mjs:699) · [run-agy.mjs:106](/example/workspace/plugin/scripts/run-agy.mjs:106)
- **blocking** 当 Git 以文本形式输出含非 UTF-8 字节的差异，例如改动采用 Latin-1 编码的文件时，收集器会把这些字节替换为 `�`。内联内容和临时文件都会丢失原始差异。[runner-common.mjs:156](/example/workspace/plugin/scripts/runner-common.mjs:156) · [runner-common.mjs:617](/example/workspace/plugin/scripts/runner-common.mjs:617)
- **blocking** 拒绝断言只检查伪命令行调用和最终待派发文件，捕获不到提前启动运行器或写后清理。冷却测试只触发 `codex_failed`，删掉 `idle_timeout` 的记录分支仍会通过。[test_dispatch.py:167](/example/workspace/tests/test_dispatch.py:167) · [test_dispatch.py:325](/example/workspace/tests/test_dispatch.py:325)"""),
    ("e2bee6c4", 5, 0, r"""REWORK

椰椰，以下问题由内存样例和测试核对确认。

- blocking 1d/1f：旧标记清理失败时，首写放行，却耗掉拒绝次数并误记台账。[edit-gate.py:246](/example/workspace/plugin/hooks/edit-gate.py:246)
- blocking 1a：仓内路径以 `\\?\` 或双斜杠开头时误放行。[edit-gate.py:44](/example/workspace/plugin/hooks/edit-gate.py:44)
- blocking 约束3：文本块缺 `text` 时，坏行使整次检查放行。[edit-gate.py:102](/example/workspace/plugin/hooks/edit-gate.py:102)
- blocking 2：四栏标题只出现在代码围栏内，方案仍通过。[plan-gate.py:33](/example/workspace/plugin/hooks/plan-gate.py:33)
- blocking 4：漏测拒写后收到 `ExitPlanMode` 结果时，同一条用户消息的下一次写入仍应放行。[test_edit_gate.py:183](/example/workspace/tests/test_edit_gate.py:183)"""),
    ("a223ee96", 1, 0, r"""REWORK

椰椰，内存对照确认前三项修复前失败、修复后通过。三种 `is_error` 值均按契约处理。第 4 项新增用例在旧版也通过，模拟重置拒绝计数后失败。[test_edit_gate.py:215](/example/workspace/tests/test_edit_gate.py:215)

- **blocking（返工 2）** 工作目录为 `/server/share` 时，首次写入 UNC 路径 `//server\share\a.py` 会被误判为仓内并拒绝。旧版和等价的 `\\server\share\a.py` 均放行。[edit-gate.py:50](/example/workspace/plugin/hooks/edit-gate.py:50)"""),
)
PRELOAD = """
const cp = require('node:child_process');
const spawn = cp.spawn;
cp.spawn = (command, args, options) => {
  if (command === 'git' || (command === 'codex' && args[0] === '--version')) {
    return spawn(process.execPath, ['-e', ''], { ...options, shell: false });
  }
  if (command === 'codex') {
    return spawn(process.execPath, ['-e', `
      process.stdin.resume();
      process.stdin.on('end', () => {
        console.log(JSON.stringify({type: 'thread.started', thread_id: 'lane-session'}));
        console.log(JSON.stringify({type: 'item.completed', item: {
          type: 'agent_message', text: process.env.TELEMETRY_TEST_REPORT,
        }}));
        console.log(JSON.stringify({type: 'turn.completed'}));
      });
    `], { ...options, shell: false });
  }
  return spawn(command, args, options);
};
require('node:module').syncBuiltinESMExports();
"""


class Telemetry(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.cwd = self.root / "work"
        self.cwd.mkdir()
        self.home = self.root / "home"
        self.home.mkdir()
        self.ledger = self.home / ".fable-advisor/telemetry.jsonl"
        self.env = os.environ.copy()
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home),
                        CLAUDE_PLUGIN_ROOT=str(PLUGIN), CLAUDE_CODE_ENTRYPOINT="cli")
        for key in (*MODEL_ENV, "CLAUDE_CONFIG_DIR", "CLAUDE_CODE_SESSION_ID", "NODE_OPTIONS"):
            self.env.pop(key, None)
        preload = self.root / "preload.cjs"
        preload.write_text(PRELOAD, encoding="utf-8")
        self.env.update(NODE_OPTIONS=f'--require="{preload.as_posix()}"', TELEMETRY_TEST_REPORT=REPORT)

    def hook(self, name, payload, plugin=PLUGIN):
        if isinstance(payload, dict):
            payload = json.dumps(payload)
        return subprocess.run([sys.executable, str(plugin / "hooks" / f"{name}.py")],
                              cwd=self.cwd, env=self.env, input=payload.encode(),
                              capture_output=True, timeout=10)

    def node(self, script, *args):
        return subprocess.run([NODE, str(PLUGIN / "scripts" / f"{script}.mjs"),
                               *map(str, args), "--cwd", str(self.cwd)],
                              cwd=self.cwd, env=self.env, capture_output=True, timeout=15)

    def records(self):
        raw = self.ledger.read_bytes()
        self.assertNotIn(PRIVATE.encode(), raw)
        rows = raw.splitlines(keepends=True)
        for row in rows:
            self.assertLessEqual(len(row), 4096)
            self.assertTrue(row.endswith(b"\n"), row)
        return [json.loads(row.decode("utf-8")) for row in rows]

    def assert_record(self, record, event, *, plugin_version=VERSION, **expected):
        data = dict(record)
        self.assertEqual(data.pop("v"), 1)
        self.assertEqual(data.pop("event"), event)
        self.assertRegex(data.pop("ts"), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")
        self.assertEqual(data.pop("plugin_version"), plugin_version)
        self.assertEqual(data, expected)

    def pending(self, name="job", content=b"{}"):
        file = self.cwd / ".fable-advisor/pending" / f"{name}.json"
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_bytes(content)
        return file, hashlib.sha256(content).hexdigest()

    def route_call(self):
        return agent_call(
            f"Route: role=worker tier=mainstay dial=sonnet-5-5[high] basis=key-difficulty ref={PRIVATE}\n"
            f"{PRIVATE}", "fable-advisor:worker-h", model="sonnet-5-5",
        )

    def runner(self, verification):
        spec = base_spec(mode="report", role="advisor", model="gpt-6.3-astra", effort="medium",
                         basis={"kind": "key-difficulty", "ref": PRIVATE},
                         objective=PRIVATE, verification=verification)
        file = self.cwd / "report.json"
        file.write_text(json.dumps(spec), encoding="utf-8")
        result = self.node("run-codex", "--spec", file)
        return result, json.loads(result.stdout), hashlib.sha256(file.read_bytes()).hexdigest()

    def batch(self, contracts=(), checks=()):
        manifest = self.cwd / "jobs.json"
        manifest.write_text(json.dumps({"contracts": list(contracts), "wide_checks": list(checks)}),
                            encoding="utf-8")
        result = self.node("run-batch", "--batch", manifest)
        receipt = self.cwd / ".fable-advisor/batches/jobs.receipt.json"
        return result, receipt.read_bytes()

    def test_session_start(self):
        payload = {"session_id": "hook-session", "source": "compact", "cwd": str(self.cwd)}
        self.env["CLAUDE_CONFIG_DIR"] = str(self.root / ".claude-test") + os.sep
        injected = self.hook("session-start", payload)
        self.assertIn("additionalContext", json.loads(injected.stdout)["hookSpecificOutput"])
        self.env.update(CLAUDE_CODE_ENTRYPOINT="sdk-test")
        self.assertEqual(json.loads(self.hook("session-start", payload).stdout), {})
        del self.env["CLAUDE_CONFIG_DIR"], self.env["CLAUDE_CODE_ENTRYPOINT"]
        self.assertEqual(json.loads(self.hook("session-start", "invalid JSON").stdout), {})
        injected, skipped, error = self.records()
        shared = dict(session_id="hook-session", cwd=str(self.cwd), source="compact",
                      config_dir=".claude-test")
        self.assert_record(injected, "session_start", entrypoint="cli", card="injected", **shared)
        self.assert_record(skipped, "session_start", entrypoint="sdk-test", card="skipped", **shared)
        self.assert_record(error, "session_start", session_id=None, cwd=None, source=None,
                           config_dir="default", entrypoint=None, card="error")

    def test_plugin_version_unreadable(self):
        plugin = self.root / "plugin"
        (plugin / "hooks").mkdir(parents=True)
        for name in ("session-start.py", "telemetry.py"):
            shutil.copy2(PLUGIN / "hooks" / name, plugin / "hooks" / name)
        self.env.update(CLAUDE_CODE_ENTRYPOINT="sdk-test")
        self.assertEqual(json.loads(self.hook("session-start", {}, plugin).stdout), {})
        row, = self.records()
        self.assert_record(row, "session_start", plugin_version=None, session_id=None, cwd=None,
                           source=None, config_dir="default", entrypoint="sdk-test", card="skipped")

    def test_route_gate(self):
        route = self.route_call()
        self.assertEqual(self.hook("route-gate", route).stdout, b"")
        self.hook("route-gate", agent_call("unrelated", "general-purpose"))
        self.hook("route-gate", send_call("person", "hello", None))
        target = "a0123456789abcdef"
        transcript = self.root / "session.jsonl"
        meta = transcript.with_suffix("") / "subagents" / f"agent-{target}.meta.json"
        meta.parent.mkdir(parents=True)
        meta.write_text(json.dumps({"agentType": "fable-advisor:worker-h", "model": "sonnet-5-5"}))
        self.assertEqual(self.hook("route-gate", send_call(
            target, route["tool_input"]["prompt"], str(transcript))).stdout, b"")
        self.hook("route-gate", send_call(target, None, str(transcript), notify=True))
        meta.unlink()
        missing = self.hook("route-gate", send_call(target, PRIVATE, str(transcript)))
        denied = json.loads(missing.stdout)["hookSpecificOutput"]
        self.assertEqual(denied["permissionDecision"], "deny")
        agent, send, unresolved = self.records()
        fields = dict(session_id="sess", subagent_type="fable-advisor:worker-h", role="worker",
                      tier="mainstay", dial="sonnet-5-5[high]", basis="key-difficulty",
                      decision="allow", reason=None)
        self.assert_record(agent, "route_gate", tool_name="Agent", **fields)
        self.assert_record(send, "route_gate", tool_name="SendMessage", **fields)
        self.assert_record(unresolved, "route_gate", session_id="sess", tool_name="SendMessage",
                           subagent_type=None, role=None, tier=None, dial=None, basis=None,
                           decision="deny", reason=f"target record agent-{target}.meta.json is missing; "
                           "use an active agent id in to or dispatch a fresh agent")

    def test_bash_polling_deny(self):
        denied = bash_call(f"node /p/run-codex.mjs --spec {PRIVATE} & sleep 30")
        denied["session_id"] = "bash-session"
        result = self.hook("route-gate", denied)
        decision = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        self.assertEqual(self.hook("route-gate", bash_call("node /p/run-codex.mjs")).stdout, b"")
        row, = self.records()
        self.assert_record(row, "route_gate", session_id="bash-session", tool_name="Bash",
                           subagent_type=None, role=None, tier=None, dial=None, basis=None,
                           decision="deny", reason=decision["permissionDecisionReason"].removeprefix(
                               "fable-advisor route gate: "))

    def test_edit_gate(self):
        transcript = self.root / "edit.jsonl"
        transcript.write_text(json.dumps({
            "type": "user", "uuid": "user-message", "origin": {"kind": "human"},
            "message": {"content": PRIVATE},
        }), encoding="utf-8")
        fields = dict(session_id="edit-session", cwd="/workspace/project", tool_name="Edit")
        payload = dict(fields, tool_use_id="edit-1", transcript_path=str(transcript),
                       tool_input={"file_path": f"src/{PRIVATE}.py"})
        first = json.loads(self.hook("edit-gate", payload).stdout)
        self.assertEqual(first["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(json.loads(self.hook("edit-gate", dict(payload, tool_use_id="edit-2")).stdout), {})
        denial, follow_up = self.records()
        self.assert_record(denial, "edit_gate", decision="deny", reason_code="missing_unit", **fields)
        self.assert_record(follow_up, "edit_gate", decision="allow_after_deny",
                           reason_code="missing_unit", false_positive=False, **fields)

    def test_receipt_gate(self):
        payload = {"session_id": "hook-session", "cwd": str(self.cwd)}
        (self.cwd / ".fable-advisor/pending").mkdir(parents=True)
        self.assertEqual(self.hook("receipt-gate", payload).returncode, 0)
        self.assertFalse(self.ledger.exists())
        _, digest = self.pending(content=PRIVATE.encode())
        self.assertEqual(self.hook("receipt-gate", payload).returncode, 2)
        receipts = self.cwd / ".fable-advisor/receipts"
        receipts.mkdir()
        (receipts / f"{digest}.json").write_text('{"error_class":"complete"}')
        self.assertEqual(self.hook("receipt-gate", payload).returncode, 0)
        block, allow = self.records()
        fields = dict(session_id="hook-session", cwd=str(self.cwd))
        self.assert_record(block, "receipt_gate", decision="block", blocked_specs=[digest], **fields)
        self.assert_record(allow, "receipt_gate", decision="allow", blocked_specs=[], **fields)

    def test_runner_receipt(self):
        for main_id, commands, passed, error in (
            ("main", [f"echo {PRIVATE}"], True, "complete"),
            (None, [], None, "complete"),
            (None, [f"echo {PRIVATE} && exit 7"], False, "verification_failed"),
        ):
            with self.subTest(verification=passed):
                if main_id:
                    self.env["CLAUDE_CODE_SESSION_ID"] = main_id
                else:
                    self.env.pop("CLAUDE_CODE_SESSION_ID", None)
                result, receipt, digest = self.runner(commands)
                self.assertEqual(result.returncode, int(error != "complete"), result.stderr)
                self.assertEqual(receipt["report"], REPORT)
                self.assert_record(self.records()[-1], "runner_receipt", main_session_id=main_id,
                                   spec_hash=digest, cwd=str(self.cwd), lane="codex",
                                   lane_session_id="lane-session", resumed_from=None, role="advisor",
                                   tier="mainstay", basis="key-difficulty", model_used="gpt-6.3-astra",
                                   effort="medium", mode="report", error_class=error,
                                   started_at=receipt["started_at"], finished_at=receipt["finished_at"],
                                   changed_files=[], verification_passed=passed, verdict="ACCEPT-WITH-REWORK",
                                   blocking_count=2, suggestion_count=1)
        self.assertEqual(len(self.records()), 3)

    def assert_finding_counts(self, report, blocking, suggestion):
        self.env["TELEMETRY_TEST_REPORT"] = report
        result, receipt, _ = self.runner([])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(receipt["report"], report)
        row = self.records()[-1]
        self.assertEqual((row["blocking_count"], row["suggestion_count"]), (blocking, suggestion))

    def test_real_advisor_reports(self):
        for report_id, blocking, suggestion, report in ADVISOR_REPORTS:
            with self.subTest(report=report_id):
                self.assert_finding_counts(report, blocking, suggestion)

    def test_advisor_finding_formats(self):
        cases = {
            "english_labels": (4, 1, """- blocking: First.
1. **blocking**: Second.
[blocking] Third.
suggestion: Fourth.
**blocking**: Fifth with **emphasis**"""),
            "chinese_labels": (2, 1, """- **阻断（blocking）**：第一项。
* **建议 (suggestion)**: 第二项。
1. [blocking] 第三项。"""),
            "hash_headings": (1, 2, """### 阻断 (blocking)
- 第一项。
## Suggestions
1. 第二项。
2. 第三项。"""),
            "grouped_numbered": (1, 1, """**ACCEPT-WITH-REWORK**。第 4 项仍阻断验收。

**阻断（blocking）**

1. 检查拒绝路径时遗漏了一条分支。

**建议（suggestion）**

1. 补充调用示例。"""),
            "empty_or_prose": (0, 0, """**阻断（blocking）**

无

## Suggestions (suggestion)
Only a paragraph.
### 阻断
- 无
- A separate list."""),
            "end_of_group": (1, 0, """### 阻断
- 第一项。
这段说明包含建议和阻断。
- 普通列表。
## 其他
1. 普通条目。
2. **已修复。**"""),
            "bold_heading": (2, 1, """### **阻断项**
- 第一项。
- 第二项。
### **建议**
- 第三项。"""),
            "own_label": (1, 1, """**阻断项**
- [blocking] 第一项。
- **建议｜第二项。**"""),
        }
        for name, (blocking, suggestion, report) in cases.items():
            with self.subTest(format=name):
                self.assert_finding_counts(report, blocking, suggestion)

    def test_bare_chinese_text_is_not_a_finding_label(self):
        self.assert_finding_counts("""ACCEPT
- 阻断项均已修复。
1. 建议合并前补测一次。
- [阻断] 第一项仍需验证。
- **建议** 可以补充覆盖范围。

阻断项均已修复。
建议合并前补测一次。""", 1, 1)

    def test_indented_lines_belong_to_the_previous_finding(self):
        for report, counts in (
            ("### 阻断\n  - 第一项\n    - **建议** 复现说明", (1, 0)),
            ("### 建议\n  1. 第一项\n     续行说明。\n  2. 第二项", (0, 2)),
            ("### 阻断\n- 第一项\n  ### 建议\n  - 复现说明\n- 第二项", (2, 0)),
        ):
            with self.subTest(report=report):
                self.assert_finding_counts(report, *counts)

    def test_codex_keeps_host_environment(self):
        self.env.pop("FABLE_LANE_ACTIVE", None)
        self.env["CODEX_TEST_SECRET"] = "environment fixture"
        preload = self.root / "preload.cjs"
        preload.write_text(PRELOAD.replace(
            "process.env.TELEMETRY_TEST_REPORT",
            "process.env.CODEX_TEST_SECRET + ':' + (process.env.FABLE_LANE_ACTIVE ?? 'unset')",
        ), encoding="utf-8")
        result, receipt, _ = self.runner([])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(receipt["report"], "environment fixture:unset")

    def test_agy_runner_receipt(self):
        bin_dir = self.root / "bin"
        install_fake_agy(bin_dir)
        self.env.pop("NODE_OPTIONS")
        self.env.pop("FABLE_LANE_ACTIVE", None)
        self.env.update(PATH=str(bin_dir) + os.pathsep + self.env["PATH"], AGY_TEST_DIR=str(self.root))
        file, digest = self.pending(content=json.dumps(AGY_SPEC).encode())
        result = self.node("run-agy", "--spec", file)
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = json.loads(result.stdout)
        row, = self.records()
        self.assert_record(row, "runner_receipt", main_session_id=None, spec_hash=digest,
                           cwd=str(self.cwd), lane="agy", producer="agy", lane_session_id="first-session",
                           resumed_from=None, role="advisor", tier="mainstay", basis=None,
                           model_used=AGY_SPEC["model"], effort="high", mode="report", error_class="complete",
                           started_at=receipt["started_at"], finished_at=receipt["finished_at"],
                           changed_files=[], verification_passed=None, verdict="ACCEPT",
                           blocking_count=0, suggestion_count=0)
        self.assertFalse({"isolation_mode", "real_tree_overlap"} & row.keys())

    def test_batch_receipt(self):
        for main_id in ("main", None):
            with self.subTest(main_session_id=main_id):
                if main_id:
                    self.env["CLAUDE_CODE_SESSION_ID"] = main_id
                else:
                    self.env.pop("CLAUDE_CODE_SESSION_ID", None)
                spec = base_spec(model="gpt-6.3-astra", effort="medium", verification=[f"echo {PRIVATE}"])
                pending, _ = self.pending(content=json.dumps(spec).encode())
                contract = dict(spec=pending.relative_to(self.cwd).as_posix(), runner="codex",
                                needs=[], isolate=False)
                wide = dict(name="wide", command=f"echo {PRIVATE}", covers=["job"])
                result, receipt = self.batch([contract], [wide])
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(receipt)["status"], "complete")
                runner, batch = self.records()[-2:]
                self.assertEqual((runner["event"], runner["main_session_id"]), ("runner_receipt", main_id))
                self.assertEqual(runner["verification_passed"], True)
                self.assertNotIn("verdict", runner)
                self.assert_record(batch, "batch_receipt", main_session_id=main_id, batch="jobs",
                                   status="complete", contracts=[{"id": "job", "error_class": "complete"}],
                                   wide_checks=[{"name": "wide", "status": "passed"}])
        self.assertEqual(len(self.records()), 4)

    def test_unwritable_location_preserves_outputs(self):
        self.pending()
        route = self.route_call()
        route["tool_input"]["prompt"] = "malformed"
        calls = [("session-start", {"cwd": str(self.cwd)}), ("route-gate", route),
                 ("receipt-gate", {"cwd": str(self.cwd)})]
        baseline_hooks = [self.hook(*call) for call in calls]
        self.assertEqual([r.returncode for r in baseline_hooks], [0, 0, 2])
        self.assertEqual(json.loads(baseline_hooks[1].stdout)["hookSpecificOutput"]["permissionDecision"], "deny")
        baseline_batch, batch_receipt = self.batch(checks=[dict(name="wide", command="exit 7", covers=[])])
        baseline_run, runner_receipt, _ = self.runner([])
        self.assertEqual(baseline_batch.returncode, 1)
        self.assertEqual(baseline_run.returncode, 0)
        self.ledger.unlink()
        self.ledger.mkdir()
        for home_is_file in (False, True):
            with self.subTest(home_is_file=home_is_file):
                if home_is_file:
                    self.ledger.rmdir()
                    self.ledger.parent.rmdir()
                    self.ledger.parent.write_text("")
                for call, baseline in zip(calls, baseline_hooks):
                    self.assert_same_process(baseline, self.hook(*call))
                result, receipt = self.batch(checks=[dict(name="wide", command="exit 7", covers=[])])
                self.assert_same_process(baseline_batch, result)
                self.assertEqual(receipt, batch_receipt)
                result, receipt, _ = self.runner([])
                self.assert_same_process(baseline_run, result, compare_stdout=False)
                timings = ("started_at", "finished_at", "lane_finished_at", "max_idle_ms", "end_to_close_ms")
                for field in timings:
                    self.assertIsNotNone(receipt.pop(field))
                self.assertEqual(receipt, {key: value for key, value in runner_receipt.items()
                                           if key not in timings})

    def test_hook_telemetry_exceptions_preserve_decisions(self):
        self.pending()
        plugin = self.root / "plugin"
        shutil.copytree(PLUGIN, plugin)
        self.env["CLAUDE_PLUGIN_ROOT"] = str(plugin)
        route = self.route_call()
        route["tool_input"]["prompt"] = "Route: malformed"
        payload = {"cwd": str(self.cwd)}
        calls = [("session-start", payload), ("route-gate", route), ("receipt-gate", payload)]
        baseline = [self.hook(*call, plugin=plugin) for call in calls]
        self.assertEqual([result.returncode for result in baseline], [0, 0, 2])
        self.assertIn("additionalContext", json.loads(baseline[0].stdout)["hookSpecificOutput"])
        denied = json.loads(baseline[1].stdout)["hookSpecificOutput"]
        self.assertEqual(denied["permissionDecision"], "deny")
        self.assertIn("route line is malformed", denied["permissionDecisionReason"])
        self.assertIn(b"job.json (no receipt)", baseline[2].stderr)
        ledger = self.ledger.read_bytes()
        writer = plugin / "hooks/telemetry.py"

        for source in (None, 'raise RuntimeError("import failure")\n', "raise SystemExit(7)\n",
                       'def append_event(*args, **kwargs):\n    raise RuntimeError("append failure")\n'):
            if source is None:
                writer.unlink()
            else:
                writer.write_text(source, encoding="utf-8")
            for call, expected in zip(calls, baseline):
                with self.subTest(hook=call[0], writer=source):
                    self.assert_same_process(expected, self.hook(*call, plugin=plugin))
            self.assertEqual(self.ledger.read_bytes(), ledger)

    def assert_same_process(self, baseline, failed, *, compare_stdout=True):
        self.assertEqual(failed.returncode, baseline.returncode)
        if compare_stdout:
            self.assertEqual(failed.stdout, baseline.stdout)
        self.assertTrue(failed.stderr.startswith(baseline.stderr), failed.stderr)
        extra = failed.stderr[len(baseline.stderr):].strip().splitlines()
        self.assertEqual(len(extra), 1, failed.stderr)
        self.assertIn(b"telemetry append failed", extra[0])

    def test_truncation(self):
        hashes = [self.pending(f"{index:03}", str(index).encode())[1] for index in range(90)]
        self.assertEqual(self.hook("receipt-gate", {"cwd": str(self.cwd)}).returncode, 2)
        row = self.records()[-1]
        self.assertEqual(row["truncated"], ["blocked_specs"])
        kept = row["blocked_specs"]
        self.assertTrue(0 < len(kept) < len(hashes))
        self.assertEqual(kept, hashes[:len(kept)])

        route = self.route_call()
        route["tool_input"]["prompt"] = "Route: role=worker tier=mainstay dial=" + "汉😀" * 800
        result = self.hook("route-gate", route)
        original_reason = json.loads(result.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
        row = self.records()[-1]
        self.assertEqual(row["truncated"], ["reason", "dial"])
        self.assertTrue(original_reason.removeprefix("fable-advisor route gate: ").startswith(row["reason"]))
        self.assertTrue(row["dial"])

        contracts = [dict(spec=f"{'汉' * 20}-{i}.json") for i in range(90)]
        result, _ = self.batch(contracts)
        self.assertEqual(result.returncode, 1)
        row = self.records()[-1]
        self.assertEqual(row["truncated"], ["contracts"])
        kept = row["contracts"]
        self.assertTrue(0 < len(kept) < len(contracts))
        self.assertEqual(kept, [{"id": Path(c["spec"]).stem, "error_class": "batch_invalid"}
                                for c in contracts[:len(kept)]])

        self.env["CLAUDE_CODE_SESSION_ID"] = "汉😀" * 700
        result, _ = self.batch()
        self.assertEqual(result.returncode, 0, result.stderr)
        row = self.records()[-1]
        self.assertEqual(row["truncated"], ["main_session_id"])
        self.assertTrue(row["main_session_id"])
        self.assertTrue(self.env["CLAUDE_CODE_SESSION_ID"].startswith(row["main_session_id"]))

    def test_truncation_drains_list_fields_in_order(self):
        paths = [f"src/{index}-{'汉' * 50}.py" for index in range(40)]
        payload = json.dumps(paths)
        sources = (
            [NODE, "--input-type=module", "-e", """
                import { appendEvent } from './plugin/scripts/telemetry.mjs';
                const paths = JSON.parse(process.argv[1]);
                await appendEvent('runner_receipt', {
                  spec_hash: 'list-probe', changed_files: paths, blocked_specs: paths,
                });
            """, payload],
            [sys.executable, "-c", """
import json, sys
sys.path.insert(0, 'plugin/hooks')
from telemetry import append_event
paths = json.loads(sys.argv[1])
append_event('runner_receipt', dict(spec_hash='list-probe', changed_files=paths, blocked_specs=paths))
""", payload],
        )
        for command in sources:
            with self.subTest(writer=command[0]):
                self.ledger.unlink(missing_ok=True)
                result = subprocess.run(command, cwd=PLUGIN.parent, env=self.env, capture_output=True, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, b"")
                row, = self.records()
                self.assertEqual(row["event"], "runner_receipt")
                self.assertEqual(row["spec_hash"], "list-probe")
                self.assertEqual(row["truncated"], ["changed_files", "blocked_specs"])
                self.assertEqual(row["changed_files"], [])
                kept = row["blocked_specs"]
                self.assertTrue(0 < len(kept) < len(paths))
                self.assertEqual(kept, paths[:len(kept)])


if __name__ == "__main__":
    unittest.main()
