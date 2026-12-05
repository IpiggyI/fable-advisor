# Fable Advisor routing profile

This user routing profile was declared on 2026-12-05. It is anchored to `grok-4.7`, `gpt-6.2-sol`, `gpt-6.2-astra`, `haiku-5-5`, `sonnet-5-5`, `opus-5-5`, `fable-5-2`, and Cursor's `composer-2.5-fast`. Re-evaluate an entry when any model it involves changes generation. `fable-advisor:orchestration` consumes this profile and owns orchestration behaviour, including tier entry and the escalation ladder. A running session keeps the old profile until it restarts.

## Tiers and choosing inside a cell

- Three columns: `mainstay` carries most everyday work, `crux` takes the hard parts, `rescue` is the backup reached only after `crux` fails or on my declaration. A tier is a set of dials for each role; one model can sit in different tiers at different efforts.
- `›` separates candidates.
- Candidates are ordered by my preference, not by capability or price. Different model families have different strengths, so candidates are picked by need.
- For a worker, specialty decides by default, because Claude is stronger at frontend and GPT at backend: frontend work takes the cell's first Claude candidate, and backend work takes its first GPT candidate. Other worker tasks and the other roles take the first candidate, or a later candidate when the task falls on that candidate's specialty. Other specialties: each family's specialty in the ranking table; a lower price is itself a specialty; a different vendor's opinion favours a cross-vendor candidate.
- The lane default order is codex lane › claude lane › grok lane. It applies only when several candidates fit equally well, and when a candidate has to be replaced — a whole lane unavailable, one candidate unavailable, or the codex runner failing to start a model all use this order, never the written order.
- Example raise path (worker): `sonnet-5-5[high]` → `gpt-6.2-sol[xhigh]` → `opus-5-5[xhigh]` → me.

## Model ranking

- Capability is ranked by segment, from low to high: `starter`, `midrange`, `premium`, `flagship`. Each family places only its own models. A model is below another only when its segment is lower; models of different families in one segment are not ordered, so moving between them is not a downgrade. A dash means the family has no model in that segment.

| Family | `starter` | `midrange` | `premium` | `flagship` | Specialty |
|---|---|---|---|---|---|
| Claude | haiku-5-5 | sonnet-5-5 | opus-5-5 | fable-5-2 | frontend |
| GPT | — | — | gpt-6.2-sol | gpt-6.2-astra | backend, complex work |
| Grok | composer-2.5-fast | grok-4.7 | — | — | more capability per unit of price |

- Price: `grok-4.7` < `gpt-6.2-sol` < `sonnet-5-5` < `opus-5-5` < `gpt-6.2-astra` < `fable-5-2`.
- The models show no clear difference in speed.

## Declared assumptions

- Changing model improves results more than raising effort.
- `xhigh` is a clear step up.

Both expire at the next model generation change; re-evaluate the table then.

## Advisor mapping

- Acceptance shape: `mainstay` at its default, `gpt-6.2-sol[medium]`.
- When the diff touches files concerning money or billing, permissions and login, sending messages externally, or critical data writes or data migration, the acceptance shape uses `crux`, `gpt-6.2-sol[xhigh]`.
- Decision shape: `mainstay` at the effort after its default, `gpt-6.2-sol[high]`.
- A verdict that reports low confidence: `crux`.
- `rescue`: only on my declaration.

## Session reuse windows

- claude lane in Claude Code (`SendMessage` to a subagent): 1 hour
- codex lane: 30 minutes
- grok lane: 1 hour
- Cursor `Task` `resume`: 1 hour

Each window counts from the lane's last activity. The windows are my reuse policy, not measured cache lifetimes.

## Claude Code candidates

Reach: Grok through the grok runner with both `model` and `effort` set; the runner rejects a spec that omits either; GPT through the codex runner (spec `model`, `effort`); Claude through this plugin's agent files with a per-dispatch `model` (dispatch without `name`). The per-dispatch `model` accepts only the aliases `haiku`, `sonnet`, `opus`, `fable`; an alias is a pointer, and the model actually run is the `message.model` in the subagent's record. Agent file per Claude dial:

- explorer: `[medium]` → `explorer-md`, `[high]` → `explorer-h`, both with `haiku` or `sonnet`; `opus-5-5[high]` → `explorer-h`, `opus-5-5[xhigh]` → `explorer-xh`, both with `opus`.
- worker: `sonnet-5-5[high]` → `worker-h`, `sonnet-5-5[xhigh]` → `worker-xh`, both with `sonnet`; `opus-5-5[medium]` → `worker-md`, `[high]` → `worker-h`, `[xhigh]` → `worker-xh`, all with `opus`.
- advisor: `[low]` → `advisor-l`, `[medium]` → `advisor-md`, `[high]` → `advisor-h`, `[xhigh]` → `advisor-xh`, with `opus` or `fable`.

| Role | `mainstay` | `crux` | `rescue` |
|---|---|---|---|
| explorer | haiku-5-5[medium*, high] | sonnet-5-5[medium*, high] | opus-5-5[high*, xhigh] |
| worker | sonnet-5-5[high*, xhigh] › gpt-6.2-sol[medium*, high] › grok-4.7[high*, xhigh] | opus-5-5[medium*, high] › gpt-6.2-astra[low*, medium] › gpt-6.2-sol[xhigh*, max] | opus-5-5[xhigh] › gpt-6.2-astra[high*, xhigh] |
| advisor | gpt-6.2-sol[medium*, high] › opus-5-5[medium*, high] › gpt-6.2-astra[low*, medium] › fable-5-2[low*, medium] | gpt-6.2-sol[xhigh] › opus-5-5[xhigh] › gpt-6.2-astra[high] › fable-5-2[high] | gpt-6.2-astra[xhigh] › fable-5-2[xhigh] |

## Cursor candidates

Worker and advisor rows are the Claude Code rows.

Availability is decided by each candidate's actual entrance: GPT candidates through the codex runner via Shell (report mode for explorer and advisor); `grok-4.7`, Claude candidates, and `composer-2.5-fast` through a model-pinned `Task` (an `advisor-*` agent for the advisor, `explore` or `generalPurpose` otherwise). The turn's allowlist constrains only the model-pinned `Task` dispatches. A candidate whose variant is missing there is skipped and the disclosure says so. Each `Task` slug comes from the turn's allowlist.

| Role | `mainstay` | `crux` | `rescue` |
|---|---|---|---|
| explorer | composer-2.5-fast › grok-4.7[medium*, high] | grok-4.7[xhigh] › sonnet-5-5[medium*, high] | gpt-6.2-sol[high*, xhigh] › opus-5-5[high*, xhigh] |
| worker | sonnet-5-5[high*, xhigh] › gpt-6.2-sol[medium*, high] › grok-4.7[high*, xhigh] | opus-5-5[medium*, high] › gpt-6.2-astra[low*, medium] › gpt-6.2-sol[xhigh*, max] | opus-5-5[xhigh] › gpt-6.2-astra[high*, xhigh] |
| advisor | gpt-6.2-sol[medium*, high] › opus-5-5[medium*, high] › gpt-6.2-astra[low*, medium] › fable-5-2[low*, medium] | gpt-6.2-sol[xhigh] › opus-5-5[xhigh] › gpt-6.2-astra[high] › fable-5-2[high] | gpt-6.2-astra[xhigh] › fable-5-2[xhigh] |
