# Fable Advisor routing profile

This user routing profile was declared on 2026-12-19, anchored to `gpt-6.3-astra`, `haiku-5-5`, `sonnet-5-5`, `opus-5-5`, `fable-5-2`, and `gemini-4-neon`. Re-evaluate an entry when any model it involves changes generation. `fable-advisor:orchestration` consumes this profile and owns orchestration behaviour (tier entry, escalation ladder). A running session keeps the old profile until it restarts.

## Tiers and choosing inside a cell

- The two columns are `mainstay` for most everyday work and `crux` for the hard parts. If `crux` fails, hand the task to me. A tier is a set of dials for each role; one model can sit in different tiers at different efforts.
- `›` separates candidates.
- Candidates are ordered by my preference, not by capability; families differ in strengths, so candidates are picked by need.
- A worker is chosen by specialty by default, because Claude is stronger at frontend and GPT at backend: frontend work takes the cell's first Claude candidate, backend work its first GPT candidate. Other worker tasks and the other roles take the first candidate, or a later one when the task falls on its specialty. Other specialties: each family's specialty in the Family specialties table; a different vendor's opinion, which favours a cross-vendor candidate.
- The lane default order is codex lane › claude lane. It applies only when several candidates fit equally well, and when a candidate has to be replaced — a whole lane unavailable, one candidate unavailable, or the codex runner failing to start a model all use this order, never the written order.
- Example raise path (worker): `sonnet-5-5[high]` → `gpt-6.3-astra[high]` → me.

## Family specialties

| Family | Specialty |
|---|---|
| Claude | frontend |
| GPT | backend, complex work |
| Gemini | planning divergence, UI copy & interaction |

## Advisor mapping

- Code acceptance and cross-vendor deliverable review never use the agy lane, so one code acceptance never goes to both GPT and Gemini. Acceptance shape for a self-written or Claude `worker` change: `mainstay`, `gpt-6.3-astra[medium]`; for a GPT `worker` change: `mainstay`, `opus-5-5[medium]` on the claude lane.
- When the diff touches files concerning money or billing, permissions and login, sending messages externally, or critical data writes or data migration, the acceptance shape uses `crux`: `gpt-6.3-astra[high]` for a self-written or Claude `worker` change, `opus-5-5[xhigh]` for a GPT `worker` change.
- Decision shape: `mainstay`, `gpt-6.3-astra[medium]`.
- A verdict that reports low confidence: `crux`.
- Blind dual-track drafts of a complex plan and UI copy & interaction advice go through the agy lane: default `gemini-4-neon[high]`, extremely complex architecture `crux`'s `gemini-4-neon[xhigh]`.

## Session reuse windows

- claude lane in Claude Code (`SendMessage` to a subagent): 1 hour
- codex lane: 1 hour
- agy lane: 1 hour

Each window counts from the lane's last activity. The windows are my reuse policy, not measured cache lifetimes.

## Claude Code candidates

Reach: GPT through the codex runner (spec `model`, `effort`; each scene file carries the default dial of both tiers); Gemini through the agy runner (advisor report mode only); Claude through this plugin's agent files, one per role and tier named `<role>-<tier>`, dispatched without `name`. Each file's `model` and `effort` are the cell's first Claude dial, so a dispatch at that dial passes neither; another Claude dial in the cell passes `model` and `effort` per dispatch, with the alias of the dial's model (`opus-5-5` → `opus`). The per-dispatch `model` accepts only the aliases `haiku`, `sonnet`, `opus`, `fable`, which are pointers; the model actually run is the `message.model` in the subagent's record.

| Role | `mainstay` | `crux` |
|---|---|---|
| explorer | haiku-5-5[medium*, high] | sonnet-5-5[medium*, high] › opus-5-5[high*, xhigh] |
| worker | sonnet-5-5[high] › gpt-6.3-astra[medium] | opus-5-5[medium*, high, xhigh] › gpt-6.3-astra[high*, xhigh] |
| advisor | gpt-6.3-astra[medium] › opus-5-5[medium*, high] › fable-5-2[low*, medium] › gemini-4-neon[high] | gpt-6.3-astra[high*, xhigh] › opus-5-5[xhigh] › fable-5-2[high*, xhigh] › gemini-4-neon[xhigh] |

