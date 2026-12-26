---
scene: review
lane: codex
role: advisor
mode: report
mainstay_dial: gpt-6.3-astra[high]
crux_dial: gpt-6.3-astra[high]
auto_diff: true
after: Check every finding against the code and grade it yourself; only findings you grade blocking are fixed or sent back. If round 2 still has blocking findings, stop and give the user them and the options (accept, continue, change the plan). Gemini can run commands, so check git status after a Gemini review.
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
Review the change above against its contract. Read the diff and the code around it; the receipt's check results are evidence, so do not rerun them.

The first line is the verdict: `ACCEPT`, `ACCEPT-WITH-REWORK` or `REJECT`. Then list the findings, labelled and written as "Answer" above says.

=== Round 2 ===: an item the author marked as not changed, with a reason, is closed; do not raise it again. Do not report old code the first round did not report. Do not report new `rare` items.
