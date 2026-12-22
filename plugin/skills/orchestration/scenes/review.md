---
scene: review
lane: agy
role: advisor
mode: report
mainstay_dial: gemini-4-neon[high]
crux_dial: gemini-4-neon[xhigh]
auto_diff: true
after: Grade every finding yourself; only findings you grade blocking go back as rework. If round 2 still has blocking findings, or one spot has blocking findings in two consecutive rounds, follow the Review rounds rule in SKILL.md.
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
Review the change above against its contract. Read the diff and the code around it; the receipt's check results are evidence, so do not rerun them.

The first line is the verdict: `ACCEPT`, `ACCEPT-WITH-REWORK` or `REJECT`. Then list the findings, labelled and written as "Answer" above says.

=== Round 2 ===: an item the author marked as not changed, with a reason, is closed; do not raise it again. Do not report old code the first round did not report. Do not report new `rare` items.
