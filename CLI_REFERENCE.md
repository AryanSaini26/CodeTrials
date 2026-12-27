# Evaluator commands

Run `uv run codetrials COMMAND --help` for arguments. Work from the repository root.

| Task | Commands |
| --- | --- |
| Inspect outcomes without running code | `review-junit`, `review-pair`, `audit-harness`, `review-patch` |
| Freeze and verify a pytest matrix offline | `plan-jobs`, `verify-jobs` |
| Collect and run trusted local tests | `collect-tests`, `run-job` |
| Check and execute a suite | `validate`, `run`, `rerun` |
| Inspect a recorded run | `show`, `timeline`, `report`, `replay` |
| Compare and export | `compare`, `differential`, `export` |

## Verify pytest jobs

Use the [Stratum walkthrough](examples/jobs/) for a local example. Begin in a clean, trusted checkout. Install CodeTrials, pytest 8.4 and project dependencies in the same Python environment. Save outputs outside the checkout. Set `HEAD_SHA` independently from the reviewed revision and use a fresh `OUT` directory. Stratum needs both revisions and a coverage.py JSON file from `BASE_SHA` with per-test contexts labeled by that base commit. Keep the original selection, collection, expected matrix and receipts in trusted CI storage.

```sh
stratum test-plan --base "$BASE_SHA" --head "$HEAD_SHA" --coverage-json "$BASE_COVERAGE" \
  --limit 3 --format manifest > "$OUT/selection.json"
codetrials collect-tests --commit "$HEAD_SHA" > "$OUT/collection.json"
codetrials plan-jobs "$OUT/selection.json" "$OUT/collection.json" \
  --commit "$HEAD_SHA" --run "$RUN_ID" --configuration linux-py312 \
  --shards 2 --attempts 2 > "$OUT/expected.json"
```

`collect-tests` runs pytest collection on the reviewed commit. Use the normal full-suite configuration, without a selection filter. `plan-jobs` expands changed files in collection order and appends the exact selectors from the Stratum plan. Unknown paths, missing selectors and duplicate IDs invalidate the plan. A plan with no early selections still schedules the full suite.

Each batch splits round-robin into at most the requested number of nonempty shards. Attempts repeat the whole shard. Run every key from the `jobs` object, including later attempts when earlier ones fail. Keep the full suite independent of the early results. The following command runs only the first full shard once.

```sh
codetrials run-job "$OUT/expected.json" full-1-1 --out "$OUT"
```

Each worker checks the clean Git revision before and after running, matches Python, pytest, platform and machine to the inventory, and records pytest setup, call and teardown outcomes. It refuses to overwrite existing files. Save each `*.result.json` and its `*.receipt.json` even when the worker exits 1. An interrupted or partial job cannot satisfy the matrix. After all jobs, pass the receipts with their corresponding results in the same directories.

```sh
codetrials verify-jobs "$OUT/expected.json" "$OUT"/*.receipt.json --commit "$HEAD_SHA"
```

| Exit | Status | Meaning |
| --- | --- | --- |
| 0 | `passed` | Every scheduled observation passed. |
| 1 | `not_clean` | All jobs verified. At least one failure, error or skip remains in the history. |
| 2 | `invalid` | An expected job is missing or repeated, the matrix or artifact differs, or recorded execution is inconsistent. |

The JSON lists verified outcomes even when another job is invalid. Only complete evidence yields a `comparison`. `missed_by_early` includes any full-suite failure or error never seen failing early. `not_selected_failures` narrows that list to cases outside the early selection. `failed_every_full_attempt` requires at least two attempts. `recovered` records an earlier failure or error followed by a final pass in the same batch. Counts under `observations` include all repetitions.

### Limits of the evidence

* Run one matrix per configuration. The configuration label, declared base and choice of dependencies come from the caller. The commit and measured runtime are checked locally. Use a fresh environment to control ignored files and dependencies.
* Use a single pytest process per job. CodeTrials owns sharding and repetition. Disable plugins that independently retry, reorder or distribute cases. A skip is recorded separately from a successful test call.
* The SHA-256 values bind exact matrix and result bytes to receipts. Store the expected matrix and receipts independently from replaceable artifacts. Replacing a result and its trusted receipt together is outside this check. Hashes do not authenticate a worker.
* Per-job times cover pytest invocation through return, including collection. First failure time ends at the first failed pytest report. These timings exclude planning, scheduling and environment startup. They do not establish a speedup.
* Collection and execution load project code. Run only trusted code in an appropriate test environment. The JSON includes test IDs and parameter names. Console output can include assertion details.

## Compare JUnit reports

Save one report per revision using the same collection settings. For [pytest](https://docs.pytest.org/en/stable/how-to/output.html), run `pytest --junit-xml=before.xml` on the baseline and `pytest --junit-xml=after.xml` on the candidate. Retain both reports even when tests fail. Compare them from a checkout of CodeTrials.

```sh
uv run codetrials review-junit before.xml after.xml --fail-on-loss
```

The output tracks each test by its trimmed, case-sensitive `(classname, name)` pair, including parameter IDs. `findings` lists every pair except stable clean passes. `transitions` includes all tests found in either file. A rename appears as one removal and one addition.

| [Synthetic checkout example](examples/junit/) | Baseline | Candidate |
| --- | ---: | ---: |
| Tests reported | 6 | 9 |
| Final passes including retry recoveries | 5 | 7 |
| Clean passes in that report | 5 | 6 |
| Clean passes among the six original tests | 5 | 2 |

Only `PricingTest.tax` stays clean. `PricingTest.refund` improves from failed to passed. The other four original passes become failed, flaky, skipped and absent. `candidate_clean_on_baseline` counts both the stable pass and the fix. `lost_clean_passes` counts all four losses independently of gains.

| Gate | Blocks when |
| --- | --- |
| `--fail-on-regression` | A clean pass becomes a recorded `failure`. Errors are tracked separately. |
| `--fail-on-loss` | A clean pass becomes failed, errored, skipped, flaky or absent. |
| `--require-same-tests` | Any identity appears or disappears. |
| `--require-clean` | Any original test disappears or any candidate result is not a clean pass, including added tests. |

Valid input prints JSON and exits 0 by default. Combine flags to enforce any selected condition. A blocked report includes the reasons in `blocked_by` and exits 1. Invalid input exits 2 without emitting a comparison.

### Catch a test shard missing from both reports

If the same checkout shard disappears from both runs, `--require-same-tests` sees two identical test sets. Add `--manifest` to verify both files against a trusted inventory. Collect expected test IDs before splitting the suite into jobs and pin the list independently of both results.

```sh
uv run codetrials review-junit before.xml after.xml --manifest expected.json --fail-on-loss
```

Use the [same JSON format](#pin-the-evaluation-set) as `review-pair`. The [six-case example](examples/junit/manifest.json) matches [before.xml](examples/junit/before.xml). Set `suite` to the XML `classname` and `case` to the exact classname, a period and the full test name, including parameter IDs. For example, class `shop.Cart` and test `total[1.5]` become `{"case":"shop.Cart.total[1.5]","suite":"shop.Cart","repository":"sample/shop"}`. Case IDs must be globally unique.

Missing or unexpected IDs invalidate the comparison with exit 2 and diagnostics for each affected side. Update the approved inventory separately when tests change. Matching IDs add `manifest_sha256` to the report. The selected outcome gates still apply. XML verifies test presence only. Repository labels come from the inventory and the comparison cannot prove which worker actually executed a test.

### Evidence limits

* A clean pass means the report shows no adverse marker. A hidden retry cannot be inferred. Following [Maven Surefire](https://maven.apache.org/surefire/maven-surefire-plugin/examples/rerun-failing-tests.html), `flakyFailure` or `flakyError` indicates a final pass after retry. Exhausted retries keep the first `failure` or `error` and count as one test.
* Supply plain, nonempty XML up to 16 MiB per file with `testsuite` or `testsuites` containers. Every `testcase` needs a classname and name. Duplicate identities can be [ignored by CI tools](https://docs.gitlab.com/ci/testing/unit_test_reports/), so this command rejects them. Use separate comparisons for matrix jobs that reuse IDs. Declared totals must match the cases. Unsupported result markers, disabled cases and contradictory outcomes invalidate the report.
* Without a manifest, a test missing from both reports remains invisible. Even with a manifest, matching IDs cannot prove a test body stayed unchanged or establish why a result changed.
* Logs, assertion text and stack traces are excluded from the JSON. Review test IDs before sharing because parameter names can contain private values.

## Review a pair

Both arrays must contain the same unique, nonempty case IDs with matching suite names. Use `absent` for a missing verdict and `incomplete` for insufficient evidence. Exit 2 means invalid input. Exit 1 indicates a selected failure condition. Check the separate lists of observed regressions and lost coverage before making a decision.

### Pin the evaluation set

A [manifest](examples/review/manifest.json) is a JSON array with one `case`, `suite` and `repository` per task. Use globally unique case IDs. Pin this file in a trusted revision independently of the compared results. Without it, two runs can silently omit the same difficult task. With it, a missing, duplicate, unexpected or relabeled case invalidates the comparison. Represent unavailable decisions explicitly. The manifest SHA-256 identifies the validated entries sorted by case with sorted JSON keys, compact separators and ASCII escapes. It identifies the comparison set without authenticating the input files.

```sh
uv run codetrials review-pair examples/review/before.json examples/review/after.json --manifest examples/review/manifest.json
```

The JSON reports pass counts on the full task set. `gained_pass` and `lost_pass` include changes in coverage. `jointly_scored` counts cases where neither side was `absent` or `incomplete`. Only transitions between `passed` and either `failed` or `standard_failed` count as observed gains or regressions. The two lists of missing decisions can overlap.

With a manifest, the same counts and IDs appear under `repositories`. Both changes in percentage points use all tasks. The task-weighted result divides total net passes by task count and multiplies by 100. The repository-weighted result averages each repository's percentage-point change equally. A small project can move that average substantially.

| Optional gate | Exit 1 when |
| --- | --- |
| `--fail-on-repository-loss` | Any repository loses net passes, including lost coverage. Requires a manifest. |
| `--fail-on-regression` | Any confirmed pass becomes a recorded failure. |
| `--fail-on-loss` | Any pass disappears, including a missing decision. |
| `--fail-on-incomplete` | Either run reports `incomplete`. |
| `--fail-on-unscored` | Either run reports `incomplete` or `absent`. |

Combine flags to block on any selected condition. A valid comparison always prints the report before applying the gates. See the [500-task replay](benchmarks/agents/PAIRS.md) for an example where the full and jointly scored comparisons reach different conclusions.

## Audit a harness report

Pass a [JSON report](benchmarks/official/comparison.json) and [CSV controls](benchmarks/official/controls.csv). One row per issue and agent is required. The baseline must fail and the reference must pass. Each candidate must match the reference dataset, revision, image and check counts. The report classifies repair failures, broken previously passing tests and failures of both kinds. A valid report exits 0 even if some candidates failed. Invalid evidence exits 2. Pin both files to trusted sources because agreement between files cannot prove their origin.

The [historical checkout](ARCHIVE.md) preserves older commands and development instructions.

## Attribute test behavior

Run `codetrials audit-tests before.py after.py control.py added.py --function eligible`. The first two files are versions of one standalone Python module. Each test file imports it as `subject` and defines one zero-argument `test_*` function with a plain assertion. Use reviewed inputs in a disposable environment. Each child runs in a fresh directory with a two-second timeout and access to the current account.

The JSON separates a new assertion reproducing the defect from its response to a synthetic change. The first supported comparison, addition, subtraction or Boolean literal on a changed function line is mutated. An execution marker distinguishes an unvisited expression from a surviving change. Successful and failed observations must repeat. Missing dependencies, non-assertion errors, timeouts, inconsistent results and absent assertions remain inconclusive. Review notes for skipped checks, empty exception handlers, mocks and tautologies are advisory. See the [20-change pilot](examples/test-evidence/).

## Read a matched-trial report

Suite JSON and HTML show k = 1, 2 and 3. For each comparable task with n attempts and c passes, [τ-bench](https://arxiv.org/abs/2406.12045) estimates pass^k as C(c,k)/C(n,k) and pass@k as 1 − C(n−c,k)/C(n,k). Three passes in four attempts give 50% and 100% at k = 2. Tasks have equal weight. SE describes variation across task estimates and is unavailable for one task. Independent trials are necessary to interpret these as probabilities. Repeated identical inputs measure reproducibility.

A task must have at least k attempts for every participating agent, contiguous attempt IDs, a common revision and sandbox, and no execution errors. Missing counts refer to unavailable first-k slots per agent. Time and estimated spend use the first k attempts per matched task, including failed attempts. Time sums individual durations even when runs overlap. A verified fix requires a changed file, a passing run, a valid failure control with the same command as a required positive check, and no failed reference or divergent probe. Each solved task counts once. A row is Pareto optimal if no competing priced row has both an equal or higher pass^k and an equal or lower cost per verified fix with one strict improvement. Missing prices or no fixes suppress the ratio and ranking. These estimates reflect configured costs. The separate cost import updates history and does not rewrite existing reports.
