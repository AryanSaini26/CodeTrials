# CodeTrials

A patch evaluator for coding agents. Run a test suite in disposable Git worktrees or compare two recorded runs, task by task. The offline commands need no model key or Docker.

[Compare two patches](https://aryansaini.dev/demo/codetrials/) · [Reproduce the analysis](benchmarks/official/README.md) · [Test a SQL counterexample](https://aryansaini.dev/break/)

## What did a higher pass count hide?

Across 164 Python repair tasks, switching from the first qualifying candidate to a model-ranked candidate raised full passes from 61 to 67. **Eight tasks improved and two regressed.** One lost pass failed the standard tests. The other passed those tests but returned 49 wrong answers on extra inputs.

The search generated syntax edits and Qwen ranked them. [Study design and frozen results](benchmarks/transfer/external.md) explain exclusions, incomplete evidence and reference disagreements.

### What happened beyond the original tests?

[Extra checks](benchmarks/transfer/external.md) covered **82 passing repairs** and **60,913 extra inputs** with usable references. Three repairs produced all **723 wrong answers**. The comparison excludes 484 inputs with unresolved references.

## Which tests added evidence?

In a [20-change historical pilot](examples/test-evidence/), 11 added examples reproduced an assertion failure on the parent and passed after the fix. In a separate mutation check, one added example caught a seeded defect that its existing control missed. Nine changes had no supported mutation.

Use [audit-tests](CLI_REFERENCE.md#attribute-test-behavior) for a trusted standalone Python function. [Matched suite reports](CLI_REFERENCE.md#read-a-matched-trial-report) compare repeated success and estimated cost per distinct verified fix. The [GitHub Action](action/) also compares recorded outcomes without running a model.

## Try it locally

Use Git, uv and Python 3.12 or 3.13.

```sh
git clone https://github.com/AryanSaini26/CodeTrials.git
cd CodeTrials
uv sync --frozen
uv run codetrials review-pair examples/review/before.json examples/review/after.json
uv run codetrials audit-harness benchmarks/official/comparison.json benchmarks/official/controls.csv
```

The small example shows how a higher total can hide a broken discount. Add `--fail-on-regression` for a CI gate or `--fail-on-loss` to include missing decisions.

## What happened on real upstream issues?

The second command checks recorded SWE-bench Verified results from five independent agent submissions on the same ten SymPy issues. Each issue has a failing baseline and a passing reference. **43 of 50 patches resolved their issue.** Seven failed a repair check. All 50 outcomes agreed with the published labels.

The audit checks candidate hashes against a separate manifest, reconciles pass counts and rejects missing cells, duplicates and mismatched evaluation environments. This small, selected sample measures evaluator agreement. Running the command reads the records without executing candidate code. Use **Benchmark replay → official** for the containerized replay.

## Run your own suite

```sh
uv run codetrials validate examples/suites/multi-agent-suite.yaml
uv run codetrials run examples/suites/multi-agent-suite.yaml --attempts 3 --trace
```

The sample deliberately includes failing agents. Expect a nonzero status. Inspect the results with `uv run codetrials compare latest` and `uv run codetrials timeline latest`. Git worktrees isolate file changes only. Use trusted fixtures or a disposable environment.

[CLI reference](CLI_REFERENCE.md) · [Execution](src/codetrials/commands/execution.py) · [Recorded outcomes](src/codetrials/paired_review.py) · [Contributing](CONTRIBUTING.md) · [Historical experiments](ARCHIVE.md)
