---
scene: check
lane: codex
role: advisor
mode: report
default_tier: mainstay
default_dial: gpt-6.3-astra[medium]
max_rounds: 2
auto_diff: false
after: Fix each confirmed mismatch; if the same problem fails again after this check, stop and give the user the evidence and options.
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
Check the plan or diagnosis above against the code, starting from clean context.

- Verify each factual claim at its source and give `file:line` with a short quote. Mark it confirmed, wrong (with the correct fact) or unverifiable.
- List siblings the plan misses: other entrances, variants, platforms, configuration, documentation.
- For a problem that failed twice, name the cause the evidence supports and the smallest check that would prove it; say when the evidence is not enough.
- List risks with their triggers. Skip style and preference.

=== Round 2 ===: recheck only the items changed since round 1 and the claims they touch. Do not reopen confirmed items.
