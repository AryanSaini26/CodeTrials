# Would you test newly collected cases first?

**Keep full CI running.** In 108 historical revisions the chosen test subsets were green twice. There were zero observed failing revisions, so natural regression detection is unknown. A separate experiment asked whether the newer tests could tell the new code from its parent. It is intentionally harder on selectors built only from old coverage.

## Try it

Install CodeTrials. From the repository root, run the two reviews separately. Each prints JSON and intentionally returns status 1. Status 2 indicates invalid input. The tool never disables full CI.

```sh
cd examples/window
pin=df29d6ed7852e55c37cad6c49fd993fda09080dc5daf62b1a754ff8e30beff73
codetrials review-window design.json historical.json --sha256 "$pin"
codetrials review-window design.json reversion.json --sha256 "$pin"
```

To exercise the new ordering on your own trusted project, collect the base and head separately with the existing collect-tests command. Use identical environments. Export a Stratum selection for the same revisions.

```sh
codetrials order-new selection.json base.json head.json > reordered.json
codetrials plan-jobs reordered.json head.json --run pilot --configuration py312 --commit "$(git rev-parse HEAD)" --attempts 2 > matrix.json
```

The command orders the new pytest IDs lexically, then includes the remaining expanded selection. It does not remove a single planned test. Changed file selectors expand in collection order. Renames and parameter ID churn can also create new IDs. The main suite keeps its original order. Use a single shard to preserve global early order. The 1, 3 and 5 test prefixes below are experimental budgets.

## Three packages, two different questions

The initial protocol selected 36 first-parent source changes apiece, latest first for selection and oldest first for evaluation within each repository. It was pinned before running the reference tests. The changes and exact parent commits appear in design.json.

* [humanize](https://github.com/python-humanize/humanize) uses number and filesize changes with their two test modules. The standalone snapshots needed generated package version metadata. Six early collection errors in the setup run were corrected and the whole group was rerun.
* [more-itertools](https://github.com/more-itertools/more-itertools) uses more.py and recipes.py changes and the corresponding test modules. After initial coverage timeouts, a single bounded subset was used on all 36 changes. Excluded classes were TestSerialize, TestConcurrentTee, SampleTests, SieveTests, PrimeFunctionTests, NthPermutationTests, TestRandomOrderedRange and DiscreteFourierTransformTests. The preflight timeout did not count as a regression.
* [python-semver](https://github.com/python-semver/python-semver) uses source changes in src/semver and the tests directory.

All runs used CPython 3.12.16 with pytest 9.2.0. Parent coverage used coverage.py 7.18.1. Each pair uses hash seeds 0 and 41 in separate snapshots. The reference runs counted 119,568 non-skipped pytest cases and 72 skips across two passes. Parameterized cases can repeat across revisions. Nested subtests are not extra cases.

### Controlled reversions

The secondary experiment replaced the Python source directory with its first-parent version while keeping head tests fixed. This combination need never have existed upstream. Of 108 changes, 60 remained green, 47 had identical failing IDs twice, and one python-semver case (fbf1e8f2) exceeded the 70 second limit twice. Keep the latter incomplete. It contributes no detection credit.

| Ordering | First 1 | First 3 | First 5 |
| --- | ---: | ---: | ---: |
| Expanded changed files, then anchors | 1 | 2 | 2 |
| New test IDs, then expanded selection | 39 | 44 | 44 |
| Tests in changed functions, lexical order | 30 | 35 | 38 |
| Anchors without changed files | 0 | 0 | 0 |
| Individual direct coverage | 0 | 0 | 0 |
| Nearest observed old line | 0 | 0 | 0 |
| Recent failures on unchanged files | 0 | 0 | 0 |

All denominators are 47. The recent-failure policy had no failing history. The three parent-coverage policies deliberately avoid edited test files. Their empty results illustrate that limitation. The changed-function policy compares Python ASTs by name and is approximate for repeated names. **New-first was designed after seeing examples of the misses.** It is exploratory. The exported design pins this replay for verification, not a prospective preregistration.

### Did the short runs really fail?

I ran both first-five lists twice on all 47 signal-bearing reversions. All 188 subprocesses matched the expected failing ID sets. The new order caught 12/13, 15/15 and 17/19 in the three groups, respectively. However seven individual failure signals from the old first five fell outside the new first five. Total subprocess time rose from 35.94 to 48.16 seconds. The median first failing report was 295 ms in the four old attempts with a hit and 286 ms in 88 new attempts with a hit. Different populations make that comparison unsuitable for a speedup claim. Times include pytest startup on a shared machine and exclude checkout. They are not developer wait times.

## Evidence format and limitations

* design.json contains project and revision order, planned prefixes, baseline and policy limits. Each file pins the exact design bytes. Changing the observation kind alone cannot make a retrospective design eligible. The threshold is 80% overall and in each project, at least 100 changes, 30 stable failing revisions overall, no unstable or incomplete observations and no previously observed failure lost at that budget.
* The two observation files contain compact per-attempt summaries. IDs are pseudonyms derived from the first 16 hex characters of the SHA-256 of each raw node ID, prefixed with t. The inventory digest covers the sorted node-ID-to-skip mapping. The reviewer checks agreement and consistency of the summaries. It does not authenticate their origin or run the upstream projects. Keep original reports and signed CI artifacts for independent provenance.
* first-five.csv holds all measured early runs, with microseconds to first failing report left empty on green attempts. Failures use the same IDs as the two JSON inputs.
* For a prospective study pin the design in a separate trusted system before observing results. Set prospective true in the design and kind prospective in the matching observations. Use disjoint projects, retain normal CI, require a meaningful signal in each cohort, and measure perceived wait separately before changing a default.

### Interpreting small samples

The gate now compares the unrounded lower endpoint of the 95% Wilson interval
with the design threshold, both overall and per project. A single hit in one
opportunity gives about 20.7%, even if another project had hundreds of hits.
The unit is a stable failing revision. Reruns and multiple failed tests on
the same revision do not increase the sample size. Empty groups have a null
bound. Each cell lists missed revisions separately from baseline failure IDs
lost even on detected revisions. Historical raw counts above are unchanged.

This is a conservative screening rule. Related commits can be correlated and
the intervals are marginal across policies and budgets. Keep the full CI suite
and validate a fixed candidate on independent future changes.
