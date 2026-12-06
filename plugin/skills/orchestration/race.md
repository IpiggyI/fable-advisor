# Racing two fills

Read this before racing two fills on one contract. A race suits high-stakes work: two fills implement the same contract, and the main agent picks the stronger diff. A claude-lane fill and a codex-lane fill give views from two families for one extra lane's cost.

Two fills of one contract in one working tree overwrite each other. Each fill runs in its own `git worktree add` directory with its own pending spec or dispatch, receipt and execution records, and acceptance judges both diffs against the same contract.
