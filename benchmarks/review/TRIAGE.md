# Should a patch warning block a merge?

**No.** The CLI prioritizes a diff for inspection. A quiet result cannot establish that a patch is correct. It reports deletion-only edits, fewer branches, added literal returns and extra comparison conditions. These lexical signals can also occur in valid fixes.

I froze the [scorer](../../src/codetrials/triage.py) before measuring it on a separate Java dataset from [Ye, Martinez and Monperrus, Automated Patch Assessment for Program Repair at Scale](https://doi.org/10.1007/s10664-020-09920-w). The [pinned archive](https://github.com/ASSERT-KTH/drr/tree/02561f4e2208e1c9809532bd214eda0b7233ba3d) provides external labels, not production incidents. No third-party patch runs. Labels, filenames, repair tools and developer fixes are excluded from the scorer.

I grouped the 638 manifest rows by exact patch bytes. That removed 66 repeats and left 572 unique patches. One had conflicting labels. The 571 unambiguous patches produced these results.

| Output | Labeled overfitting | Labeled correct |
|---|---:|---:|
| Inspect first | 108 | 37 |
| Normal priority | 261 | 165 |

Of 145 alerts, **74.5%** corresponded to overfitting vs 64.6% in the whole set. Recall was just **29.3%**. The rules missed 261 overfitting patches and flagged 37 of 202 correct patches. Multiple patches can share a bug. This is a retrospective benchmark, with no measurement of time saved or reviewer decisions.

One local Python run spent 6.46 ms scoring 572 diffs including decoding, with 22.8 microseconds p95. Timing excludes disk, CLI startup, compilation and testing. The scorer makes no model calls.

```sh
export PYTHONPATH=src
python -m codetrials.triage change.patch
git clone --filter=blob:none --no-checkout https://github.com/ASSERT-KTH/drr.git /tmp/drr
git -C /tmp/drr sparse-checkout set Patches statistics
git -C /tmp/drr checkout 02561f4e2208e1c9809532bd214eda0b7233ba3d
python benchmarks/review/external_triage.py /tmp/drr
```

Source data are available from the authors under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The table is a new aggregate analysis. For prospective review decisions use the separate [shadow protocol](../../ADVISORY.md).
