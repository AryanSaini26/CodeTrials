# Evaluator commands

Run `uv run codetrials COMMAND --help` for arguments. Work from the repository root.

| Task | Commands |
| --- | --- |
| Find earlier-only tests that expose lost behavior in four JUnit reports | [`recover-tests`](examples/rollout/#earlier-tests) |
| Compare a base, two branches and their merged tree | `replay-pair` |
| Transfer a reviewed expectation and rank sibling operations | `review-rule`, `rule-siblings` |
| Trace a decision, check committed effects or compare resume orders | `decision-trace` |
| Locate differences and replay earlier decisions | `compare-fixes` |
| Check a tool through schema conversion, approval and execution | `agent-check` |
| Rehearse a saved job across Python releases | `rollback` |
| Inspect outcomes without running code | `crossover`, `review-junit`, `review-pair`, `audit-harness`, `review-patch` |
| Freeze and verify a pytest matrix offline | `plan-jobs`, `verify-jobs` |
| Pin a rollout before execution and compare groups of changes | `freeze-rollout`, `review-rollout` |
| Compare early detections for two shortlists on one commit | `compare-selectors` |
| Check new failures and early misses across commits | `compare-jobs` |
| Collect and run trusted local tests | `collect-tests`, `run-job` |
| Check and execute a suite | `validate`, `run`, `rerun` |
| Inspect a recorded run | `show`, `timeline`, `report`, `replay` |
| Compare and export | `compare`, `differential`, `export` |

## Compare two branches and their merge

Run a reviewed plan against four disposable file trees. Requires Git 2.38 or newer and a local repository with the pinned commits and their common history. Review every revision, command and probe first. Commands run with your local permissions and environment.

```sh
uv run --frozen codetrials replay-pair examples/pair/plan.json \
  --repo ../sketches-go --out .codetrials/paired-review --trust-local-code
```

The [worked example](examples/pair/) explains the observation protocol, build commands and test export. The new output directory receives `review.md` and `report.json`. Each revision records its tree ID, completed attempts and per-input differences in operation order. Use `--timeout` for a per-command limit in seconds (default 60, maximum 600). Exit 0 means the combined tree passed with complete evidence. Exit 1 means it violated the plan. Exit 2 covers invalid inputs, conflicts, build failures or inconclusive evidence.

## Replay a review rule

```sh
d=examples/rules
uv run --frozen codetrials rule-siblings "$d/summary.py" observe "$d/first.py"
uv run --frozen codetrials review-rule "$d/timer.json" --source "$d/summary.py" --target "$d/first.py"
```

The first command parses Python without importing it. The second runs two trusted adapters and deliberately exits 1. Give only a report path for offline review. Exit 2 indicates incomplete or invalid evidence. [Review the plan, exception policy, minimization and pytest export](examples/rules/).

## Check an approval or workflow resume

```sh
d=examples/decision-trace
uv run --frozen codetrials decision-trace "$d/approval.json"
uv run --frozen codetrials decision-trace "$d/resume.json" --old "$d/trace_adapter.py" --new "$d/faulty.py" --sweep
```

Both examples intentionally exit 1. A valid comparison exits 0 when both routes meet their contracts. Inconclusive evidence and malformed input exit 2. The first command only reads observations. Providing both adapters runs trusted local Python code. [Review the contract, planning options and native test exports](examples/decision-trace/).

## Compare two fixes

```sh
uv run --frozen codetrials compare-fixes examples/compare/retrieval.json
```

See the [comparison guide](examples/compare/) for recorded cases, trusted local adapters, versioned history and test export. Differences are advisory. A complete comparison exits 0. Exit 2 means invalid arguments or incomplete evidence.

| Option | Effect |
| --- | --- |
| `--left`, `--right` | Run two trusted Python adapters with `observe(input)`. By default only supplied outcomes are read. |
| `--left-python`, `--right-python` | Select separate Python installations for the adapters. |
| `--history`, `--as-of` | Include an additional review archive or select a UTC timestamp at second precision. |
| `--replay-history` | Run missing accepted inputs matching the version, project and cutoff. Requires both adapters. |
| `--reduce` | Probe up to 128 deletions on the suggested discrepancy. Off by default. |
| `--timeout` | Per startup and operation, over 0 and at most 60 seconds. Default 5 seconds. |
| `--json` | Emit the full report including inputs, outcomes and contributor metadata. |
| `--test`, `--case`, `--choose` | Supply all three to export a new local pytest file with the selected `left` or `right` outcome. |

Use up to 64 distinct inputs including retrieved and reduced cases, and at most 256 review decisions. Keep private values out of reports. The [viewer](https://aryansaini.dev/codetrials/compare/) opens the JSON report locally.

## Check an agent tool

```sh
uv run --frozen codetrials agent-check requests.json --old before.py --new after.py \
  --old-python .before/bin/python --new-python .after/bin/python \
  --old-pins before.txt --new-pins after.txt --repeats 5 --json
```

The [adapter guide](examples/agent-check/) defines the suite, controls and trace fields. Run only trusted local code with synthetic data. Each side runs 2–10 fresh Python workers (default 2), each executing the suite in order. Each direct result must agree with the expected outcome. Every tool trace and environment fingerprint must agree across repeats. The CLI lists changed stages in execution order and compares the candidate to the explicit contract, even if the previous version was wrong too.

| Option | Effect |
| --- | --- |
| `--old`, `--new` | Required Python adapter files. Use the same file for both when changing only dependencies. |
| `--old-python`, `--new-python` | Select interpreters. Each defaults to the running Python. |
| `--old-pins`, `--new-pins` | Verify the listed `package==version` lines in each worker. Extra distributions are allowed. |
| `--timeout` | Limit startup and each operation separately to 0.05–120 seconds. Default 30. |
| `--summary`, `--json` | Append a Markdown job summary or print a redacted JSON report. |
| `--export` | Write a private pytest regression test, candidate adapter source, logical request and optional pins to a new directory. |

The suite accepts up to 64 uniquely named requests. Each file or worker message is limited to 256 KiB. Case labels appear in reports. A candidate meeting every expectation exits 0. A reproducible candidate deviation exits 1, including a pre-existing failure. Missing evidence, invalid inputs, a changed direct control or inconsistent traces exit 2. An export selects the first candidate failure, otherwise the first repaired case or first passing case. Use independent fixtures and supply adapter dependencies before replay.

## Check a rollback

```sh
uv run --frozen codetrials rollback case.json --old before.py --new after.py \
  --old-python /path/to/old/bin/python --new-python /path/to/new/bin/python \
  --old-pins old.txt --new-pins new.txt --json
```

Supply a case and **trusted local adapters**. They execute with your account permissions. See [the adapter contract and worked examples](examples/rollback/) for the required functions and policies. No service credentials are needed.

| Option | Meaning |
| --- | --- |
| `--old`, `--new` | Required adapter files. Use the same adapter twice to compare two environments. |
| `--old-python`, `--new-python` | Interpreter paths. Both default to the current Python, in separate processes. |
| `--old-pins`, `--new-pins` | Optional plain `package==version` lines verified against installed distributions. Extra packages are allowed. |
| `--timeout` | Seconds per startup and operation, 0.05 to 120, default 10. |
| `--summary FILE` | Append a Markdown report. For GitHub Actions use `--summary "$GITHUB_STEP_SUMMARY"`. |
| `--json` | Emit a machine-readable result instead of Markdown. |
| `--export NEW_DIRECTORY` | Save a private, locally runnable pytest bundle for a conclusive case. Includes fixture contents and local paths. |
| `--probes` | Maximum deletion attempts during export of a failing case, 0 to 250, default 40. |

Exit 0 means the declared checks passed. Exit 1 means a supported handoff changed an expected fact or was explicitly rejected. Exit 2 means a failed control, invalid setup, adapter error, timeout or unstable replay. Excluded paths provide no evidence of compatibility.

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

## Compare two verified runs

For a self-contained example, run the following from the CodeTrials checkout with Git and the development dependencies installed. The [cart example](examples/jobs/paired.py) writes two synthetic commits and a hand-picked Stratum-format selection. It runs the baseline full suite twice and repeats both the candidate shortlist and the independent full suite twice.

```sh
OUT="$(mktemp -d)/cart"
uv run python examples/jobs/paired.py "$OUT"  # Expected exit 1 for the seeded regression
BASE_SHA="$(git -C "$OUT/repo" rev-parse HEAD^)"
HEAD_SHA="$(git -C "$OUT/repo" rev-parse HEAD)"
uv run codetrials compare-jobs "$OUT/base" "$OUT/head" \
  --base "$BASE_SHA" --commit "$HEAD_SHA" --repo "$OUT/repo" \
  --fail-on-regression --fail-on-unattributed
```

The discount test passed twice on the baseline and failed twice on the candidate. Only the quantity test ran early. Both commits failed it. The snapshot failed and recovered, the refund test started passing and the subtotal stayed green. Each commit finishes with three passes. The number that passed on every attempt falls from three to two.

### Use your own runs

1. Retain a [verified job matrix](#verify-pytest-jobs) on each revision. The baseline can use empty `changed_tests` and `selectors` lists for a full-only run. Use distinct run IDs and commits, the same configuration, runtime, shard count and attempt count. Set the candidate selection's `base` to the baseline commit.
2. Put each run's `expected.json`, `*.receipt.json` and `*.result.json` together in its own directory. Supply both full commit IDs independently. The command rechecks every raw pair against its matrix and ignores cached `review.json` summaries. It rejects missing, duplicate or unexpected jobs and orphan results.
3. Prefer `--repo CHECKOUT` when both commits are available locally. It adds all paths changed between the two Git trees to the candidate plan's changed tests. This covers cases such as doctests in edited application files. Without it, only paths declared in the selection are known to have changed. The report records the source as `test_file_evidence`.

The comparison matches exact pytest node IDs across full runs. Each ID receives one classification. Added and removed IDs take priority, then files marked changed, mixed histories and skips. For the remaining IDs, a `new_failure` requires a pass on every baseline attempt and a failure on every candidate attempt. Errors have their own category. A single scheduled attempt supplies just one observation. Repeat attempts to check consistency.

The `early` section credits a new failure only if every early attempt also failed for that ID. Misses include unselected IDs as well as selected tests that errored, skipped or passed on any early attempt. `existing_failures_seen` records previous failures observed failing at least once early. The optional `unattributed_failures` list flags consistent candidate failures on edited or new tests, or with a mixed, skipped or errored baseline.

| Policy | Block when |
| --- | --- |
| `--fail-on-regression` | An unchanged matching test goes from all passes to all failures. |
| `--fail-on-unattributed` | Any consistent candidate failure lacks a comparable baseline pass or failure. |
| `--fail-on-loss` | Any baseline clean pass disappears, skips, errors or fails even once in the full suite. |
| `--require-same-tests` | A node ID is added or removed. |
| `--require-clean` | Any candidate full or early attempt has a non-pass, or a baseline ID disappears. |

Policies combine. Exit 0 (`reported`) means the evidence was comparable and no requested policy blocked. By default this includes failing runs. Exit 1 (`blocked`) lists all triggered policies. Exit 2 (`invalid`) withholds the comparison when inputs fail verification or the runs are incompatible.

The report includes ordered full and early outcomes for each finding. It omits unchanged clean passes unless the early run disagrees. `expected_sha256` identifies the raw matrix. `results_sha256` covers a compact sorted JSON map of verified job IDs to result hashes. Retain the raw files for replay.

The distinction between new, existing and resolved outcomes follows [GitLab's test reports](https://docs.gitlab.com/ci/testing/unit_test_reports/). Preserving mixed histories helps reviewers [investigate inconsistent tests](https://docs.pytest.org/en/stable/explanation/flaky.html). An unchanged ID and file can still depend on changed helpers, environment, execution order or data. The comparison classifies observations and cannot prove the cause of a failure or establish that two assertions failed for the same reason. The [job evidence limits](#limits-of-the-evidence) apply to both runs.

## Compare two shortlists

Use this when changing which tests run first. The [checkout example](examples/jobs/review_selectors.py) creates a synthetic change to three rates, runs the original full suite twice, then runs each shortlist and its own full suite twice. The two hand-picked lists have the same size and catch the same number of failures.

```sh
OUT="$(mktemp -d)/quote"
uv run python examples/jobs/review_selectors.py "$OUT"  # Expected exit 1
uv run codetrials compare-selectors "$OUT/base" "$OUT/control" "$OUT/trial" \
  --base "$(git -C "$OUT/repo" rev-parse HEAD^)" --commit "$(git -C "$OUT/repo" rev-parse HEAD)" \
  --repo "$OUT/repo" --max-early-tests 2 --require-stable --require-signal --fail-on-loss
```

| New failure | Control | Trial | Result |
| --- | --- | --- | --- |
| Discount | Failed twice early | Omitted | Lost |
| Shipping | Failed twice early | Failed twice early | Both |
| Tax | Omitted | Failed twice early | Gained |

The second command replays the files offline. It also exits 1 because the discount warning disappeared. Omit `--fail-on-loss` for an unblocked report.

For your own run, use the [job directories described above](#use-your-own-runs). Freeze each selection before dispatch, keep the full suite independent of early outcomes, and assign three distinct run IDs. Use at least two attempts, identical runtime and configuration labels, and equal shard and attempt counts across all three runs. Both candidate plans must target the same commit from the same baseline with identical ordered collections and declared test edits. An empty shortlist is valid. Include `--repo` to check edited files against Git. Otherwise the command relies on the plan's declared edits.

The denominator is shared. An unchanged test ID must pass every baseline full attempt and fail every full attempt in both candidate runs. Added, removed and edited tests, existing failures, skips, errors, mixed full outcomes and disagreement between the two full runs are excluded. The report groups exclusions by reason. A detection requires failures on every early attempt. A selected test that passes once early counts as a miss and carries a disagreement flag. If the denominator is empty, both recall values are `null`.

| Option | Block when |
| --- | --- |
| `--fail-on-loss` | At least one detection is lost, even if others are gained. Misses shared by both lists are shown in `neither`. |
| `--require-stable` | Full attempts vary, the two full runs disagree, or a candidate's early outcomes differ from its full outcomes. |
| `--require-signal` | No failure qualifies for scoring. |
| `--max-early-tests N` | More than N distinct test IDs ran early in the trial, including mandatory tests from edited files. |

Policies combine. Exit 0 reports the observations. Exit 1 lists every triggered policy. Exit 2 rejects invalid evidence or controls before scoring. `early_executions` includes repeats. `early_job_ms` sums recorded early job times across attempts and shards. Concurrent jobs overlap, so this sum cannot establish wall-clock savings.

[Google's study of transition-based selection](https://research.google/pubs/assessing-transition-based-test-selection-algorithms-at-google/) and [Meta's account of handling inconsistent failures](https://engineering.fb.com/2018/11/21/developer-tools/predictive-test-selection/) motivate the repeated comparisons. The unit here is a test ID. Multiple failures can come from one fault. Two consistent attempts cannot establish causality or rule out intermittent behavior. The [job evidence limits](#limits-of-the-evidence) apply to all three runs.

## Review a selector rollout

Start with [the recorded 102-change study](examples/jobs/rollout.md) or prepare your own plan. Use a consistent pair of selector strategies across changes. Decide the groups, minimum number of affected changes and budget before observing outcomes.

1. Generate three [job matrices](#verify-pytest-jobs) per change. Use one directory per run, each with `expected.json`. A baseline may be reused across changes. Give the control and trial unique directories and run IDs within each comparison. The [single-comparison requirements](#compare-two-shortlists) apply.
2. Put a [CSV](examples/jobs/rollout.csv) beside the directories. Use the exact header `id,group,base,head,baseline,control,trial`. Provide the change label, group, full parent and candidate commit IDs, then the three directory names. Labels and names start with an ASCII letter or digit and use only letters, digits, dots, underscores and hyphens. Each candidate revision can contribute once. Use separate manifests for different experiments on the same revision.
3. Pin the matrices before dispatch. Keep the manifest digest in an independent CI output or review record. Then run every planned job, retaining each receipt and result in its own run directory, even on failure.

```sh
codetrials freeze-rollout changes.csv > rollout.json
sha256sum rollout.json
```

After collecting the files, supply the saved digest as `PLAN_SHA`. The second command below writes the same decision as a [GitHub job summary](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands#adding-a-job-summary).

```sh
codetrials review-rollout rollout.json --expect-sha256 "$PLAN_SHA" > review.json
codetrials review-rollout rollout.json --expect-sha256 "$PLAN_SHA" \
  --min-group-recall 80 --min-group-changes 10 --require-stable \
  --format markdown >> "$GITHUB_STEP_SUMMARY"
```

The JSON run above is report-only. The summary run enforces the stated policies. The summary uses group and change labels and omits raw test names and filesystem paths. Use public-safe labels when sharing it. JSON includes raw test IDs.

| Policy | Block a group when |
| --- | --- |
| `--min-group-recall P` | The trial catches fewer than P percent of eligible changes, or no change qualifies for scoring. P is a whole number from 0 to 100. |
| `--min-group-changes N` | Fewer than N changes have a comparable failure. |
| `--fail-on-change-loss` | The trial misses every eligible failure on a change control detected. |
| `--fail-on-test-loss` | The trial misses any individual failure control detected, even when the trial detects the change elsewhere. |
| `--require-stable` | Any repeated full outcomes vary, candidate full outcomes disagree or early outcomes conflict with full results. |
| `--max-early-tests N` | The trial selects more than N distinct IDs on any one change, including unscored changes. |
| `--max-extra-worker-ms N` | Summed trial early worker time exceeds control by more than N milliseconds in this group, including all attempts and shards. |

Group policies combine. Exit 0 is a report, 1 means a policy blocked and 2 indicates invalid inputs. No partial score is issued for an invalid plan or missing job. `overall` pools counts for context only. No eligible failures gives null recall. Worker time excludes full jobs and queue delays. Use comparable hardware, shard counts and repetition counts when interpreting cost.

The manifest pins the identities of expected matrices. Receipts link recorded jobs to those matrices. This checks consistency and completeness for the frozen list. Keep the manifest digest separately, trust the workers and review the original sampling criteria. The tool cannot identify omitted changes outside the list or verify which algorithm produced a selection. This offline batch mode relies on declared edits in each selection. See [evidence limits](#limits-of-the-evidence).

## Check release compatibility

```sh
uv run codetrials crossover aa.xml ab.xml ba.xml bb.xml --fail-on-loss
```

Supply old tests on old and new code, followed by new tests on old and new code. The results separate upgrade risk from rollback risk and require comparable test IDs per row. See the [fixed-suite example](examples/junit/RELEASES.md#check-an-upgrade-and-a-rollback-together) for event counts, gates and limits.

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

### Compare pytest subtests

Add `--pytest-subtests BEFORE AFTER` with independently counted subtest events from each run. This mode verifies a single pytest suite and scores failures by parent. See the [four-run example and counting hook](examples/junit/RELEASES.md). Use `--counts-only` to skip building the findings list and hide paths and test IDs from report and manifest validation errors. Exit codes and gate decisions are unchanged.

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

## Check an MCP release

`codetrials check-release [SAMPLES] [--replay] [--catalog CURRENT] [--old-catalog BASE] [--repro NEW_PRIVATE_FILE] [--fail-on-rejection]`

Install the optional `mcp` extra. Provide samples, a complete tool list, or both. The machine-readable report covers both upgrade and rollback. The default reports findings. With the policy flag, rejection returns 1. Invalid or incomplete comparisons return 2. Reproducers contain raw data. See [fixture limits, GitHub Actions and examples](examples/rollout/#check-a-release).
