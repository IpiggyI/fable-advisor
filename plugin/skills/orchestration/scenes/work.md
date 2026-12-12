---
scene: work
lane: codex
role: worker
mode: implement
default_tier: mainstay
default_dial: gpt-6.3-astra[medium]
max_rounds: 3
auto_diff: false
after: Accept from the receipt's verification results and the path-scoped diff of the contract's files; do not rerun checks that passed.
---
Implement the unit above inside its Files. The runner runs the Verification commands after you finish and records their exit codes and output in the receipt.

- Keep every reserved constraint; report a contract gap instead of working around it.
- Add or update the test that fails when the objective's behaviour is missing.
- Report what changed, the check evidence you saw, and anything left undone.
