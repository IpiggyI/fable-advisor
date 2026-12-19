"""Replay main-thread Edit/Write calls of past sessions through an edit-gate.py.

Usage (WSL; pass every transcript root to include):
  python3 replay_edit_gate.py --gate <edit-gate.py> --root ~/.claude/projects [--root <windows root>]

Each write is evaluated against the transcript as it stood before the write's
assistant message. The transcript is served from memory through a module-level
`open` override, so the gate module must read transcripts with the builtin
`open`. Three evaluations per write, each with an empty temporary HOME:
  exempt  - prefix with every assistant text block emptied: allow means the path
            is exempt or a plan approval covers it
  merit   - the real prefix: deny means no qualifying judgment
  actual  - the real prefix with a HOME kept for the whole session, which
            reproduces a per-message deny-once lock when the gate has one
Only counts are printed; transcripts stay where they are.
"""
import argparse, collections, glob, importlib.util, io, json, os, tempfile

WRITE = {"Edit": "file_path", "Write": "file_path", "MultiEdit": "file_path", "NotebookEdit": "notebook_path"}
SKIP = ("2665bf7e", "343f4275", "25bdd2d8", "d893b5b7", "9c9221f8", "ba02103f")


def load_gate(path, files):
    spec = importlib.util.spec_from_file_location("gate", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    real_open = open

    def fake_open(target, mode="r", *args, **kwargs):
        if target in files:
            data = files[target]
            return io.BytesIO(data) if "b" in mode else io.TextIOWrapper(io.BytesIO(data), encoding="utf-8")
        return real_open(target, mode, *args, **kwargs)

    module.open = fake_open
    return module


def strip_text(raw):
    record = json.loads(raw)
    for block in (record.get("message") or {}).get("content") or []:
        if isinstance(block, dict) and block.get("type") == "text":
            block["text"] = ""
    return json.dumps(record).encode() + b"\n"


def evaluate(gate, files, payload, prefix, home):
    files[payload["transcript_path"]] = prefix
    os.environ["HOME"] = home
    result = gate.evaluate(payload)
    return "deny" if result.get("hookSpecificOutput", {}).get("permissionDecision") == "deny" else "allow"


def sessions(roots, since, until):
    for root in roots:
        for path in glob.glob(os.path.join(os.path.expanduser(root), "*", "*.jsonl")):
            if os.path.basename(path).startswith(SKIP) or os.path.getmtime(path) < 1797107722:
                continue
            with open(path, "rb") as handle:
                lines = handle.readlines()
            records = []
            for line in lines:
                try:
                    records.append(json.loads(line))
                except ValueError:
                    records.append({})
            stamps = [r.get("timestamp") for r in records if r.get("timestamp")]
            entry = {r.get("entrypoint") for r in records if r.get("entrypoint")}
            if stamps and since <= stamps[0] < until and "cli" in entry:
                yield path, lines, records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate", required=True)
    parser.add_argument("--root", action="append", required=True)
    parser.add_argument("--since", default="2026-12-12T20:35:22Z")
    parser.add_argument("--until", default="2026-12-19T16:15:23Z")
    args = parser.parse_args()
    os.environ["CLAUDE_CODE_ENTRYPOINT"] = "cli"
    files = {}
    gate = load_gate(os.path.abspath(args.gate), files)
    totals, per_session, count = collections.Counter(), collections.Counter(), 0
    with tempfile.TemporaryDirectory() as scratch:
        for path, lines, records in sessions(args.root, args.since, args.until):
            count += 1
            session_home = tempfile.mkdtemp(dir=scratch)
            sid = os.path.basename(path)[:8]
            for index, record in enumerate(records):
                if record.get("type") != "assistant" or record.get("isSidechain") or (record.get("timestamp") or "") < args.since:
                    continue
                message = record.get("message") or {}
                for block in message.get("content") or []:
                    if not (isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") in WRITE):
                        continue
                    keep = [i for i in range(index) if not (records[i].get("type") == "assistant"
                            and (records[i].get("message") or {}).get("id") == message.get("id"))]
                    prefix = b"".join(lines[i] for i in keep)
                    stripped = b"".join(strip_text(lines[i]) if records[i].get("type") == "assistant" else lines[i] for i in keep)
                    payload = {"tool_name": block["name"], "tool_input": block.get("input") or {}, "cwd": record.get("cwd") or "",
                               "transcript_path": "replay:" + sid, "session_id": record.get("sessionId") or sid,
                               "tool_use_id": block.get("id") or "x"}
                    try:
                        exempt = evaluate(gate, files, payload, stripped, tempfile.mkdtemp(dir=scratch)) == "allow"
                        if exempt:
                            totals["exempt or approved"] += 1
                            continue
                        merit = evaluate(gate, files, payload, prefix, tempfile.mkdtemp(dir=scratch))
                        actual = evaluate(gate, files, payload, prefix, session_home)
                    except Exception as error:
                        totals["error " + type(error).__name__] += 1
                        continue
                    totals["checked"] += 1
                    totals["qualifies" if merit == "allow" else "lacks judgment"] += 1
                    totals["denied" if actual == "deny" else "allowed"] += 1
                    if merit == "deny" and actual == "allow":
                        totals["allowed only by a lock"] += 1
                        per_session[sid] += 1
    print("sessions:", count)
    print(dict(totals))
    print("lock-passed writes by session:", dict(per_session.most_common()))


if __name__ == "__main__":
    main()
