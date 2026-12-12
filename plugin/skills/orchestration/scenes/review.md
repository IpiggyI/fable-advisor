---
scene: review
lane: codex
role: advisor
mode: report
default_tier: mainstay
default_dial: gpt-6.3-astra[medium]
max_rounds: 2
auto_diff: true
after: Grade every finding yourself; only findings you grade blocking go back as rework. If round 2 still has blocking findings, or one spot has blocking findings in two consecutive rounds, follow the Review rounds rule in SKILL.md.
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
Review the change above against its contract. Read the diff and the code around it; the receipt's check results are evidence, so do not rerun them.

The first line is the verdict: `ACCEPT`, `ACCEPT-WITH-REWORK` or `REJECT`. Then list findings, each labelled `blocking`, `suggestion` or `rare` and giving `file:line`, the trigger path, what a real user meets and whether its precondition is common; put `rare` findings under a heading `Rare`.

=== Round 2 ===: an item the author marked as not changed, with a reason, is closed; do not raise it again. Do not report old code the first round did not report. Do not report new `rare` items.
