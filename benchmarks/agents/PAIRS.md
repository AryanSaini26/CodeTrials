# What changes when both submissions have a verdict?

Warp resolved 355 of 500 issues and Bloop resolved 356. The difference looks like one additional repair. Compare the same issue IDs and 51 changed their pass status.

| Warp to Bloop | Issues |
| --- | ---: |
| Both resolved | 330 |
| Both unresolved | 116 |
| Unresolved to resolved | 23 |
| Resolved to unresolved | 25 |
| Missing log to resolved | 3 |
| Missing generation to unresolved | 3 |

On the 494 tasks scored for both submissions, Bloop resolved **two fewer** issues. The three passes on cases with missing Warp logs account for the reversal. Neither figure tells us what Warp would have done on those missing cases. The full denominator measures confirmed coverage. Restricting to the intersection describes only the subset observed for both.

## All ten pairs

The sample includes every pair of the [five submissions](archive.py) already used for the patch study. Dates determine direction. These are independent submissions with different methods, budgets and dates. A lost pass identifies a case to inspect. It does not establish a software regression or a causal effect.

| Earlier | Later | Gains | Losses | Net | Both scored | Net on both | Task Δ (pp) | Repo Δ (pp) | Repos down |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 20241208_gru | 20250415_openhands | 82 | 38 | +44 | 499 | +44 | +8.80 | +10.26 | 2 |
| 20241208_gru | 20250612_trae | 106 | 15 | +91 | 499 | +91 | +18.20 | +14.75 | 2 |
| 20241208_gru | 20250623_warp | 95 | 25 | +70 | 494 | +73 | +14.00 | +18.14 | 0 |
| 20241208_gru | 20250710_bloop | 94 | 23 | +71 | 500 | +71 | +14.20 | +19.50 | 0 |
| 20250415_openhands | 20250612_trae | 60 | 13 | +47 | 498 | +46 | +9.40 | +4.49 | 2 |
| 20250415_openhands | 20250623_warp | 48 | 22 | +26 | 493 | +28 | +5.20 | +7.88 | 1 |
| 20250415_openhands | 20250710_bloop | 51 | 24 | +27 | 499 | +26 | +5.40 | +9.23 | 1 |
| 20250612_trae | 20250623_warp | 22 | 43 | -21 | 493 | -17 | -4.20 | +3.39 | 5 |
| 20250612_trae | 20250710_bloop | 23 | 43 | -20 | 499 | -20 | -4.00 | +4.75 | 5 |
| 20250623_warp | 20250710_bloop | 26 | 25 | +1 | 494 | -2 | +0.20 | +1.36 | 3 |

Both percentage-point columns use all 500 issues. Task Δ counts each issue equally. Repo Δ averages the change in pass rate across twelve repositories, assigning equal weight to each. The last column counts repositories where confirmed passes fell. Gains and losses include changes in missing evidence.

Weighting can also reverse the sign. Bloop resolved 20 fewer issues than Trae overall, yet the average repository change was +4.75 percentage points. Django alone accounts for 231 issues, and 16 of the net losses. Flask contributes one issue. Always inspect the denominators before choosing a release rule.

## Reproduce offline

```sh
uv run python benchmarks/agents/compare_labels.py
uv run python benchmarks/agents/compare_labels.py --json
```

The second command includes every transition count, gain and loss ID by repository. No model, container or network call is required. The [test](../../tests/test_paired_review.py) checks the manifest identity, full denominators and the reversal above.

The independent [task list](../transfer/repository-results.json) supplies 500 unique case IDs and repository membership. The [label matrix](labels.csv) encodes the five [archived result files](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified) under each submission's `results/results.json`. P means resolved, A means no generation, I means no logs and U means none of those three. U is a published non-resolution, which can have several causes. It does not identify a particular failed assertion.

The replay reconstructs each original result file from its column using the upstream formatting and checks the full SHA-256 digest. It then verifies the task set and suites against the same independent manifest for all pairs. This is secondary analysis of archived labels. All 50 overlapping labels match the controls for the [separate harness run](../official/README.md) on ten SymPy issues.
