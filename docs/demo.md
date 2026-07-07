# Demo walkthrough

Install and validate the four-agent suite:

```console
uv sync --all-groups
uv run codetrials validate examples/suites/multi-agent-suite.yaml
```

Run three independent traced attempts per agent:

```console
uv run codetrials run examples/suites/multi-agent-suite.yaml --attempts 3 --trace
```

The command exits nonzero intentionally. Fake-good fixes the regression cleanly, fake-bad changes
nothing, fake-risky introduces secret-bearing configuration, and fake-overbroad creates excessive
churn. Reports are still complete.

```console
uv run codetrials list runs
uv run codetrials show latest
uv run codetrials report latest
uv run codetrials timeline latest
uv run codetrials compare latest
uv run codetrials trust-profiles latest
uv run codetrials github-comment latest --out github-comment.md
uv run codetrials export latest --static-site ./site
uv run codetrials dashboard
```

Open the printed suite report or `http://127.0.0.1:8765`. Confirm fake-good is ranked first, the
risky attempt is blocked, reliability/trust sections are visible, and every child run links to its
timeline and local evidence. Open `site/index.html` directly to verify the offline export, then stop
the dashboard with Ctrl-C.

Runtime data is ignored by Git. Remove only ephemeral worktrees with:

```console
uv run codetrials clean --worktrees
```

The command preserves SQLite history and run artifacts.
