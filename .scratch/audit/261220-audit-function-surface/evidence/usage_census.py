"""Count plugin role dispatches and runner invocations in main-session transcripts.
Usage: usage_census.py <file-list>. Prints one JSON line per call."""
import json, re, sys
RUN = re.compile(r"""^(?:\(\s*)?(?:[A-Za-z_]\w*=\S*\s+)*(?:cmd(?:\.exe)?\s+/c\s+["']?)?(?:nohup\s+|timeout\s+\S+\s+)?node(?:\.exe)?\s+(?:--\S+\s+)*"""
                 r"""(?:"[^"\n]*?|'[^'\n]*?|\S*?)(dispatch|run-codex|run-agy|run-batch)\.mjs""")
SCENE = re.compile(r"--scene[ =]+([a-z-]+)")
HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?")

def runner_call(command):
    """Return (script, scene) for the first shell line that starts a runner. A command that only names a script does not count."""
    end = None
    for line in re.sub(r"\\\n\s*", " ", command).split("\n"):
        if end:
            if line.strip() == end:
                end = None
            continue
        for part in re.split(r"&&|\|\||;", line):
            match = RUN.search(part.strip())
            if match and "--help" not in part and "--check" not in part:
                scene = SCENE.search(part)
                return match.group(1), scene.group(1) if scene else None
        here = HEREDOC.search(line)
        if here:
            end = here.group(1)
    return None

def scan(path):
    if "/subagents/" in path:
        return
    project = path.split("/projects/", 1)[-1].split("/", 1)[0] if "/projects/" in path else path.lstrip("./").split("/", 1)[0]
    seen, denied, rows = set(), set(), []
    try:
        handle = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return
    with handle:
        for raw in handle:
            if '"tool_use"' not in raw and '"tool_result"' not in raw:
                continue
            try:
                record = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(record, dict) or record.get("type") not in ("assistant", "user"):
                continue
            message = record.get("message") if isinstance(record.get("message"), dict) else None
            content = message.get("content") if message else None
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_result" and block.get("is_error") is True:
                    denied.add(block.get("tool_use_id"))
                if block.get("type") != "tool_use" or block.get("id") in seen:
                    continue
                seen.add(block.get("id"))
                args = block.get("input") if isinstance(block.get("input"), dict) else {}
                if block.get("name") == "Agent" and str(args.get("subagent_type", "")).startswith("fable-advisor:"):
                    rows.append((block["id"], {"what": "agent", "role": args["subagent_type"].split(":", 1)[1].split("-")[0],
                                               "model": args.get("model")}, record.get("timestamp")))
                elif block.get("name") in ("Bash", "PowerShell"):
                    call = runner_call(str(args.get("command") or ""))
                    if call:
                        rows.append((block["id"], {"what": "runner", "script": call[0], "scene": call[1]}, record.get("timestamp")))
    for call_id, row, stamp in rows:
        print(json.dumps(dict(row, project=project, file=path.rsplit("/", 1)[-1][:8], ts=stamp, error=call_id in denied)))

for line in open(sys.argv[1], encoding="utf-8"):
    if line.strip():
        scan(line.strip())
