# Repair evaluation on familiar and unseen programs

[Development workflow](https://github.com/AryanSaini26/CodeTrials/actions/runs/50671321355) · [Unseen workflow](https://github.com/AryanSaini26/CodeTrials/actions/runs/50670660257) · [All development patches](development.json) · [All transfer outcomes](holdout.json)

## Cross-task verification of every selected patch

[Benchmark replay → transfer-audit](../../.github/workflows/benchmark-replay.yml) · [Inspect all 31 outcomes](audit-results.json) · [Review input specifications](audit.py) · [Content lock](audit-lock.json)

The original search selected 11 patches across 31 programs. Each patch passed every visible example. Two broke on the withheld examples. How often would they fail on different inputs?

The verifier reconstructs each candidate at the recorded AST rank. It checks the edited line and SHA-256 against the original snapshot **before** executing the candidate. The search budget and rule set are unchanged. No patch is reselected or retried. For the other 20 programs, the report verifies the original dataset and split counts and retains the original outcome. It does not claim to have executed a candidate when none was selected.

| Evaluation of the 11 frozen patches | Input cases | Failing cases | Patches passing every case |
|---|---:|---:|---:|
| Original visible split | 46 | 0 | 11 |
| Original withheld split | 40 | 3 | 9 |
| Additional disjoint inputs | 5,982 | 264 | 9 |

**Two counterexamples.** In `find_in_sorted`, searching for 0 in `[-2, -1, 0]` returned −1 instead of index 2. That patch failed 15 of 217 extra inputs. In `lis`, the proposed fix reported 1 for `[0, -2, -1]`, overlooking the increasing subsequence `[-2, -1]`. It failed 249 of 873 extra inputs.

The supplemental domains cover short arrays, ordered searches, small integers, legal peg transfers, pairs of short strings, unique permutations, positive triangle sizes and valid postfix expressions. Binary search uses distinct values where multiple indices would otherwise be valid. The verifier removes exact inputs from both public splits before querying the pinned upstream reference implementation. It validates each reference against all original rows, stops on reference errors and records the input digest, counts and first failing example for each patch.

**Limits.** These are deterministic follow-up probes designed after the original outcomes were known. They use the upstream correct programs as oracles. Shared bugs can still escape. Some tasks contribute more inputs than others. Report the program counts separately from the number of inputs. The nine complete passes do not establish correctness on all possible inputs. These patches came from a rules-based editor. This audit evaluates verification across tasks without measuring a language model.

In GitHub Actions, select **Benchmark replay**, then pick **transfer-audit** as the experiment. It checks out the pinned QuixBugs revision, mounts it read-only and compares the replay byte-for-byte against the published report. The command inside the network-disabled Python 3.12 container is `python -B /code/audit.py /tasks`. The [Benchmark replay → transfer-audit](../../.github/workflows/benchmark-replay.yml) includes the exact container flags. Use only the pinned sources. Run `uv run pytest -q tests/test_transfer_audit.py` for a quick offline snapshot check without executing patches.

## Ten historical bugs

The [previous editor](../paired) passed two affected upstream test files unchanged. The revised [scope editor](../paired/scoped.py) produced one candidate per issue using its prompt, the original source and the cached first Stratum hit. It now handles padding sentinels, validation before consumption, absent versus falsey values, empty caches, integer overflow and rounding boundaries.

**All 10 candidates passed. Five fit on a single source line.** The other five replace one statement with a block of up to ten lines. These are deliberately specialized rules written on the development cases. They include the previously reviewed duration guard and a corrected error message after a [first replay](https://github.com/AryanSaini26/CodeTrials/actions/runs/50671085434). Do not interpret this as a blind model score or a like-for-like one-line gain.

| Case | Proposal | Lines after edit | Upstream tests passed |
|---|---|---:|---:|
| m22 | Shared padding marker | 1 | 622 |
| m23 | Size validation before iteration | 5 | 622 |
| m24 | Presence check for callable key | 1 | 621 |
| m31 | Presence check for validator | 1 | 620 |
| m43 | Preserve peeked items when cache capacity is zero | 10 | 604 |
| p7 | Preserve large integers | 1 | 234 |
| p10 | Round only multi-year periods | 1 | 392 |
| p11 | Recalculate precision after rounding | 3 | 240 |
| p12 | Collapse a unit denominator | 3 | 232 |
| p13 | Carry a rounded value to the next size unit | 8 | 76 |

The [runner](../paired/development.py) proposes a patch on the original revision before loading the reference revision. Each offline Docker run checks the parent, upstream fix and patch against the same affected test file. Test IDs must hash identically across revisions. Counting failures alone is misleading because a single pytest test can report multiple failing subtests. The parent must fail the targeted assertion and at least one upstream check while passing a control. Both edited versions must pass the original checks and the full affected file. Counts overlap across revisions and should not be summed.

## Separate unseen benchmark

The [frozen revision](https://github.com/AryanSaini26/CodeTrials/tree/05ac0038e149b1b4245d2ecc261c767729ed7364/benchmarks/transfer) predates the first execution on [QuixBugs](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf). These public programs were held out during development. The editor calls no pretrained model. It gets the buggy program directly, so this measures repair with visible examples, not localization.

The [search](search.py) enumerates up to 200 distinct single-site AST changes per program. The [harness](holdout.py) removes repeated JSON rows, then uses zero-based even rows for selection and odd rows for evaluation. It freezes the first candidate that passes the visible rows. No retries use held-out feedback. The reference implementation is used only for eligibility, never as a proposal. Programs execute in a resource-limited offline container. Both splits are public and logically separated in the same harness, so this is a reproducible experiment, not a secure evaluation service.

| Outcome | Programs |
|---|---:|
| Selected patch passed held-out examples | 9 |
| Passed visible examples only | 2 |
| No patch within search budget | 15 |
| Reference failed the harness | 4 |
| No visible failing example | 1 |

**9/31 attempted (29.0%), 9/26 eligible (34.6%).** The nine passing patches cleared 31 held-out examples. The denominator excludes nine graph tasks up front because they require object fixtures. The four reference exclusions were knapsack, levenshtein, longest_common_subsequence and sqrt. Quicksort had no visible failure. The two overfits were find_in_sorted and lis. Some splits contain only two held-out examples. Passing these does not prove semantic equivalence or production readiness.

## Reproduction

Run `python benchmarks/transfer/check_results.py` to validate the checked-in data. In GitHub Actions, open **Benchmark replay**. Run **transfer-audit** for the frozen results and **scoped** for the development replay. The second job builds the test image, then runs one job per case. Compare the raw OUT rows with the JSON snapshots. A completed workflow means the measurements ran, including any failed repairs. Preserve these snapshots when trying a new strategy. Repeated attempts on QuixBugs are no longer blind.

### Timing sensitivity of the original search

A fresh run of all 31 programs reproduced every selected edit and both overfits. One exclusion was unstable. The recursive reference for `longest_common_subsequence("thisisatest", "testing123testing")` completed in 116–119 ms on three of five isolated repeats and hit the 120 ms deadline twice. When the reference completes, the search finds no patch. The original 9/26 eligible becomes 9/27 on those runs. **9/31 attempted** is stable here. The historical file remains unchanged.

Use the frozen-patch audit to check the exact edits independently of task eligibility. The audit treats timeouts as execution errors. Its generated inputs cover finite domains and use upstream code as an oracle. They cannot prove correctness outside those domains.

## Assisted regression replay

[Task-specific edits](regression.py) · [All results](regression-results.json) · [Pinned program sources](regression-lock.json)

Can we reproduce a working fix for each of the 31 attempted programs once we know the problems? This separate regression suite retains the nine passing edits by hash. It applies 22 AI-assisted, task-specific corrections after inspection of the programs and examples, including fixes for the two overfits. Those edits do not enter the search algorithm. The runner uses a two-second limit per example. It does not retest the nine excluded graph problems.

| Check | Result |
|---|---|
| Original example comparator, including its numerical tolerance | 240/242 examples across 30 fully matching programs and one partial match |
| Square-root specification | Both mismatches met the specified absolute error bound |
| Additional differential inputs for the original 11 selected tasks | 5,982/5,982 matched the upstream implementations after correcting the two overfits |

For inputs 27 and 33, the Newton iterates differed from the example outputs. Absolute errors against Python's square root were approximately 0.000024 and 0.000103, below the requested 0.01 and 0.05. The [original comparator](holdout.py) still marks both mismatches. The report preserves those zero-based row indices and records the specification comparison separately. CI checks the entire report, including the mismatches, for changes.

The [Benchmark replay → transfer-audit](../../.github/workflows/benchmark-replay.yml) runs both audits. The second command is `python -B /code/regression.py /tasks`. Only use the pinned sources in a disposable, offline sandbox. This measures regression coverage after assistance. It is neither an unseen repair score nor an independent human review.
