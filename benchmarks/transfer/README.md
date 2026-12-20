# Repair evaluation on familiar and unseen programs

[Development workflow](https://github.com/AryanSaini26/CodeTrials/actions/runs/50671321355) · [Unseen workflow](https://github.com/AryanSaini26/CodeTrials/actions/runs/50670660257) · [All development patches](development.json) · [All transfer outcomes](holdout.json)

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

Run `python benchmarks/transfer/check_results.py` to validate the checked-in data. For clean replays use **Actions → Frozen transfer benchmark** and **Actions → Scoped development replay**. Both workflows allow manual dispatch. The second builds the test image, then runs one job per case. Compare the raw OUT rows with the JSON snapshots. A completed workflow means the measurements ran, including any failed repairs. Preserve these snapshots when trying a new strategy. Repeated attempts on QuixBugs are no longer blind.
