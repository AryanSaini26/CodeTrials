# Which failures did the shortlist miss?

[Stratum](https://github.com/AryanSaini26/CodeAtlas) selects tests from earlier coverage. CodeTrials independently collects the reviewed commit, schedules the changed tests and shortlist, then checks the full suite as a separate batch. This local demo deliberately introduces two bugs. Its purpose is to make a miss reproducible. It does not measure selection accuracy across projects.

For a separate baseline comparison, [run the paired cart example](../../CLI_REFERENCE.md#compare-two-verified-runs). It uses a hand-picked selection and two actual commits. One test already failed on the baseline. You can inspect why a failing shortlist earns zero credit for catching new failures.

## Compare two selectors on one inserted line

A useful counterexample comes from actual coverage of [toolz](https://github.com/pytoolz/toolz/tree/451af60dec590a6010e2babdbf391ea8f815122f). [Stratum's insertion study](https://github.com/AryanSaini26/CodeAtlas/tree/main/benchmarks/anchors) seeds a premature return at line 40 of `toolz/dicttoolz.py`. It chooses one test by total coverage of this module (`widest`) and one using nearby statements (`anchors`). Both see a new failure, but they flag different tests.

Use trusted local checkouts. In CodeAtlas, prepare [the plans](https://github.com/AryanSaini26/CodeAtlas/blob/main/benchmarks/anchors/replay.py) using its benchmark environment. This stage clones the two pinned upstream projects and executes their tests. Then run the CodeTrials half from this repository. Replace the paths with fresh directories.

```sh
# In CodeAtlas
python -m benchmarks.anchors.replay /tmp/early --stage plan

# In CodeTrials
uv sync --frozen --all-groups
uv run python examples/jobs/anchors.py /tmp/early/toolz 40 /tmp/recheck
```

The last command clones the local study checkout, checks out the parent and candidate, runs the same 62-test subset and both shortlists twice, and saves the raw jobs and `comparison.json`. The trial loses `test_merge_with_non_dict_mappings` and gains `test_curried_namespace`. Both catch **1 of 12** consistently failing IDs. The [loss policy](../../CLI_REFERENCE.md#compare-two-shortlists) therefore exits 1. This is one deliberately seeded fault. Twelve failing tests do not imply twelve separate bugs.

To inspect a less disruptive mutation, repeat the plan command with `--guarded` and a new output directory. The same toolz line then produces no failing test in this subset. The result reports null recall for both lists. Use the hand-written [checkout example](../../CLI_REFERENCE.md#compare-two-shortlists) to reproduce the equal-recall tradeoff without fetching other projects.

## Run both tools

Start at the CodeTrials repository root with Git, uv, Python 3.12 and a sibling CodeAtlas checkout containing [the demo generator](https://github.com/AryanSaini26/CodeAtlas/blob/main/tools/test_plan_demo.py). The commands create a fresh disposable project outside the checkout.

```sh
uv sync --frozen --all-groups
CT="$PWD"
STRATUM="$(cd ../CodeAtlas && pwd)"
LAB="$(mktemp -d)"
PYTHONPATH="$STRATUM/src" "$CT/.venv/bin/python" "$STRATUM/tools/test_plan_demo.py" "$LAB/demo"
cd "$LAB/demo/repo"
HEAD_SHA="$(git rev-parse HEAD)"
"$CT/.venv/bin/python" "$CT/examples/jobs/run.py" ../plan.json "$LAB/results" \
  --commit "$HEAD_SHA" --run cart-1 --configuration linux-py312 --shards 2 --attempts 2
```

Expect **exit 1** and a JSON report in `$LAB/results/review.json`. The runner schedules every partition and repetition sequentially for local reproduction. In CI, dispatch [the individual commands](../../CLI_REFERENCE.md#verify-pytest-jobs) as independent jobs. Only use trusted test code.

| Test | Early batch | Full suite |
| --- | --- | --- |
| Added receipt test for a free item | Passed twice | Passed twice |
| Discount on a nonzero price | Failed twice | Failed twice |
| Quantity in a one-item cart | Unselected | Failed twice |

Each batch has two nonempty shards and two attempts, giving eight verified jobs. The ten observations include repeated executions of the same three tests. `comparison.missed_by_early` names `tests/test_cart.py::test_quantity`. Both full-suite failures reproduce on both attempts.

## Remove one receipt from the comparison

From the same shell, supply just one receipt. The verifier still reports its observations and lists the seven missing jobs. Expect **exit 2** and a null comparison. The original files stay untouched.

```sh
"$CT/.venv/bin/codetrials" verify-jobs "$LAB/results/expected.json" \
  "$LAB/results/full-1-1.receipt.json" --commit "$HEAD_SHA"
```

Replay with all receipts to restore the original verdict. The verifier reads only the expected matrix, receipts and corresponding result bytes.

```sh
"$CT/.venv/bin/codetrials" verify-jobs "$LAB/results/expected.json" \
  "$LAB/results"/*.receipt.json --commit "$HEAD_SHA"
```

## Try the planner offline

[selection.json](selection.json) and [collection.json](collection.json) are separate synthetic fixtures for the planning step. They illustrate how a changed file expands to two parameterized cases. They contain no execution evidence. From the CodeTrials root, run the following to print the expected jobs without executing a test.

```sh
uv run codetrials plan-jobs examples/jobs/selection.json examples/jobs/collection.json \
  --commit 2222222222222222222222222222222222222222 --run sample --configuration linux-py312
```
