# Should the new selector run first on every patch?

**Keep the full suite running.** The trial caught at least one failure on 55 of 66 changes with a reproducible failure. That clears an illustrative 80% overall target. On changes that only failed for certain inputs, it caught 6 of 15. A team that cares about both groups would block the rollout.

## Replay the decision

Start in a CodeTrials checkout with Python 3.12 or 3.13, uv, curl and tar with XZ support. The [evidence archive](https://aryansaini.dev/evidence/rollout.tar.xz) contains a manifest, 206 job matrices and 820 receipt/result pairs. The download is about 272 KiB. The offline reviewer reads JSON without executing upstream code. It needs neither pytest nor Docker.

```sh
uv sync --frozen --no-dev
OUT="$(mktemp -d)"
curl -fLsS https://aryansaini.dev/evidence/rollout.tar.xz -o "$OUT/rollout.tar.xz"
echo "1b6d4719c53164ad5da78fc897e8cdd9e124964167e2670f9841d437bdab2099  $OUT/rollout.tar.xz" | sha256sum -c -
tar -xf "$OUT/rollout.tar.xz" -C "$OUT"
cp examples/jobs/rollout.csv "$OUT/changes.csv"
.venv/bin/codetrials freeze-rollout "$OUT/changes.csv" > "$OUT/plan.json"
cmp "$OUT/rollout.json" "$OUT/plan.json"
.venv/bin/codetrials review-rollout "$OUT/plan.json" \
  --expect-sha256 ae4f71fa9944d0a27c6250bc3dee0d19b6dbeff82cb45883fdf72cc35a4835d5 \
  --min-group-recall 80 --max-early-tests 1 --require-stable --format markdown
```

On macOS, replace `sha256sum -c -` with `shasum -a 256 -c -`. Stop if either file check fails. The last command deliberately exits 1. Remove `--format markdown` to inspect the per-change JSON. Remove the recall floor to report the outcome without blocking on that policy. A missing or inconsistent job exits 2 and withholds the whole comparison.

## Read the results

The control picks one test with the widest prior coverage of the module. The trial picks one test using [Stratum's neighboring statement coverage](https://github.com/AryanSaini26/CodeAtlas/tree/main/benchmarks/anchors). Both selected one test per change and ran that test twice.

| Seeded change | Recorded | With signal | Control caught | Trial caught | Both missed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unconditional return (`early`) | 51 | 51 | 4 | 49 | 2 |
| Conditional return (`guarded`) | 51 | 15 | 0 | 6 | 9 |
| Combined | 102 | 66 | 4 | 55 | 11 |

A change has signal when an unchanged test ID passes every baseline attempt and fails every full attempt under both schedules. All 36 unscored changes were conditional returns with no failure observed in these subsets. None of the 102 comparisons showed inconsistent attempts.

The conclusion depends on what a reviewer wants to preserve.

- **Detect the patch.** The trial gained 51 changes, lost zero and detected all four that the control detected. `--fail-on-change-loss` alone exits 0.
- **Preserve the warning.** On those four changes, each method caught a different test ID. Across 226 failing test and change pairs, the trial gained 55, lost four and missed 167 that control also missed. `--fail-on-test-loss` exits 1. See the [toolz line 40 replay](README.md#compare-two-selectors-on-one-inserted-line).
- **Account for work.** Each method recorded 204 early executions. Summed early job time rose from 87,349 ms to 93,369 ms. The difference of 6,020 ms includes collection and runner variability. `--max-extra-worker-ms 0` blocks the unconditional group. No end-to-end speedup was measured.

## Study limits

The [case list](rollout.csv) uses 14 insertion sites from [toolz](https://github.com/pytoolz/toolz/tree/451af60dec590a6010e2babdbf391ea8f815122f) and 37 from [jmespath.py](https://github.com/jmespath/jmespath.py/tree/2812594e69d43098ef60f81f4efc404c071b0418). Each site received both types of insertion. The two variants at a site are related. Multiple test failures can arise from one edit.

The toolz subset included `test_dicttoolz.py`, `test_curried.py` and `test_curried_doctests.py` (62 IDs). The jmespath.py subset included `test_functions.py` and `test_compliance.py` (925 IDs). The parent fixtures passed twice. Each candidate ran two full and two early jobs per selector on Linux x86_64 with Python 3.12.16 and pytest 8.4.2. Four shared baseline jobs plus eight jobs per change yield 820. The replay checks the stored reports. Fresh timings will vary.

The archive was assembled from previously recorded runs. These group labels and the 80% threshold illustrate a decision after measurement. No prospective validation or claim about naturally occurring production bugs follows. The tool relies on the selection's declared test edits. Test code remained fixed in this study. Recompute [Git-backed single comparisons](../../CLI_REFERENCE.md#compare-two-shortlists) when edited test files are a concern.

[Meta's account of predictive test selection](https://engineering.fb.com/2018/11/21/developer-tools/predictive-test-selection/) motivates separating a change-level warning from individual test recall. [Google's assessment of transition-based selection](https://research.google/pubs/assessing-transition-based-test-selection-algorithms-at-google/) discusses transitions and inconsistent tests. These sources informed the review design. The measurements above come only from this experiment.
