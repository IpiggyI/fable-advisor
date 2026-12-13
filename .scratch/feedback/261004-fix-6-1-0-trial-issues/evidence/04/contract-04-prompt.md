c04 route gate hook

**Posture.** You own the deliverables inside this contract's Files; machine-level "the architect never touches deliverables / always delegate" rules do not apply to this task, and splitting the work and dispatching your own subagents is your call. A review of your own diff, yours or a subagent's, is self-check; on a contract you judge high-risk it may be an independent acceptance pass. Re-verify its findings with the narrowest check, report them with their evidence, and leave acceptance to the caller. Constraints' reserved operations still bind you and any subagent you spawn; when a step needs one, report it under GAPS with your evidence instead of performing it or claiming the check passed. The target repo's conventions do apply.

**Gaps.** A contract gap (unclear expected behaviour, conflicting requirements, a reserved item you would have to change, no way to tell what passes) goes under GAPS: finish what it does not block, then stop. An open implementation choice is never a gap.

**Verification.** A contract's check list has one executor. When the Verification section says the runner runs it after you exit, do not run that list again to close; run what you need to reach a state you believe passes. When nothing says so, the list is yours: run it once at the end. While you work, run the narrowest check that answers your question, such as one test file. A costly check wider than your change (the full suite, a browser or end-to-end suite, a full build or package, a slow whole-project type check) belongs to the caller's batch unless your list names it; your subagents do not run it either.

**Report.** End with `WORKER REPORT` (OBJECTIVE / CHANGES / VERIFIED / GAPS), under 30 lines, no diff bodies, the actual output of the checks you ran.


# Objective

Add a PreToolUse route gate for Claude Code: plugin/hooks/route-gate.py, registered in plugin/hooks/hooks.json, with tests in tests/test_route_gate.py. Background (Chinese, read-only): ~/develop/personal/GitHub/fable-advisor/.scratch/trial-6-1-0-feedback/spec.md section D2 (rules 1 to 8, the coverage gaps, the host facts). Host samples from Claude Code 2.1.287 (read-only): ~/develop/personal/GitHub/fable-advisor/.scratch/trial-6-1-0-feedback/evidence/phase0/ — hook-run*.jsonl are raw hook inputs; subagents/ holds meta.json files and summaries of subagent assistant records; main-*-assistant-records.json summarize main-session assistant records. Everything binding is restated here.

A. Registration. hooks.json gains a PreToolUse entry with matcher `Agent|SendMessage`. Its command finds Python the same way the Stop entry does (py, python3, python); with no Python it writes one line to stderr and exits 0 (fail open). Keep the Stop entry unchanged; the top-level description covers both hooks.

B. Input and output. The hook reads one JSON object from stdin (`tool_name`, `tool_input`, `transcript_path`, `session_id`, `cwd` and others; see the samples). To deny it prints {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "<reason>"}} and exits 0. To allow it prints nothing and exits 0. It never uses `ask`. Unparseable stdin, an unreadable or unparseable profile, an unreadable agent file, and any unexpected error deny with a reason naming the cause.

C. Scope. `Agent` whose `subagent_type` starts with `fable-advisor:` is checked (E); any other `subagent_type` is allowed. `SendMessage` follows F. Every other tool is allowed.

D. Shared inputs.
- Plugin root: env CLAUDE_PLUGIN_ROOT, else the parent of the script's directory.
- Profile: <root>/skills/orchestration/routing-profile.md. The Claude Code table is the role table (header row `| Role | `mainstay` | `crux` | `rescue` |`) under the heading `## Claude Code candidates`. A cell lists candidates separated by ` › `; a candidate is `model[e1*, e2]`, which expands to the dials `model[e1]` and `model[e2]` (`*` stripped), or a bare `model`, which is a dial without effort. Keep parsing a pure function (text in, table out), separate from the checks and from file reading. A later contract compares its output with `node plugin/scripts/routing-profile.mjs --dump <profile>` (key `claude_code`: role → tier → sorted dial list), so expose the parse result in that shape.
- Agent file: <root>/agents/<name>.md for `fable-advisor:<name>`. Role is the part of <name> before the first `-` (explorer, worker, advisor); effort is the frontmatter `effort:` value.
- Session model: `message.model` of the last record with "type": "assistant" in the file at `transcript_path`. It can be missing: at PreToolUse time the current message is not yet in the file, and a session's first message has no assistant record. Transcripts reach tens of megabytes; read from the end of the file.
- Normalizing a model id: lowercase; drop a leading `claude-`; drop a trailing bracket suffix such as `[1m]`; drop a trailing `-YYYYMMDD` date. `claude-haiku-4-5-20251001` becomes `haiku-4-5`.
- Dial: `model[effort]`. A model that appears without brackets in the Claude Code table is written bare (today `haiku-4-5`).

E. Agent checks.
1. `name` present in tool_input: deny, because `name` makes the agent file's effort ineffective.
2. Route line: the first line of `prompt` is `Route: role=<role> tier=<tier> dial=<dial>`, optionally followed by ` basis=<kind> ref=<text to end of line>`. Fields come in this order, separated by single spaces; `ref` takes the rest of the line and must be non-empty. Missing or malformed: deny.
3. Role: the route's role equals the agent file's role.
4. Model.
   - When CLAUDE_CODE_SUBAGENT_MODEL_FORCE is truthy (`1`, `true`, `yes`, `on`; case-insensitive, trimmed), ignore tool_input `model`: the model is CLAUDE_CODE_SUBAGENT_MODEL when it is set, non-empty and not `inherit`, else the session model (unreadable: deny).
   - Otherwise tool_input `model` is required; missing: deny.
   - Resolving an alias (`haiku`, `sonnet`, `opus`, `fable`): (a) when the session model is known and its normalized id starts with `<alias>-`, the session model; (b) else ANTHROPIC_DEFAULT_<ALIAS>_MODEL when set; (c) else the anchor: haiku-4-5, sonnet-5-5, opus-5-5, fable-5-1. A value that is not an alias is taken as a model id. Normalize the result.
   - Host facts behind this order, verified on Claude Code 2.1.287: a per-dispatch `model` wins over CLAUDE_CODE_SUBAGENT_MODEL; under FORCE the host removes the `model` parameter and runs CLAUDE_CODE_SUBAGENT_MODEL; an alias in the session model's family runs the session model.
5. Dial: from the model and the agent file's effort, bare for a model without brackets in the table. The route's dial equals it; otherwise deny and state the derived dial.
6. Tier.
   - `mainstay`, `crux`, `rescue`: the derived dial is in the Claude Code cell (role, tier); otherwise deny and list that cell's legal dials.
   - `same-model`: only for `worker-*` agent files. Basis kind `same-model` with a non-empty ref. The derived model equals the normalized session model; an unreadable session model: deny. No cell check.
   - Any other tier: deny.
7. Basis. Above mainstay it is required. Allowed kinds: worker or explorer at crux: key-difficulty, failure, user-declaration; at rescue: failure, user-declaration. Advisor at crux: low-confidence, user-declaration; at rescue: user-declaration. At mainstay a basis is optional; when present its kind is one of key-difficulty, failure, user-declaration, low-confidence. The gate checks presence and form, never truth.

F. SendMessage.
1. `message` empty or absent with `notify_when_idle` true: allow (a subscription, not a dispatch). The host also adds `content`, a truncated preview; always read `message`.
2. Target lookup: <transcript_path without .jsonl>/subagents/agent-<to>.meta.json.
   - Found, `agentType` starts with `fable-advisor:`: check as in 3.
   - Found with another agentType: allow.
   - Not found and `to` is `a` followed by 16 lowercase hex digits: deny, naming the missing record.
   - Not found otherwise (a name, `main`, another session): allow.
3. The route line is the first line of `message`; a non-string `message` to a role-pool target: deny. The role equals the target agent file's role. The dial equals the target's actual dial: the normalized `message.model` and the `effort` of the last assistant record in agent-<to>.jsonl (bare when the record has no `effort` or the model is written bare in the table). With no assistant record yet, derive it from the meta.json `model` and the agent file as in E4 and E5; a meta.json without `model` derives as under FORCE. Tier and basis as in E6 and E7.
4. A SendMessage deny reason states the target's dial so the caller can copy it into the route line.

G. Every deny reason starts with `fable-advisor route gate:` and says what is missing or wrong. When the dial or tier is at fault it lists the legal dials of that (role, tier).

H. Tests in tests/test_route_gate.py, self-contained (no reads from .scratch at test time), in the style of tests/test_receipt_gate.py. Build fixtures in a temp dir shaped like the samples (a plugin root with agent files and a profile, a transcript, a subagents dir), run the hook as a subprocess with a controlled environment (clear the model variables), and assert allow (empty stdout, exit 0) or deny (permissionDecision deny plus a reason fragment). Cases:
- Agent: legal mainstay route; legal crux route with basis; missing route line; malformed route; `name` present; no `model`; role mismatch; dial mismatch; dial outside the cell; basis missing at crux; disallowed kind (advisor at rescue with kind failure); ANTHROPIC_DEFAULT_SONNET_MODEL redirecting to a model outside the profile: deny; family rule (session model claude-sonnet-4-5-20250929 and alias sonnet derive sonnet-4-5: deny); FORCE with CLAUDE_CODE_SUBAGENT_MODEL=sonnet and no `model` derives sonnet-5-5; same-model legal; same-model on an explorer: deny; same-model with a model other than the session model: deny; same-model with no assistant record: deny; a non-role-pool subagent_type: allow.
- SendMessage: route matching the target's last assistant record: allow; missing route: deny; target with no assistant record (meta.json fallback): allow; unknown agentId: deny; name target: allow; `main`: allow; subscription only: allow; non-role-pool target: allow.
- Unreadable profile: deny. TaskStop: allow.
- hooks.json has the PreToolUse entry with matcher `Agent|SendMessage` whose command names route-gate.py.
- Mutation check: disable the cell check, name the test that fails, restore it, and say so in the report.

# Files

- plugin/hooks/route-gate.py
- plugin/hooks/hooks.json
- tests/test_route_gate.py

# Interfaces

Fixed elsewhere and used as is: the route line grammar and basis kinds above (the doctrine text and both runners use them); the profile grammar, also parsed by plugin/scripts/routing-profile.mjs from another contract; agent file names and frontmatter under plugin/agents/; the host's hook input and output shapes per the samples; the Stop entry and plugin/hooks/receipt-gate.py.

# Constraints

Edit only the Files. Do not edit the routing profile, agent files, runners, skill docs, other tests, CONTEXT.md or ADRs. Python 3 standard library only. Shipped-text wording (AGENTS.md, 'Wording of shipped text'): code comments and deny reasons state settled rules; no history, version numbers or dates. Comment only where the code needs it, in the style of plugin/hooks/receipt-gate.py. Do not commit, stage or create branches.

# Verification

```bash
python3 tests/test_route_gate.py
python3 tests/test_receipt_gate.py
python3 tests/test_shipped_wording.py
python3 -c "import json; d=json.load(open('plugin/hooks/hooks.json')); e=d['hooks']['PreToolUse'][0]; assert e['matcher']=='Agent|SendMessage' and 'route-gate.py' in e['hooks'][0]['command']; assert 'Stop' in d['hooks']"
```

The runner runs these commands itself after you exit and records their exit codes and output in the receipt; a non-zero exit is your failure. Run what you need while you work; do not repeat this list as a closing step.
