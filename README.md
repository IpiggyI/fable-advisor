# Fable Advisor

**Keep the main thread clean, and have another vendor's model check the work. Any model can run the main agent.**

Claude Code lets the session and its subagents run on different models. This plugin uses that for two things:

- **A clean main thread.** Work that takes many commands or produces much output goes to a `worker` or to the built-in `Explore`, and only the result comes back.
- **A second vendor.** Gemini drafts an independent plan before a costly decision. GPT reviews a change to product behaviour before the main agent reports it, or Gemini does when a GPT worker wrote any of it.

The rules live in one short text, the [**delegation card**](plugin/skills/orchestration/delegation-card.md), which a SessionStart hook injects into every session except those whose `CLAUDE_CODE_ENTRYPOINT` starts with `sdk-`. A plain dispatch needs no other document. What you say in the session, or write in a repo instruction file, overrides the card.

| Who | Does | Returns |
|---|---|---|
| `fable-advisor:worker` | any delegated work: finding an unknown cause, generating and comparing data, build-and-test loops, a module with a fixed interface. The contract names the files it may change, or says it changes none | the conclusion with `file:line` and log paths, or a diff with a `WORKER REPORT` |
| `Explore` (built into Claude Code) | wide reading, sent with `model: haiku` and `effort: high` | paths and key excerpts |
| `fable-advisor:advisor` | a second reader without the conversation's context, read-only | a verdict under 300 words |
| `--scene work` | a GPT worker, for backend, algorithm and data modules | a diff, with your checks run by the runner |
| `--scene plan` | Gemini, read-only | an independent plan |
| `--scene review` | GPT, read-only; Gemini with `--model gemini-4-neon` | a verdict with graded findings |

| Lane | Reaches | Through |
|---|---|---|
| claude lane | Claude subagents, no external CLI | the `Agent` tool |
| codex lane | GPT models (the newest `astra` by default) | `scripts/run-codex.mjs` |
| agy lane | Gemini (`gemini-4-neon`), read-only | `scripts/run-agy.mjs` |

Models and efforts per role and tier (`mainstay` for most work, `crux` for the hard parts) are this fork's own choices, in [`routing-profile.md`](plugin/skills/orchestration/routing-profile.md). Changing one means editing that file and releasing the plugin.

## Install

```
claude plugin marketplace add IpiggyI/fable-advisor
claude plugin install fable-advisor@fable-advisor
```

This is a fork of [`DannyMac180/fable-advisor`](https://github.com/DannyMac180/fable-advisor).

Updating an existing installation to the latest release:

```
claude plugin marketplace update fable-advisor
claude plugin update fable-advisor@fable-advisor
```

**Lite mode — one file, 30 seconds.** Don't want the full pattern? Copy [`plugin/agents/advisor.md`](plugin/agents/advisor.md) into `~/.claude/agents/`. You get a read-only second reader for decisions and finished changes, without the delegation card or the hooks.

## Requirements

- **Claude Code ≥ 2.1.292**, the first version whose `Agent` tool takes an `effort` per dispatch.
- **Python** for the hooks. Without it they fail open: no card, no preamble, no reminders.
- **Node ≥ 18** for `dispatch.mjs` and the runners.
- **Codex lane (optional):** the [OpenAI Codex CLI](https://github.com/openai/codex), installed and signed in (`npm i -g @openai/codex`, then `codex login`). The runner passes `codex exec --effort`; if your version rejects it, update the CLI (0.180.0 has it).
- **Agy lane (optional):** the `agy` command line (Antigravity) on `PATH`, signed in. Without it, `--scene plan` prints the command that sends the same request to GPT.
- **Fable dials** need Fable access (usage credits); no agent file uses one.
- Receipts hold command output. `dispatch.mjs` puts a `.gitignore` inside `.fable-advisor/`, so Git skips the directory.

Model resolution order in Claude Code (v2.1.251+): per-invocation `model` parameter → agent frontmatter `model` → `CLAUDE_CODE_SUBAGENT_MODEL` → session model. When `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` is truthy, the host removes the per-invocation `model`, and the subagent runs `CLAUDE_CODE_SUBAGENT_MODEL`, or the session model when that variable is unset or `inherit`. An alias of the session model's family runs the session model; otherwise the alias resolves through its `ANTHROPIC_DEFAULT_*_MODEL` override variable when that is set.

## Use it

Ask for work. The main agent decides what to hand out:

```
Checkout totals are wrong for some orders. Find out why, fix it,
and verify the evidence before you call it done.
```

Here a `worker` that changes no file can hunt for the cause and return `file:line`; the main agent makes a small fix itself, runs the checks, sends the change to GPT for one review, checks each finding, and reports the run, the checks and the verdict separately.

**You approve first.** For a new feature or a change across modules, the main agent shows who does and who reviews each part and asks with a multiple-choice question before it edits. When it commits to an architecture, a data migration or a public interface, or overturns a settled plan, it also gets an independent plan from Gemini, which sees your words and constraints but not the main agent's draft. Relaxing acceptance criteria is always your decision.

**You can override any of it.** "Skip the review", "skip the second plan", a split of work such as "independent backend modules go to GPT", or one of two fixed phrases: "orchestrate throughout" means deliverables change only through a worker, and "do it yourself this time" lets the main agent edit directly.

**Findings are graded by what a real user meets.** `blocking` findings are fixed or sent back; `suggestion` and `rare` ones are only listed. A change gets at most two rounds of rework and three of review, and what is still open then comes to you with the options. The rules are under "Findings" in [`scenes/review.md`](plugin/skills/orchestration/scenes/review.md).

The [**orchestration skill**](plugin/skills/orchestration/SKILL.md) loads only for parallel writers, rework, or a failed or stuck dispatch.

## Reminders

Two hooks remind and refuse nothing:

- **Output reminder** ([`output-reminder.py`](plugin/hooks/output-reminder.py)), after each batch of tool calls: when the main thread has received more than 100,000 characters of `Bash`, `Read`, `Grep` and `Glob` output since your last message, it adds one reminder to hand the remaining work out. The count restarts at your next message. Subagent calls do not count.
- **Receipt reminder** ([`receipt-reminder.py`](plugin/hooks/receipt-reminder.py)), at stop: it names each pending spec that has no `complete` receipt and no runner in flight, once per spec and state in a session. A spec without a receipt comes with the command to run it; after a failed run, the reminder points to `next_action` in the receipt instead.

Both keep small files under `~/.fable-advisor/reminded/`, deleted after 30 days. A third hook gives the plugin's `worker` and `advisor` their executor-side rules.

## Scene dispatch

```
node "<plugin root>/scripts/dispatch.mjs" --scene review --cwd <repo> --title <title> --objective <text> [--files <path>]
```

| Scene | Lane | `mainstay` dial | `crux` dial |
|---|---|---|---|
| `plan` | agy | `gemini-4-neon[xhigh]` | `gemini-4-neon[xhigh]` |
| `review` | codex | `astra[high]` | `astra[high]` |
| `work` | codex | `astra[medium]` | `astra[high]` |

`--help` lists every option. The script writes a spec, runs the lane, and prints `run:`, `verification:`, `verdict:` for a review, `report:`, the session id and the receipt path. For `work`, `report:` is the worker's report, and one that must be cut starts with its gaps; for `plan` and `review` it points to the full answer in the receipt. After a failure it adds the pending spec and what to do about it. The last line, `[Next]`, says what comes next.

- `work` runs each `--verification` command after the worker finishes and records its output. It detects changes by file digest, so it also works outside Git; a write outside `--files` does not reach the receipt. `plan` and `review` run no such commands.
- `review` attaches the diff against `HEAD`, or against `--diff <base>` for a committed change: limited to `--files` when you name any, else for the whole tree. An empty diff is named to both the reviewer and the main agent.
- When the scene's model is unavailable, the output names the replacement: Gemini for a review by GPT, GPT for a plan by Gemini, each with the complete command, and the plugin's `advisor` (Claude) for a review by Gemini. An `agy` account restriction or a missing sign-in stops for you instead.
- `--model luna`, `sol` or `astra` names a GPT series: the runner reads Codex's model list and takes the newest visible model in it. A full `gpt-` id is used as written, and a `gemini-` id runs on the agy lane. When the list cannot be read, or the series or effort is not in it, the run stops and says why; it never swaps the model. With a Codex `--profile` in a spec, write the full id.
- `--resume <id>` continues a session on its lane, with its model and effort; `--effort` or a full id in `--model` changes them. After the first and second review, `[Next]` gives the `--resume` argument for another round; after the third it says to stop and ask you. A failed run does not count as a round.
- After a failed run a lane cools down for 300 seconds; `--force` overrides that.
- Gemini runs in the real workspace. An edit through its file tools ends the run as `unexpected_diff`, but a shell command it runs can write unnoticed, so the main agent checks `git status` afterwards. Environment variables other than `CLAUDE*`, `CODEX_*` and `ANTIGRAVITY_*` stay visible to it.
- A run writes its receipt to `.fable-advisor/receipts/`, kept 30 days. A receipt that is not `complete` says why and what to do next.

## FAQ

**Is this Anthropic's "advisor tool"?** No — that's a server-side API feature. These are plain Claude Code subagents, hooks and scripts: readable, editable, no beta flags.

**Does this work on claude.ai?** No — claude.ai has no subagent model routing. Claude Code (CLI, desktop, VS Code, web) is the host the plugin is built for.

**Why not just run everything on one model?** You can. But long logs and wide reading fill the main thread and force compaction, and a model reviewing its own family's work shares its blind spots.

**Upgrading from an earlier version?** **v7.6.0**: after a review, `[Next]` prints the `--resume` argument for the next round, so later rounds continue one session, up to three rounds. After a failed run the output gives one instruction, and `.fable-advisor/` carries its own `.gitignore`. GPT models are named by series, `luna`, `sol` or `astra`; the codex runner asks the Codex CLI for its model list and takes the newest one of that series, and stops with `model_unresolved` instead of swapping. A full `gpt-…` id still works and is required together with a Codex `profile`. A resumed run keeps its model and effort unless you pass others. The Codex Advisor plugin is off inside codex runs; other Codex plugins stay on. `--scene work` prints the worker's report, and a report that must be cut starts with its gaps. A worker stops when the work would overturn a fact or decision that the contract states. Restart sessions after updating. **v7.5.0**: a `worker` takes any delegated work, including investigation that changes no file, and a change to product behaviour gets one review by default. GPT reviews (`astra[high]`); Gemini (`gemini-4-neon[xhigh]`) reviews what a GPT worker wrote, through `--model gemini-4-neon`. The claude lane has two agent files, `worker` and `advisor`; the six named `<role>-<tier>` are gone, and wide reading goes to the built-in `Explore` with `model: haiku` and `effort: high`. Replace the old names in your own instruction files and restart sessions after updating. The `Unit:` judgment line and its reminder are gone; one reminder per user message appears when the main thread has received more than 100,000 characters of tool output. A plain dispatch reads only the delegation card, and `dispatch.mjs --help` lists the options. Sending work to GPT needs no separate approval. The codex runner passes `--effort`, so update an older Codex CLI. Every version from 5.2.0 on has a manual in [`docs/manuals/`](docs/manuals).

**Why a GPT-family lane in a Claude plugin?** Vendor diversity. Models from one family share blind spots; an independent implementation from a different lineage catches what same-family review misses. The main agent can be any model — the lanes are producers, reached by mechanism, not a ranking of who should run the session.

## Go deeper

I write [**Attention Heads**](https://attentionheads.substack.com/?utm_source=github&utm_medium=readme&utm_campaign=fable-advisor) — deep, evidence-backed writing on AI, cognition, and agentic engineering. The **Agentic Engineering Field Notes** series is where I publish practical advice on the craft of using AI. [Subscribe](https://attentionheads.substack.com/subscribe?utm_source=github&utm_medium=readme&utm_campaign=fable-advisor) to get new posts to your inbox.

## License

MIT
