# Which failures did the shortlist miss?

[Stratum](https://github.com/AryanSaini26/CodeAtlas) selects tests from earlier coverage. CodeTrials independently collects the reviewed commit, schedules the changed tests and shortlist, then checks the full suite as a separate batch. This local demo deliberately introduces two bugs. Its purpose is to make a miss reproducible. It does not measure selection accuracy across projects.

For a separate baseline comparison, [run the paired cart example](../../CLI_REFERENCE.md#compare-two-verified-runs). It uses a hand-picked selection and two actual commits. One test already failed on the baseline. You can inspect why a failing shortlist earns zero credit for catching new failures.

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
