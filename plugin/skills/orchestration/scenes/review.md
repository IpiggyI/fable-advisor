---
scene: review
lane: codex
role: advisor
mode: report
default_tier: mainstay
default_dial: gpt-6.3-astra[medium]
max_rounds: 2
auto_diff: true
after: Send only blocking findings back as rework; if round 2 still has blocking findings, give the user the findings and the options.
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
Review the change above against its contract. Read the diff and the code around it; the receipt's check results are evidence, so do not rerun them.

The first line is the verdict: `ACCEPT`, `ACCEPT-WITH-REWORK` or `REJECT`. Then list findings, each starting with `blocking` or `suggestion` and giving `file:line`.

A finding is `blocking` only when it names a concrete trigger path (which input, which state, which steps) and its consequence is one of these: a violated acceptance criterion or reserved constraint; missing verification the contract requires; data lost or corrupted; a wrong computed result; privilege escalation or an authentication bypass; a wrong external side effect; a crash or a failed release. Everything else is a `suggestion`.

=== Round 2 ===: an item the author marked as not changed, with a reason, is closed; do not raise it again. Do not report old code the first round did not report. Do not report low-risk items.
