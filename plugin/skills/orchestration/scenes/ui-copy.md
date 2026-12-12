---
scene: ui-copy
lane: agy
role: advisor
mode: report
default_tier: mainstay
default_dial: gemini-4-neon[high]
max_rounds: 2
auto_diff: false
after: Check each suggestion against the page's real behaviour before adopting it; keep the ones that hold.
---
Review the page copy and interaction flow described above for the people it serves and the task it helps them finish. Read the listed files for the real behaviour; do not change anything.

For each problem give:

- where it is (screen, element or `file:line`);
- what a user would misunderstand or fail to do, and why;
- replacement copy or a changed step, written in the page's own language.

Cover the order of steps, labels and buttons, empty, guidance and error states, and wording that promises behaviour the page does not have. Skip pure styling. End with the three changes that matter most.
