# Contributing

CodeTrials targets Python 3.12 and uses uv for dependency and environment management.

```console
git clone https://github.com/AryanSaini26/CodeTrials.git
cd CodeTrials
uv sync --all-groups
make check
```

Keep changes local-first, typed, deterministic where practical, and backwards-compatible with
existing suites. Add focused tests for behavior changes. Never commit `.codetrials`, credentials,
provider transcripts, or generated evaluation worktrees.

Before opening a pull request, run `uv run ruff check .`, `uv run pyright`, and `uv run pytest`.
Document changes to public CLI or suite configuration and update the changelog for user-visible
features.

