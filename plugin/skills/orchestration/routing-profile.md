# Fable Advisor routing profile

This user routing profile was declared on 2026-12-28, anchored to `astra`, `haiku`, `sonnet`, `opus`, `fable`, and `gemini-4-neon`. `luna`, `sol` and `astra` are GPT series: each dispatch takes the newest model Codex lists in the series, and a continued session keeps its own.

## Claude Code candidates

| Role | `mainstay` | `crux` |
|---|---|---|
| worker | sonnet[high*, xhigh] › astra[medium] | opus[medium*, high, xhigh] › astra[high*, xhigh] |
| advisor | astra[high] › gemini-4-neon[xhigh] › opus[high] › fable[medium] | astra[high] › gemini-4-neon[xhigh] › opus[xhigh] › fable[high*, xhigh] |

`›` orders by preference; `*` is the default effort. `crux` is for the hard parts; if it fails, the task is mine.

## Family specialties

| Family | Specialty |
|---|---|
| Claude | frontend |
| GPT | backend, complex work |
| Gemini | third-party review, planning divergence, UI copy & interaction |

## Reviews

- GPT reviews by default. When a GPT worker wrote any part, Gemini reviews.
- A plan that merged a Gemini draft goes to `astra[high]`.
- GPT unavailable: Gemini reviews a Claude change. Gemini unavailable: `opus[high]` reviews a GPT change. An account block or a missing login stops for me.
