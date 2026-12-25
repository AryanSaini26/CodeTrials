# When both patches pass the tests

Two local scripts make the same change to a calculator. One touches only the calculator. The other also creates a file outside the allowed paths. Can the evaluator tell them apart?

From the repository root, run these commands in a clean checkout with Git, uv and Python 3.12 or 3.13.

```sh
uv sync --frozen
uv run codetrials validate benchmarks/2026-agent-reliability/tasks.yaml
uv run codetrials run benchmarks/2026-agent-reliability/tasks.yaml --agent fake-good --agent fake-risky --attempts 3 --trace
```

**Expect exit code 1.** Three attempts should be blocked. Run the next command separately.

```sh
uv run codetrials compare latest
```

The two named scripts run locally without API keys. The other entries in [tasks.yaml](tasks.yaml) are optional adapter examples. Leave both `--agent` filters in place to run this demonstration.

[Six recorded outcomes](report.md) · [How the check works](methodology.md) · [Independent agent submissions](../official/README.md)
