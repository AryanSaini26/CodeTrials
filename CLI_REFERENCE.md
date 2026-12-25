# Evaluator commands

Run `uv run codetrials COMMAND --help` for arguments. Work from the repository root.

| Task | Commands |
| --- | --- |
| Inspect outcomes without running code | `review-pair`, `audit-harness`, `review-patch` |
| Check and execute a suite | `validate`, `run`, `rerun` |
| Inspect a recorded run | `show`, `timeline`, `report`, `replay` |
| Compare and export | `compare`, `differential`, `export` |

## Review a pair

Both arrays must contain the same unique, nonempty case IDs with matching suite names. Use `absent` for a missing verdict and `incomplete` for insufficient evidence. Exit 2 means invalid input. Exit 1 indicates a selected failure condition. Check the separate lists of observed regressions and lost coverage before making a decision.

## Audit a harness report

Pass a [JSON report](benchmarks/official/comparison.json) and [CSV controls](benchmarks/official/controls.csv). One row per issue and agent is required. The baseline must fail and the reference must pass. Each candidate must match the reference dataset, revision, image and check counts. The report classifies repair failures, broken previously passing tests and failures of both kinds. A valid report exits 0 even if some candidates failed. Invalid evidence exits 2. Pin both files to trusted sources because agreement between files cannot prove their origin.

The [historical checkout](ARCHIVE.md) preserves older commands and development instructions.

## Attribute test behavior

Run `codetrials audit-tests before.py after.py control.py added.py --function eligible`. The first two files are versions of one standalone Python module. Each test file imports it as `subject` and defines one zero-argument `test_*` function with a plain assertion. Use reviewed inputs in a disposable environment. Each child runs in a fresh directory with a two-second timeout and access to the current account.

The JSON separates a new assertion reproducing the defect from its response to a synthetic change. The first supported comparison, addition, subtraction or Boolean literal on a changed function line is mutated. An execution marker distinguishes an unvisited expression from a surviving change. Successful and failed observations must repeat. Missing dependencies, non-assertion errors, timeouts, inconsistent results and absent assertions remain inconclusive. Review notes for skipped checks, empty exception handlers, mocks and tautologies are advisory. See the [20-change pilot](examples/test-evidence/).

## Read a matched-trial report

Suite JSON and HTML show k = 1, 2 and 3. For each comparable task with n attempts and c passes, [τ-bench](https://arxiv.org/abs/2406.12045) estimates pass^k as C(c,k)/C(n,k) and pass@k as 1 − C(n−c,k)/C(n,k). Three passes in four attempts give 50% and 100% at k = 2. Tasks have equal weight. SE describes variation across task estimates and is unavailable for one task. Independent trials are necessary to interpret these as probabilities. Repeated identical inputs measure reproducibility.

A task must have at least k attempts for every participating agent, contiguous attempt IDs, a common revision and sandbox, and no execution errors. Missing counts refer to unavailable first-k slots per agent. Time and estimated spend use the first k attempts per matched task, including failed attempts. Time sums individual durations even when runs overlap. A verified fix requires a changed file, a passing run, a valid failure control with the same command as a required positive check, and no failed reference or divergent probe. Each solved task counts once. A row is Pareto optimal if no competing priced row has both an equal or higher pass^k and an equal or lower cost per verified fix with one strict improvement. Missing prices or no fixes suppress the ratio and ranking. These estimates reflect configured costs. The separate cost import updates history and does not rewrite existing reports.
