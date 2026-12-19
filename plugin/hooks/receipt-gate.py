"""Stop hook: block claiming completion while pending specs lack receipts.

Specs the main agent queues for a lane runner live in <cwd>/.fable-advisor/
pending/. The runner writes a receipt keyed by the spec file's sha256 and
deletes the pending spec on success. While a runner works on a spec it
refreshes <cwd>/.fable-advisor/running/<sha256>.json; a fresh marker means the
lane is in flight, so the stop is allowed and the harness wakes the session when
the backgrounded runner exits. A pending spec with neither a `complete` receipt
nor a fresh marker means the work was neither finished nor consciously
abandoned, so the stop is blocked. Deliberately fail-open on malformed input:
this gate only backstops the main session itself.
"""
import glob
import hashlib
import json
import os
import re
import shlex
import sys
import time

# Keep in step with MARKER_STALE_MS in scripts/runner-common.mjs.
MARKER_STALE_SEC = 180
RUNNER = re.compile(r"(?:dispatch|run-codex|run-agy|run-batch)\.mjs")
CWD_OPTION = re.compile(r'''(?:^|\s)--cwd(?:=|\s+)("[^"]*"|'[^']*'|[^\s;&|]+)''')


def runner_directories(record, cwd):
    message = record.get("message")
    if record.get("type") != "assistant" or not isinstance(message, dict):
        return
    blocks = message.get("content")
    if not isinstance(blocks, list):
        return
    for block in blocks:
        if not isinstance(block, dict) or block.get("type") != "tool_use" or block.get("name") != "Bash":
            continue
        args = block.get("input")
        command = args.get("command") if isinstance(args, dict) else None
        match = RUNNER.search(command) if isinstance(command, str) else None
        if match:
            option = CWD_OPTION.search(command, match.end())
            if option:
                target = option[1].strip("\"'")
                # A shell expansion such as "$(pwd)" resolves in the shell, so the record's cwd stands in for it.
                if "$" in target or "`" in target:
                    if cwd:
                        yield cwd
                elif cwd or os.path.isabs(target):
                    yield os.path.join(cwd or "", target)
            elif cwd:
                yield cwd


def transcript_roots(transcript):
    launch = None
    for line in transcript:
        runner = RUNNER.search(line)
        if not runner and (launch or '"cwd"' not in line):
            continue
        try:
            record = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if not isinstance(record, dict):
            continue
        cwd = record.get("cwd")
        if not isinstance(cwd, str):
            cwd = None
        if not launch and cwd:
            launch = cwd
            yield cwd
        if runner:
            yield from runner_directories(record, cwd)


def search_roots(cwd, path):
    roots = [cwd]
    if isinstance(path, str) and path:
        try:
            with open(path, encoding="utf-8", errors="replace") as transcript:
                roots += list(transcript_roots(transcript))
        except (OSError, ValueError):
            return [cwd]
    unique = {}
    for root in roots:
        if "\0" not in root:
            unique.setdefault(os.path.normcase(os.path.realpath(root)), root)
    return unique.values()


def runner_in_flight(cwd, digest):
    marker = os.path.join(cwd, ".fable-advisor", "running", digest + ".json")
    try:
        return time.time() - os.path.getmtime(marker) < MARKER_STALE_SEC
    except OSError:
        return False


def runner_command(cwd, name):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = os.path.join(cwd, ".fable-advisor", "pending", name)
    script = "run-codex.mjs"
    try:
        with open(spec, encoding="utf-8") as f:
            value = json.load(f)
        if isinstance(value, dict):
            if value.get("lane") == "agy" or str(value.get("model", "")).startswith("gemini-"):
                script = "run-agy.mjs"
    except Exception:
        script = "run-codex.mjs"
    runner = os.path.join(root, "scripts", script)
    spec = shlex.quote(".fable-advisor/pending/" + name)
    quoted = ['"' + path.replace("\\", "\\\\").replace('"', '\\"').replace("$", "\\$").replace("`", "\\`") + '"'
              for path in (runner, cwd)]
    return "node %s --spec %s --cwd %s" % (quoted[0], spec, quoted[1])


def pending_guidance(cwd, name, error_class):
    if error_class in ("account_blocked", "not_logged_in"):
        problem = ("The agy account is blocked. Do not retry or switch candidates."
                   if error_class == "account_blocked" else "The user must sign in to agy. Do not retry.")
        return "%s %s Tell the user immediately and delete the pending spec." % (name, problem)
    command = runner_command(cwd, name)
    if error_class == "cooldown":
        return "%s is cooling down. Wait for cooldown to end or explicitly pass `%s --force`." % (name, command)
    return "Run the runner `%s` as a background Bash call, then end the turn; the harness wakes the session when it exits." % command


def pending_specs(cwd):
    pending_dir = os.path.join(cwd, ".fable-advisor", "pending")
    specs = sorted(glob.glob(os.path.join(glob.escape(pending_dir), "*.json")))
    for spec_path in specs:
        name = os.path.basename(spec_path)
        try:
            with open(spec_path, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
        except OSError:
            yield cwd, name, name, None
            continue
        if runner_in_flight(cwd, digest):
            continue
        receipt_path = os.path.join(cwd, ".fable-advisor", "receipts", digest + ".json")
        try:
            with open(receipt_path, encoding="utf-8") as f:
                receipt = json.load(f)
            if not isinstance(receipt, dict):
                raise ValueError("receipt must be an object")
        except (OSError, ValueError):
            yield cwd, name, name + " (no receipt)", None
            continue
        error_class = receipt.get("error_class")
        if error_class != "complete":
            yield cwd, name, "%s (receipt: %s)" % (name, error_class), error_class


def main():
    try:
        # The harness sends UTF-8 even when the Windows locale uses GBK.
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        if data.get("stop_hook_active"):
            print("{}")
            return
        roots = search_roots(data.get("cwd") or os.getcwd(), data.get("transcript_path"))
        unmatched = [spec for root in roots for spec in pending_specs(root)]
    except Exception:
        print("{}")
        return
    if unmatched:
        sys.stderr.write(
            "RECEIPT GATE: pending spec(s) without a complete receipt and with no runner in flight: "
            + ", ".join(label for _, _, label, _ in unmatched)
            + ". " + " ".join(pending_guidance(cwd, name, error_class)
                              for cwd, name, _, error_class in unmatched) + " "
            "If the task was re-routed or abandoned, delete the pending spec file "
            "and disclose that to the user before finishing. "
            "If you finish the contract yourself, delete the pending spec file, tell the user, "
            "and run the contract's Verification yourself."
        )
    else:
        print("{}")
    if unmatched:
        sys.exit(2)


if __name__ == "__main__":
    main()
