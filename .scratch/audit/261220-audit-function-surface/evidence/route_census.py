"""Census of fable-advisor route-gate denials in Claude Code transcripts.
Usage: route_census.py <file-list>   (one transcript path per line)
Prints one JSON line per denial: reason bucket, denied call, next role-pool call."""
import json, re, sys

MARK = "fable-advisor route gate:"
BUCKETS = [
    ("route_line_missing", r"route line is missing"),
    ("route_line_position", r"not on the first line"),
    ("route_line_malformed", r"route line is malformed"),
    ("name_set", r"name is set"),
    ("model_missing", r"model is required|model is not a string|model is empty"),
    ("role_mismatch", r"route role \S+ does not match agent role"),
    ("dial_mismatch", r"route dial \S+ does not match (derived|the target) dial"),
    ("dial_outside_cell", r"(derived|target) dial \S+ is outside"),
    ("basis_required", r"basis is required"),
    ("basis_kind", r"basis kind \S+ is not allowed|set basis=same-model"),
    ("basis_ref_empty", r"basis ref is empty"),
    ("same_model", r"same-model"),
    ("session_model", r"session model unavailable"),
    ("tier_invalid", r"set tier to|no Claude Code cell"),
    ("profile_or_agent_file", r"routing profile|agent file|agent name is invalid"),
    ("target_record", r"target record|subagent transcript|subagent assistant record"),
    ("bash_polling", r"in the foreground, or use the runner command alone"),
    ("stdin", r"stdin is not"),
]

def bucket(reason):
    for name, pattern in BUCKETS:
        if re.search(pattern, reason):
            return name
    return "other"

def first_line(text):
    return (text or "").splitlines()[0][:160] if isinstance(text, str) and text else ""

def call_summary(name, args):
    if not isinstance(args, dict):
        return {"tool": name}
    if name == "Agent":
        return {"tool": name, "type": args.get("subagent_type"), "model": args.get("model"),
                "named": "name" in args, "line1": first_line(args.get("prompt"))}
    if name == "SendMessage":
        return {"tool": name, "to": str(args.get("to"))[:20], "line1": first_line(args.get("message"))}
    return {"tool": name, "cmd": str(args.get("command"))[:120]}

def scan(path):
    calls, order, denied = {}, [], {}
    try:
        handle = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return
    with handle:
        for raw in handle:
            if '"tool_use"' not in raw and MARK not in raw:
                continue
            try:
                record = json.loads(raw)
            except ValueError:
                continue
            message = record.get("message") if isinstance(record, dict) else None
            content = message.get("content") if isinstance(message, dict) else None
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and block.get("name") in ("Agent", "SendMessage", "Bash", "Task"):
                    if block.get("id") not in calls:
                        calls[block["id"]] = (block["name"], block.get("input"), record.get("timestamp"))
                        order.append(block["id"])
                elif block.get("type") == "tool_result":
                    text = block.get("content")
                    if isinstance(text, list):
                        text = " ".join(part.get("text", "") for part in text if isinstance(part, dict))
                    if (isinstance(text, str) and block.get("is_error") is True and 0 <= text.find(MARK) < 80
                            and block.get("tool_use_id") in calls):
                        denied.setdefault(block["tool_use_id"], text.split(MARK, 1)[1].strip()[:400])
    for index, call_id in enumerate(order):
        if call_id not in denied:
            continue
        name, args, stamp = calls[call_id]
        following = None
        for later in order[index + 1:]:
            later_name, later_args, _ = calls[later]
            if later_name in ("Agent", "SendMessage", "Task"):
                following = dict(call_summary(later_name, later_args), denied=later in denied)
                break
        print(json.dumps({"project": path.split("/projects/", 1)[-1].split("/", 1)[0] if "/projects/" in path else path.lstrip("./").split("/", 1)[0], "file": path.rsplit("/", 1)[-1][:8], "sub": "/subagents/" in path, "ts": stamp,
                          "bucket": bucket(denied[call_id]), "reason": denied[call_id][:230],
                          "call": call_summary(name, args), "next": following}, ensure_ascii=False))

for line in open(sys.argv[1], encoding="utf-8"):
    if line.strip():
        scan(line.strip())
