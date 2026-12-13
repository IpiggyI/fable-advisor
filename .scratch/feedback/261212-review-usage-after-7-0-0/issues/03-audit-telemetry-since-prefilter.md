# 03 — audit-telemetry.py 忽略 --since 预过滤导致 WSL 跨盘复盘扫描超时

Status: resolved

关联：[7.0.0 使用核查与问题汇总](../problem-report.md)、[ADR 0041](../../../../docs/adr/0041-telemetry-and-audit.md)、[audit-telemetry.py](../../../../scripts/audit-telemetry.py)、[test_audit_telemetry.py](../../../../tests/test_audit_telemetry.py)。

## 现象与复现证据（已核实）

在 WSL 中运行官方复盘命令：

```bash
python3 scripts/audit-telemetry.py --home <wsl-home> --home <win-home> --since 2026-12-07
```

进程运行超过 `90` 秒仍未返回主体报告（仅输出两行旧会话 JSON 解析警告后持续阻塞，随后中止进程）。相比之下，先读取 `telemetry.jsonl` 锁定 `2026-12-07` 之后的新会话编号再按文件定位读取，约 `10` 秒内即可完成全量核查。

## 根因定位（已核实）

问题位于 `scripts/audit-telemetry.py:354-360`：

```python
        for config in configs(home):
            retain = json_object(config / "settings.json", out).get("cleanupPeriodDays", 30)
            if isinstance(retain, int) and retain < days:
                out.line(f"警告：{out.path(str(config))} 的 cleanupPeriodDays 为 {retain} 天，复盘窗口为 {days} 天。")
            for path in sorted((config / "projects").glob("*/*.jsonl")):
                if unseen(path, seen_transcripts):
                    read_transcript(path, sessions[path.stem], seen_transcripts, out)
```

`read_homes` 已经接收了 `since` 参数，却只把它用于计算 `cleanupPeriodDays` 比较用的 `days`，完全没有用于预过滤 `projects/*/*.jsonl`。脚本会顺序打开、读取并逐行 `json.loads` 解析两侧全部历史会话文件（Windows 侧 `/mnt/c` 下历史记录超过千份，经 WSL 9p 跨盘访问每个文件的开销很高），最后才在 `review_judgments`、`review_workers` 等审查函数里按 `recent(ref, since)` 丢弃旧记录。

## 影响

随着历史会话积累，在 WSL 下执行官方 `--since` 复盘命令耗时升至数分钟甚至更久，影响 ADR 0038 与 ADR 0039 周期复盘及日常抽检的可操作性。

## 候选修复方向与验收要点（未定案）

1. **按文件修改时间加 `since` 预过滤（推荐为主）：**
   - 在 `read_homes` 遍历 `projects/*/*.jsonl` 时，若 `since` 非空：
     - 先读取主会话文件的 `stat().st_mtime`；若存在同会话的 `subagents` 子目录或内部文件，也检查对应修改时间（或对 `stat().st_mtime` 设置宽松缓冲，例如 `since - 1 天`，避免跨时区或文件时间戳微差导致边界漏读）。
     - 若主文件与子代理最新修改时间均早于缓冲阈值，且该 `session_id` 未出现在 `since` 之后的 `telemetry.jsonl` 或 `flags.jsonl` 中，则直接跳过打开和 JSON 解析。
   - **关键约束：** 必须保留「已在台账或打点中出现于 `since` 之后的会话强制解析」这一兜底条件，避免在极端情况（例如测试夹具或文件时间戳被外部修改）下误跳过目标会话。
2. **评估与 `tests/test_audit_telemetry.py` 的兼容性：** 测试用例可能构造包含过去时间记录但 `mtime` 为当前时间的临时文件（会命中新时间，不会被跳过），也需补充专门的预过滤边界测试：旧 `mtime` 且未入台账的记录被跳过；旧 `mtime` 但台账已有 `since` 之后事件的会话仍被读取。

## Comments

- 2026-12-12 主代理（椰椰选定标为 `resolved`）：缺陷已在 7.1.0 由 [swimlane-7-1 工单 04](../../../feature/261212-add-swimlane-workflow-7-1-0/issues/04-codex-finding-count-and-audit-prefilter.md) 修复；7.2.0 的 [ADR 0047](../../../../docs/adr/0047-remove-telemetry-on-demand-review.md) 又删除了台账与复盘脚本 `scripts/audit-telemetry.py`，本工单不再有待办。
