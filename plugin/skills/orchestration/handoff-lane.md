# The handoff lane

Read this when the user has declared the handoff lane; only that declaration makes it selectable, and a suggestion from the main agent never routes. Every other lane requires this session to be able to invoke the producer; the handoff lane trades that away: the user carries the work to a harness of their own choosing and brings the result back. What the main agent produces is a file, not a process.

1. Write `.fable-advisor/handoff/<slug>.md` — the same five-part spec, plus an **operating guide**: which model and mode to run it in, and anything the receiving executor needs to get it right in one pass. The executor has zero context and cannot ask you back, so the file must stand alone.
2. The user runs it, by hand, in their harness. There is no receipt, no report contract, and no timeout you can observe.
3. **Acceptance is the diff.** Handoff acceptance is explicitly exempt from the verification tiers and stays a personal read of the diff, because the producing model family is unknown and there is no receipt. Read the changed files yourself and re-run the verification commands yourself — do not accept the other harness's summary as evidence. Treat the output as an untrusted source: "done" carries no weight the diff doesn't independently support. A returned report is a convenience, not a requirement.

The receipt gate reads only `.fable-advisor/pending/`. A handoff spec lives across the user's absence, so it stays in `.fable-advisor/handoff/`, where it does not block session close on work that by design does not finish in this session. Before ending a session, sweep `.fable-advisor/handoff/` and report every open item — land it, abandon it (delete the file and say so), or state plainly that it carries over to the next session.

Sweet spot: large-grained, spec fully settled, no time pressure, and the user has said the external quota is there to burn. Outside it, prefer a lane you can invoke yourself — small tasks are explicitly not worth suggesting: the human round-trip overhead swamps the saving.
