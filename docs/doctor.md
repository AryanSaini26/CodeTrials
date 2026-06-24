# codetrials doctor

`doctor` diagnoses your environment and installation — broader than `self-test`,
which only checks the package itself.

```bash
codetrials doctor
```

## Checks

Everything `self-test` covers (Python, git, core imports, adapters, schema, CLI,
packs, workspace, optional scanners) **plus** environment diagnostics:

| Check | Meaning |
|---|---|
| `uv` | The `uv` package manager is available (warn if missing) |
| `docker` | Docker CLI present (warn — needed only for the hardened sandbox) |
| `github-token` | `GITHUB_TOKEN` is set (warn — needed for private repos / PR limits) |
| `example-suite` | A discovered example/suite YAML validates |

It exits non-zero only on **failures**; missing optional tooling (Docker, token,
uv) is a warning. Run it after installing or upgrading, and in CI before a
release — `.pre-commit-config.yaml` runs both `self-test` and `doctor`.

## Release hardening

CodeTrials surfaces `__version__` and the history schema version through
self-test/doctor so mismatches are caught early, ships a pre-commit config
(ruff, pyright, pytest, self-test, doctor), and keeps hidden tests and secrets
out of every export.
