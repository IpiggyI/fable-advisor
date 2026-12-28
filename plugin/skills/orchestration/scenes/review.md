---
scene: review
lane: codex
role: advisor
mode: report
mainstay_dial: astra[high]
crux_dial: astra[high]
auto_diff: true
after: Check every finding against the code and grade it yourself; only findings you grade blocking are fixed or sent back. If round 2 still has blocking findings, stop and give the user them and the options (accept, continue, change the plan). Gemini can run commands, so check git status after a Gemini review.
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
Review the change above against its contract. Read the diff and the code around it; the receipt's check results are evidence, so do not rerun them.

The first line is the verdict: `ACCEPT`, `ACCEPT-WITH-REWORK` or `REJECT`. Then list the findings.

## Findings

For a review of a change: keep the answer under 300 words, with the reasoning and the deciding risk or hunks. Each finding gives `file:line`, its concrete trigger path (which input, which state, which steps), what a real user meets, and whether that precondition is common. It carries one label, graded by how real users meet it: `blocking`, `suggestion` or `rare` (in Chinese 阻断, 建议, 罕见).

- `blocking`: under common use, its consequence is one of these: a violated acceptance criterion or reserved constraint; verification the contract requires is missing; data lost or corrupted; a value the code computes wrong; privilege escalation or an authentication bypass; a credential or another user's data leaked; a wrong external side effect (a message sent, data written to an external system); a crash or a failed release.
- `rare`: it needs a rare configuration, extreme concurrent timing, an environment broken mid-run or an unsupported platform. It is listed, never fixed.
- `suggestion`: every other finding, structure and quality notes included. It gets no rework ticket and starts no further round.

A concrete use case the contract names explicitly counts as common use. A special input derived from a broad promise is graded by whether real users can reach it. Five consequences are `blocking` however rare the trigger: privilege escalation or an authentication bypass, a credential or another user's data leaked, unrecoverable loss or corruption of user data, a billing error, and an unapproved irreversible external write. A verification command the contract lists that did not run is `blocking` without the frequency test; a finding that tests cover too little takes the test. Label a `rare` finding exactly `rare` and put it under a heading `Rare`; neither contains blocking, suggestion, 阻断 or 建议. With only `suggestion` and `rare` findings the verdict is `ACCEPT`, those findings appended; any `blocking` finding rules out `ACCEPT`, and the verdict is then `ACCEPT-WITH-REWORK` or `REJECT`.

=== Round 2 ===: an item the author marked as not changed, with a reason, is closed; do not raise it again. Do not report old code the first round did not report. Do not report new `rare` items.
