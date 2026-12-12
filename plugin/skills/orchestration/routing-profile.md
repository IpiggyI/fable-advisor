# Fable Advisor routing profile

This user routing profile was declared on 2026-12-12, anchored to `gpt-6.3-astra`, `haiku-5-5`, `sonnet-5-5`, `opus-5-5`, `fable-5-2`, and `gemini-4-neon`. Re-evaluate an entry when any model it involves changes generation. `fable-advisor:orchestration` consumes this profile and owns orchestration behaviour (tier entry, escalation ladder). A running session keeps the old profile until it restarts.

## Tiers and choosing inside a cell

- Three columns: `mainstay` carries most everyday work, `crux` takes the hard parts, `rescue` is the backup reached only after `crux` fails or on my declaration. A tier is a set of dials for each role; one model can sit in different tiers at different efforts.
- `›` separates candidates.
- Candidates are ordered by my preference, not by capability or price; families differ in strengths, so candidates are picked by need.
- A worker is chosen by specialty by default, because Claude is stronger at frontend and GPT at backend: frontend work takes the cell's first Claude candidate, backend work its first GPT candidate. Other worker tasks and the other roles take the first candidate, or a later one when the task falls on its specialty. Other specialties: each family's specialty in the ranking table; a lower price; a different vendor's opinion, which favours a cross-vendor candidate.
- The lane default order is codex lane › claude lane. It applies only when several candidates fit equally well, and when a candidate has to be replaced — a whole lane unavailable, one candidate unavailable, or the codex runner failing to start a model all use this order, never the written order.
- Example raise path (worker): `sonnet-5-5[high]` → `gpt-6.3-astra[high]` → `opus-5-5[xhigh]` → me.

## Model ranking

- Capability is ranked by segment, from low to high: `starter`, `midrange`, `premium`, `flagship`. Each family places only its own models: a model is below another only when its segment is lower, and models of different families in one segment are not ordered, so moving between them is not a downgrade. A dash means the family has no model in that segment.

| Family | `starter` | `midrange` | `premium` | `flagship` | Specialty |
|---|---|---|---|---|---|
| Claude | haiku-5-5 | sonnet-5-5 | opus-5-5 | fable-5-2 | frontend |
| GPT | — | — | — | gpt-6.3-astra | backend, complex work |
| Gemini | — | — | — | gemini-4-neon | planning divergence, UI copy & interaction |

- Price: `gemini-4-neon` < `gpt-6.3-astra` < `sonnet-5-5` < `opus-5-5` < `fable-5-2`.
- The models show no clear difference in speed.

## Declared assumptions

- Changing model improves results more than raising effort.
- `xhigh` is a clear step up.

Both expire at the next model generation change; re-evaluate the table then.

## Advisor mapping

- Code acceptance and cross-vendor deliverable review never use the agy lane, so one code acceptance never goes to both GPT and Gemini. Acceptance shape: `mainstay`, `gpt-6.3-astra[medium]`.
- When the diff touches files concerning money or billing, permissions and login, sending messages externally, or critical data writes or data migration, the acceptance shape uses `crux`, `gpt-6.3-astra[high]`.
- Decision shape: `mainstay`, `gpt-6.3-astra[medium]`.
- A verdict that reports low confidence: `crux`.
- Blind dual-track drafts of a complex plan and UI copy & interaction advice go through the agy lane: default `gemini-4-neon[high]`, extremely complex architecture `crux`'s `gemini-4-neon[xhigh]`.
- `rescue`: only on my declaration.

## Session reuse windows

- claude lane in Claude Code (`SendMessage` to a subagent): 1 hour
- codex lane: 1 hour
- agy lane: 1 hour

Each window counts from the lane's last activity. The windows are my reuse policy, not measured cache lifetimes.

## Claude Code candidates

Reach: GPT through the codex runner (spec `model`, `effort`); Gemini through the agy runner (advisor report mode only); Claude through this plugin's agent files with a per-dispatch `model` (dispatch without `name`). The per-dispatch `model` accepts only the aliases `haiku`, `sonnet`, `opus`, `fable`, which are pointers; the model actually run is the `message.model` in the subagent's record. Agent file per Claude dial: `<role>-<effort>` with the effort abbreviated (`low` → `l`, `medium` → `md`, `high` → `h`, `xhigh` → `xh`), dispatched with the `model` alias of the dial's model (`opus-5-5` → `opus`).

| Role | `mainstay` | `crux` | `rescue` |
|---|---|---|---|
| explorer | haiku-5-5[medium*, high] | sonnet-5-5[medium*, high] | opus-5-5[high*, xhigh] |
| worker | sonnet-5-5[high*, xhigh] › gpt-6.3-astra[medium] | opus-5-5[medium*, high] › gpt-6.3-astra[high] | opus-5-5[xhigh] › gpt-6.3-astra[xhigh] |
| advisor | gpt-6.3-astra[medium] › opus-5-5[medium*, high] › fable-5-2[low*, medium] › gemini-4-neon[high] | gpt-6.3-astra[high] › opus-5-5[xhigh] › fable-5-2[high] › gemini-4-neon[xhigh] | gpt-6.3-astra[xhigh] › fable-5-2[xhigh] |

