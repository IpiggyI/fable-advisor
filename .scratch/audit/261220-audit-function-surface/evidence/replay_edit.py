"""Replay of recorded edit-gate denials through the current exempt_path() in plugin/hooks/edit-gate.py.
Usage: replay_edit.py <file-list>, run from the projects directory the list is relative to.
Prints how many denied writes the current exemption rule lets through."""
import collections, importlib.util, json, pathlib, sys

HOOK = pathlib.Path(__file__).resolve().parents[4] / "plugin" / "hooks" / "edit-gate.py"
spec = importlib.util.spec_from_file_location("edit_gate", HOOK)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
EDIT = "fable-advisor edit gate:"
WRITES = ("Edit", "Write", "MultiEdit", "NotebookEdit")

def scan(path, tally):
    launch, calls, seen = None, {}, set()
    try:
        handle = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return
    with handle:
        for raw in handle:
            try:
                record = json.loads(raw)
            except ValueError:
                continue
            if not isinstance(record, dict):
                continue
            cwd = record.get("cwd")
            if launch is None and isinstance(cwd, str) and cwd:
                launch = cwd
            message = record.get("message") if isinstance(record.get("message"), dict) else None
            content = message.get("content") if message else None
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and block.get("name") in WRITES:
                    args = block.get("input") if isinstance(block.get("input"), dict) else {}
                    calls[block.get("id")] = (str(args.get("file_path") or args.get("notebook_path") or ""), cwd)
                elif block.get("type") == "tool_result" and block.get("is_error") is True:
                    text = block.get("content")
                    if isinstance(text, list):
                        text = " ".join(part.get("text", "") for part in text if isinstance(part, dict))
                    call = block.get("tool_use_id")
                    # Transcripts repeat some records; each denied call counts once.
                    if isinstance(text, str) and 0 <= text.find(EDIT) < 80 and call in calls and call not in seen:
                        seen.add(call)
                        target, at = calls[call]
                        tally["exempt_now" if gate.exempt_path(at or launch, target, launch) else "still_gated"] += 1

tally = collections.Counter()
for line in open(sys.argv[1], encoding="utf-8"):
    if line.strip() and "-tmp-fa-e2e" not in line:
        scan(line.strip(), tally)
print(json.dumps(tally))
