# CodeTrials

CodeTrials is a local-first evaluation and audit harness for AI coding agents. It runs the
same repository task through shell-compatible agents in isolated Git worktrees, executes the
repository's own verification commands, and records evidence that engineers can inspect.

The first MVP is under active development.

## Development

CodeTrials targets Python 3.12 and uses [uv](https://docs.astral.sh/uv/) for reproducible
development environments.

```console
uv sync --all-groups
uv run pytest
uv run ruff check .
uv run pyright
```

## License

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE).

