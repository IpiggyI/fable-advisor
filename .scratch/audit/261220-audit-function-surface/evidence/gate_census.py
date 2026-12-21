"""Census of edit-gate, plan-gate and receipt-gate events in Claude Code transcripts.
Usage: gate_census.py <file-list>. Prints one JSON line per event."""
import json, re, sys

EDIT, PLAN, RECEIPT = "fable-advisor edit gate:", "fable-advisor plan gate:", "RECEIPT GATE: pending spec"
COORD = re.compile(r"[\\/](\.scratch|\.memory|\.fable-advisor|\.gemini-advisor|\.trellis|\.agent-discuss)[\\/]|[\\/]docs[\\/](adr|agents)[\\/]|[\\/](CONTEXT|AGENTS|CLAUDE)\.md$", re.I)
LABEL = re.compile(r"([\w.\-]+\.json) \((no receipt|receipt: ([a-z_]+))\)")
UNIT = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?`*Unit:.*?\bwho=(\w+)", re.M)
WRITES = ("Edit", "Write", "MultiEdit", "NotebookEdit")

def scan(path):
    project = path.split("/projects/", 1)[-1].split("/", 1)[0] if "/projects/" in path else path.lstrip("./").split("/", 1)[0]
    events, calls = [], {}
    try:
        handle = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return
    with handle:
        for raw in handle:
            if '"assistant"' not in raw and EDIT not in raw and PLAN not in raw and RECEIPT not in raw:
                continue
            try:
                record = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(record, dict):
                continue
            stamp = record.get("timestamp")
            if record.get("type") == "system" and record.get("subtype") == "stop_hook_summary" and RECEIPT in raw:
                text = json.dumps(record, ensure_ascii=False)
                events.append({"kind": "receipt_block", "ts": stamp, "labels": [m.group(3) or "no_receipt" for m in LABEL.finditer(text)][:6]})
                continue
            message = record.get("message") if isinstance(record.get("message"), dict) else None
            content = message.get("content") if message else None
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                kind = block.get("type")
                if record.get("type") == "assistant" and kind == "text" and isinstance(block.get("text"), str):
                    for who in UNIT.findall(block["text"]):
                        events.append({"kind": "unit", "who": who})
                elif record.get("type") == "assistant" and kind == "tool_use":
                    name, args = block.get("name"), block.get("input") if isinstance(block.get("input"), dict) else {}
                    calls[block.get("id")] = len(events)
                    if name in WRITES:
                        events.append({"kind": "write", "path": str(args.get("file_path") or args.get("notebook_path") or "")})
                    elif name == "Agent":
                        events.append({"kind": "agent", "type": str(args.get("subagent_type"))})
                    elif name == "Bash":
                        command = str(args.get("command") or "")
                        if re.search(r"(dispatch|run-codex|run-agy|run-batch)\.mjs", command):
                            events.append({"kind": "runner", "work": "--scene work" in command or "run-codex.mjs" in command, "cmd": command[:90]})
                        elif re.search(r"\brm\b.*pending", command):
                            events.append({"kind": "rm_pending"})
                        else:
                            events.append({"kind": "bash"})
                    else:
                        events.append({"kind": "tool", "name": name})
                elif kind == "tool_result" and block.get("is_error") is True:
                    text = block.get("content")
                    if isinstance(text, list):
                        text = " ".join(part.get("text", "") for part in text if isinstance(part, dict))
                    if not isinstance(text, str):
                        continue
                    index = calls.get(block.get("tool_use_id"))
                    if index is None or events[index]["kind"] in ("edit_denied", "plan_denied"):
                        continue  # transcripts repeat some records; the first copy carries the real time
                    if 0 <= text.find(EDIT) < 80:
                        reason = ("readonly_unit" if "read-only work" in text else "unrejudged_after_gate" if "requires a new Unit" in text
                                  else "missing_unit" if "No Unit: judgment" in text else "other")
                        events[index] = dict(events[index], kind="edit_denied", reason=reason, ts=stamp)
                    elif 0 <= text.find(PLAN) < 80:
                        events[index] = {"kind": "plan_denied", "ts": stamp, "reason": text.split(PLAN, 1)[1].strip()[:200]}
    for i, event in enumerate(events):
        if event["kind"] == "edit_denied":
            who, dispatched, steps = None, False, 0
            for later in events[i + 1:]:
                if later["kind"] == "unit" and who is None:
                    who = later["who"]
                elif later["kind"] == "agent" and "fable-advisor:worker" in later["type"]:
                    dispatched = True
                elif later["kind"] == "runner" and later["work"]:
                    dispatched = True
                elif later["kind"] == "write":
                    break
                steps += 1
                if steps > 40:
                    break
            print(json.dumps({"project": project, "file": path.rsplit("/", 1)[-1][:8], "ts": event.get("ts"), "kind": "edit_denied",
                              "reason": event["reason"], "coord": bool(COORD.search(event.get("path", ""))),
                              "next_who": who, "worker_dispatched_before_next_write": dispatched}))
        elif event["kind"] == "plan_denied":
            print(json.dumps({"project": project, "file": path.rsplit("/", 1)[-1][:8], "ts": event["ts"], "kind": "plan_denied", "reason": event["reason"]}, ensure_ascii=False))
        elif event["kind"] == "receipt_block":
            after = [later["kind"] for later in events[i + 1:i + 9]]
            print(json.dumps({"project": project, "file": path.rsplit("/", 1)[-1][:8], "ts": event["ts"], "kind": "receipt_block",
                              "labels": event["labels"], "after": after}))

for line in open(sys.argv[1], encoding="utf-8"):
    if line.strip():
        scan(line.strip())
