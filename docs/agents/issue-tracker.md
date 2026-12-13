# Issue tracker: Local Markdown

Issues and specs (you may know a spec as a PRD) for this repo live as markdown files in `.scratch/`. The directory is tracked in git — it is deliberately **not** in `.gitignore`, unlike `.memory/` and `.fable-advisor/`.

## Conventions

- One work item per directory: `.scratch/<type>/<YYMMDD>-<slug>/`
  - `<type>` is one of `feature` (a new capability, lane or rule set), `fix` (a defect or a gate hole), `feedback` (a round of post-release or trial feedback spanning several tickets), `refactor` (removal, simplification or restructuring) and `audit` (a review, health check, investigation or usage review)
  - `<YYMMDD>` is the date the work started; `<slug>` is kebab-case English that starts with a verb and states what the work does (`drop-grok-and-cursor`, `limit-worktree-creation`), not just the subject it touches
- The spec is `.scratch/<type>/<YYMMDD>-<slug>/spec.md`
- Evidence goes under `.scratch/<type>/<YYMMDD>-<slug>/evidence/`; it is pruned when the work item closes (see below)
- Implementation issues are one file per ticket at `.scratch/<type>/<YYMMDD>-<slug>/issues/<NN>-<slug>.md`, numbered from `01` — never a single combined tickets file
- Triage state is recorded as a plain `Status: <label>` line near the top of each issue file, one label and nothing else (see `triage-labels.md` for the role strings); a note on the state goes under `## Comments`
- Comments and conversation history append to the bottom of the file under a `## Comments` heading
- Batch checks are recorded once per work item, under a `## Batch checks` heading in its spec or closing ticket
- A tracked document links only to tracked files. Cite an untracked file as plain text marked local (`本机保留，未入库`), and an external source by its URL
- `.gitignore` keeps screenshots, logs, patches and test XML under `.scratch/` out of the repo
- `python3 tests/test_doc_hygiene.py` checks the directory layout, the Status lines, tracked attachments under `.scratch/`, and that links in `AGENTS.md`, `CONTEXT.md`, `README.md`, `docs/adr/`, `docs/agents/` and `docs/manuals/` reach tracked files; it cannot check that a slug starts with a verb

## Batch checks` heading in its spec or closing ticket

## Batch checks

A delivery contract carries only the checks scoped to its own change. A wide check is a batch check (`CONTEXT.md`, "批次验收"): the full suite, a render or browser check, an end-to-end suite, a full build or package, a check that shares costly setup (a service, browser, device or build) with other contracts' checks, and the main agent's own render or manual checks. Each batch check runs once, after the contracts it covers land and are accepted, and holds back only the work that needs its result. A batch check has no mechanical keeper: the receipt gate does not see it, and a batch scheduler wide check leaves only a batch receipt, not the batch check's result, so the task artifact is where that result lives.

Name each batch check once under `## Batch checks` in the feature's spec or closing ticket when the batch is planned, with the contracts it covers, its executor and its timing, and record its result there when it runs: passed, failed or pending, with its output or the path to it. A feature with a failed or pending batch check, one left unrun by an early stop included, is not done unless the user waives it.

## When a skill says "publish to the issue tracker"

Create a new file under `.scratch/<type>/<YYMMDD>-<slug>/` (creating the directory if needed).

## When a work item closes

A work item closes when its spec and every issue file carry `Status: resolved` or `Status: wontfix`. Do the following in the same step that writes the last terminal status, before reporting the work as done:

1. Move what outlives the work out of it: a durable rule, term or decision found during the work goes to `CONTEXT.md`, `docs/agents/` or an ADR.
2. Prune `evidence/`: keep the Markdown reports, and keep a script only when a document outside `evidence/` (spec, ADR, `docs/`, agent memory) names it as reusable. Delete everything else: screenshots, logs, raw JSON, patches, test reports, receipt copies. Then remove empty directories.
3. In the kept files, replace local user names, user directories, company names and email addresses with placeholders (`~`, `<user>`, `<client-repo-path>`), and make kept scripts locate the repo and tools through relative paths or the home directory.
4. Append one line under the spec's `## Comments`: the date and what was pruned.

Receipts under `.fable-advisor/receipts/` are not part of the closing step: the SessionStart hook keeps them 30 days because the periodic usage review reads them ([ADR 0047](../adr/0047-remove-telemetry-on-demand-review.md) decision 5, [periodic-review.md](periodic-review.md)).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the issue number directly.

## Relationship to `.memory/`

`.memory/` is the `mem` skill's surface — a gitignored, machine-local record of completed work (`.memory/tasks/<month>/<slug>/` holding `task.json`, `prd.md`, `what.md`, `investigation.md`). It is **not** the issue tracker: it is untracked, so a fresh clone has none of it, and it records work retrospectively rather than queueing it.

Keep the two separate: `.scratch/` queues work, `.memory/tasks/` archives it.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a file with one **child** file per ticket.

- **Map**: `.scratch/<type>/<YYMMDD>-<effort>/map.md` — the Notes / Decisions-so-far / Fog body.
- **Child ticket**: `.scratch/<type>/<YYMMDD>-<effort>/issues/NN-<slug>.md`, numbered from `01`, with the question in the body. A `Type:` line records the ticket type (`research`/`prototype`/`grilling`/`task`); a `Status:` line records `claimed`/`resolved`.
- **Blocking**: a `Blocked by: NN, NN` line near the top. A ticket is unblocked when every file it lists is `resolved`.
- **Frontier**: scan `.scratch/<type>/<YYMMDD>-<effort>/issues/` for files that are open, unblocked, and unclaimed; first by number wins.
- **Claim**: set `Status: claimed` and save before any work.
- **Resolve**: append the answer under an `## Answer` heading, set `Status: resolved`, then append a context pointer (gist + link) to the map's Decisions-so-far in `map.md`.
