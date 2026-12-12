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
from contextlib import suppress
import glob
import hashlib
import json
import os
import shlex
import sys
import time

# Keep in step with MARKER_STALE_MS in scripts/runner-common.mjs.
MARKER_STALE_SEC = 180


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


def main():
    try:
        # The harness writes hook input as UTF-8; the locale encoding (GBK on a
        # Chinese Windows) mis-decodes it and breaks the JSON.
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except Exception:
        print("{}")
        return
    # Harness requires Stop hooks to succeed when already active (avoid re-entry loops).
    if data.get("stop_hook_active"):
        print("{}")
        return
    cwd = data.get("cwd") or os.getcwd()
    pending_dir = os.path.join(cwd, ".fable-advisor", "pending")
    if not os.path.isdir(pending_dir):
        print("{}")
        return
    specs = sorted(glob.glob(os.path.join(pending_dir, "*.json")))
    unmatched = []
    blocked_specs = []
    for spec_path in specs:
        name = os.path.basename(spec_path)
        try:
            with open(spec_path, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
        except OSError:
            unmatched.append((name, name, None))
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
            unmatched.append((name, name + " (no receipt)", None))
            blocked_specs.append(digest)
            continue
        error_class = receipt.get("error_class")
        if error_class != "complete":
            unmatched.append((name, "%s (receipt: %s)" % (name, error_class), error_class))
            blocked_specs.append(digest)
    if unmatched:
        sys.stderr.write(
            "RECEIPT GATE: pending spec(s) without a complete receipt and with no runner in flight: "
            + ", ".join(label for _, label, _ in unmatched)
            + ". " + " ".join(pending_guidance(cwd, name, error_class) for name, _, error_class in unmatched) + " "
            "If the task was re-routed or abandoned, delete the pending spec file "
            "and disclose that to the user before finishing. "
            "If you finish the contract yourself, delete the pending spec file, tell the user, "
            "and run the contract's Verification yourself."
        )
    else:
        print("{}")
    if specs:
        try:
            from telemetry import append_event

            session_id = data.get("session_id")
            append_event("receipt_gate", {
                "session_id": session_id if isinstance(session_id, str) else None,
                "cwd": cwd,
                "decision": "block" if unmatched else "allow",
                "blocked_specs": blocked_specs,
            })
        except (Exception, SystemExit):
            with suppress(OSError):
                if unmatched:
                    sys.stderr.flush()
                separator = b"\n" if unmatched else b""
                os.write(2, separator + b"fable-advisor telemetry append failed\n")
    if unmatched:
        sys.exit(2)


if __name__ == "__main__":
    main()
