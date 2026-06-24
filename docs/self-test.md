# Self-test & release hardening

`codetrials self-test` verifies that an installation is healthy — useful after
installing, upgrading, or in CI before a release.

```bash
codetrials self-test
```

## What it checks

| Check          | Meaning |
|----------------|---------|
| python         | Interpreter is 3.12+ |
| git            | `git` is on `PATH` (required) |
| imports        | All core modules import cleanly |
| adapters       | The built-in `shell` adapter is registered |
| schema         | History database schema version is valid |
| cli            | CLI commands are registered |
| packs          | Built-in security packs render |
| workspace      | Temp directory is writable |
| security-tools | Optional scanners present (**warn** only) |

It exits non-zero if any check **fails**; missing optional scanners are warnings,
not failures. The built-in analyzers always run without external tools.

## Release hardening

- **Versioning** — `codetrials.__version__` and the history schema version are
  surfaced by self-test so mismatches are caught early.
- **Pre-commit** — `.pre-commit-config.yaml` runs ruff, pyright, pytest, and
  `codetrials self-test`. Install with `uv run pre-commit install`.
- **CI gate** — run `codetrials self-test` alongside the test suite so a broken
  install or schema bump fails the build.
