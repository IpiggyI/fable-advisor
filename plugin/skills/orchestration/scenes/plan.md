---
scene: plan
lane: agy
role: advisor
mode: report
mainstay_dial: gemini-4-neon[high]
crux_dial: gemini-4-neon[xhigh]
auto_diff: false
after: Check every [inferred] item against the code before you merge it into your plan; say which points agree, which you adopted, which you ruled out and which remain open.
---
<!-- Prompt structure adapted from agent-cast (MIT License). -->
Draft an independent plan for the objective above. Read the listed files and any code they lead to; do not change anything.

Answer in these sections:

1. **Conclusion:** the approach you recommend, in a few sentences.
2. **Recommendations:** numbered. Mark each `[checked]` when you verified it in the code (give `file:line`) or `[inferred]` when you did not.
3. **Risks:** what can go wrong, and the trigger for each.
4. **For the user to decide:** choices that depend on the user's preference or authority.
5. **Not found:** what you looked for and could not confirm.

In a later round, answer only the new question and say which earlier items it changes.
