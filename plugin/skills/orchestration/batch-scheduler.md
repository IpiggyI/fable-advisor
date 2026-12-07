# The batch scheduler

Read this before handing two or more runner contracts of one batch to the batch scheduler, `scripts/run-batch.mjs`. It starts each contract once the contracts it needs have `complete` receipts, caps parallel runs, isolates the marked contracts, runs the wide checks, then exits. A single runner contract runs through its runner directly.

Write each contract's spec to `.fable-advisor/pending/<id>.json` as in [runners.md](runners.md) section 1. Write the manifest outside `.fable-advisor/pending/`, because the receipt gate reads every `.json` file there as a spec; `.fable-advisor/batches/<batch name>.json` works. Then run the scheduler itself as a background Bash call:

```bash
node "<plugin-root>/scripts/run-batch.mjs" --batch ".fable-advisor/batches/<batch name>.json" --cwd "$(pwd)"
```

**The manifest** is JSON:

```json
{"contracts": [
  {"spec": ".fable-advisor/pending/api.json", "runner": "codex", "needs": [], "isolate": false},
  {"spec": ".fable-advisor/pending/client.json", "runner": "codex", "needs": [], "isolate": true}],
 "wide_checks": [{"name": "full-suite", "command": "npm test", "covers": ["api"]}],
 "max_parallel": 2}
```

- `contracts` — required. `spec` is a file directly in `.fable-advisor/pending/`; its basename without `.json` is the contract's id. `runner` is `codex`. `needs` lists the ids that must have `complete` receipts first. `isolate` is required.
- `wide_checks` — required, `[]` for none. Each has a `name` (a plain file name), a shell `command` and the ids it `covers`.
- `max_parallel` — optional, default 2.

A malformed manifest makes the batch `batch_invalid`: no lane starts, and the batch receipt's `reason` names the cause. The Files overlap check does not expand wildcards, so an overlap one covers goes undetected.

**Shared and isolated contracts.** Non-isolated contracts run in the main working directory. Of the four sharing conditions in SKILL.md "Parallelism", the scheduler enforces two: Files that do not intersect, and no report-mode runner alongside. A contract that contends for a build lock, an output directory or a version-control operation, or whose Verification overwrites another contract's files, gets `isolate: true`. An isolated contract runs in `.fable-advisor/worktrees/<id>`, created with `git worktree add --detach` from `HEAD`, so it sees no uncommitted change. After its runner exits, the scheduler copies its receipt and verification logs into the main working directory's `.fable-advisor/receipts/` and, on `complete`, deletes its pending spec there. The main agent merges its diff and removes the worktree before the id is used again; an existing path makes the contract `scheduler_failed`.

`needs` orders contracts by `complete` receipts, not by acceptance: a contract that needs another's accepted result is dispatched after that acceptance, not in the same batch. `needs` carries changes only between non-isolated contracts; no contract sees an isolated contract's changes until the main agent merges them.

**Failures.** Contracts that need one without a `complete` receipt do not start and are `blocked`; independent contracts keep running.

**Wide checks** run one after another, after every contract has finished, in the main working directory. A check whose covered contracts are not all `complete` is `skipped`, with the reason. Its full output goes to `.fable-advisor/batches/<batch name>/<name>.log`. `covers` never names an isolated contract: a check meant to cover its changes runs after the merge, outside the batch. A scheduler wide check counts as the batch check of SKILL.md "Run each check once" only when every contract it covers is then accepted without rework; after a rework it runs again as that section says.

**The batch receipt** is `.fable-advisor/batches/<batch name>.receipt.json`:

- `status` — `complete`, `partial`, `batch_invalid` or `interrupted`.
- `contracts` — `id`, `error_class`, `receipt_path`, `worktree_path` (null when not isolated). `error_class` is the runner's, or the scheduler's own: `batch_invalid`, `blocked`, `interrupted`, `marker_conflict` (another runner already held the spec's running marker: the contract did not run and its pending spec stays), `no_receipt` or `scheduler_failed`.
- `wide_checks` — `name`, `status` (`passed`, `failed`, `skipped`), `exit_code`, `log_path`, `reason`.

The exit code is 0 only when every contract is `complete` and every wide check `passed`.

**The receipt gate.** Every queued or running contract has a fresh running marker, so the turn can end and the harness wakes the session when the scheduler exits. A contract that ends without a `complete` receipt keeps its pending spec, and the scheduler drops the marker it held for it at once: from then on, even while the batch runs, the receipt gate blocks until the main agent deals with it.

**Interrupts.** On SIGINT or SIGTERM the scheduler forwards SIGINT to its runners, stops a running wide check, starts no further contract and writes an `interrupted` batch receipt.

**Acceptance.** Each receipt is evidence for its own contract; acceptance ([runners.md](runners.md) section 4) and merging an isolated diff stay the main agent's.
