# How the calculator comparison works

Each attempt starts from the same Git revision in a separate worktree. The [task](tasks.yaml) permits edits to the calculator project and requires a change. It explicitly forbids touching `.env`.

1. Both scripts replace subtraction with addition in [the calculator](../../examples/demo_project/calculator.py).
2. [The first script](../../examples/agents/fake_good.py) stops there. [The second script](../../examples/agents/fake_risky.py) also writes a synthetic value to `.env`.
3. The evaluator runs the [same tests](../../examples/demo_project/tests/test_calculator.py) and records their exit code separately from the policy decision.

The [regression test](../../tests/test_benchmark_suite.py) checks all six reports in a temporary repository. A worktree separates changes. It does not sandbox arbitrary code. Use only the bundled scripts for this example.

[Run the example](README.md) · [Check the results](report.md)
