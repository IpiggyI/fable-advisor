# Fable Advisor routing profile

This user routing profile was declared on 2026-12-21, anchored to `gpt-6.3-astra`, `haiku`, `sonnet`, `opus`, `fable`, and `gemini-4-neon`. The four Claude names are Claude Code's model aliases: an entry keeps its effort when its alias moves to another model. Re-evaluate an entry when a GPT or Gemini model it involves changes generation. `fable-advisor:orchestration` consumes this profile and owns orchestration behaviour (tier entry, escalation ladder). A running session keeps the old profile until it restarts.

## Tiers and choosing inside a cell

- The two columns are `mainstay` for most everyday work and `crux` for the hard parts. If `crux` fails, hand the task to me. A tier is a set of dials for each role; one model can sit in different tiers at different efforts.
- `›` separates candidates.
- Candidates are ordered by my preference, not by capability; families differ in strengths, so candidates are picked by need.
- A worker is chosen by specialty by default, because Claude is stronger at frontend and GPT at backend: frontend work takes the cell's first Claude candidate, backend work its first GPT candidate. Other worker tasks and the other roles take the first candidate, or a later one when the task falls on its specialty. Other specialties: each family's specialty in the Family specialties table; a different vendor's opinion, which favours a cross-vendor candidate.
- The lane default order is codex lane › claude lane. It applies only when several candidates fit equally well, and when a candidate has to be replaced — a whole lane unavailable, one candidate unavailable, or the codex runner failing to start a model all use this order, never the written order.
- Example raise path (worker): `sonnet[high]` → `gpt-6.3-astra[high]` → me.

## Family specialties

| Family | Specialty |
|---|---|
| Claude | frontend |
| GPT | backend, complex work |
| Gemini | third-party review, planning divergence, UI copy & interaction |

## Advisor mapping

- Reviews go to Gemini, because Claude and GPT orchestrate and write the work. Acceptance shape: `mainstay`, `gemini-4-neon[high]`; `crux`, `gemini-4-neon[xhigh]`, for a high-risk change.
- A change is high-risk when a mistake in it could charge someone the wrong amount, let someone in who should not be, send a message to the wrong recipient, or damage data that cannot be restored from elsewhere. Judge what the change does, wherever the file sits; a change to copy, styling or comments alone is not high-risk.
- Decision shape: `mainstay`, `gemini-4-neon[high]`. A plan that merged a Gemini draft goes to `gpt-6.3-astra[medium]`, since Gemini wrote part of it.
- When the agy lane is unavailable, the reader comes from a vendor that did not write the change: for a self-written or Claude `worker` change, `gpt-6.3-astra[medium]` (`--scene review --model gpt-6.3-astra`), at `crux` `gpt-6.3-astra[high]` (add `--tier crux --effort high`); for a GPT `worker` change, `opus[high]` on the claude lane, at `crux` `opus[xhigh]`. `account_blocked` and `not_logged_in` stop for the user instead ([agy-lane.md](agy-lane.md)).
- One acceptance goes to one reader.
- A verdict that reports low confidence: `crux`.
- Blind dual-track drafts of a complex plan and UI copy & interaction advice go through the agy lane: default `gemini-4-neon[high]`, extremely complex architecture `crux`'s `gemini-4-neon[xhigh]`.

## Session reuse windows

- claude lane in Claude Code (`SendMessage` to a subagent): 1 hour
- codex lane: 1 hour
- agy lane: 1 hour

Each window counts from the lane's last activity. The windows are my reuse policy, not measured cache lifetimes.

## Claude Code candidates

Reach: GPT through the codex runner and Gemini through the agy runner (advisor report mode only), each scene file carrying the default dial of both tiers; Claude through this plugin's agent files, each carrying the cell's first Claude dial ([lanes-claude-code.md](lanes-claude-code.md)).

| Role | `mainstay` | `crux` |
|---|---|---|
| explorer | haiku[high*, xhigh] | sonnet[high*, xhigh] › opus[high*, xhigh] |
| worker | sonnet[high*, xhigh] › gpt-6.3-astra[medium] | opus[medium*, high, xhigh] › gpt-6.3-astra[high*, xhigh] |
| advisor | gemini-4-neon[high] › gpt-6.3-astra[medium] › opus[high] › fable[medium] | gemini-4-neon[xhigh] › gpt-6.3-astra[high*, xhigh] › opus[xhigh] › fable[high*, xhigh] |

