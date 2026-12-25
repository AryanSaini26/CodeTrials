# Can a failing example guide the next repair?

A binary search passed every visible example yet discarded the right half of the array when the target was larger than the midpoint. A second patch lost track of the longest increasing subsequence. I wanted to see whether search could replace both patches without hand-writing their answers.

## How the search works

The [initial evaluation](holdout.json) attempted 31 programs, found 26 eligible and proposed 11 patches. Nine passed the withheld rows. This follow-up covers those 11, including both overfits. The other 20 retain their original outcomes. All of these tasks were already known.

1. Reconstruct each candidate from its original rank and verify the source, example and patch hashes.
2. Remove public inputs from the extra probes. Use the even positions for calibration (2,994) and reserve the odd positions for scoring (2,988). Each task uses its own order.
3. Start with the frozen patch. On a calibration failure, add just the first violating example to the required tests. Try scalar min/max updates in loops and the existing syntax edits, with a cap of 240 proposals per task. The search receives no withheld rows or scoring labels.
4. Freeze the first patch passing all calibration checks. Score it once on the withheld and reserved rows. An exhausted search returns no patch.

[The replay](refinement.json) tried 207 distinct candidates across the 11 programs. Nine original patches survived. Three counterexamples guided the binary search replacement and one guided the subsequence replacement. Across all 11, failures fell from 3 to 0 on 40 withheld examples and from 176 to 0 on 2,988 reserved probes. The shared generation rules and prior knowledge of these cases limit what that comparison establishes.

## A second check with different oracles

The [challenge script](challenge.py) reconstructs the two replacements by digest. It generates 1,000 distinct arrays per task with 8–64 elements and rejects overlaps with public or calibration and scoring inputs. The search never reads this script or its outputs.

| Task | Independent expectation | Original failures | Replacement failures |
| --- | --- | ---: | ---: |
| Binary search | Linear lookup with present, missing, below-range and above-range targets | 404 | 0 |
| Longest increasing subsequence | Quadratic dynamic programming over previous positions | 901 | 0 |

[See the inputs that first exposed each error](challenge.json). The generator was designed after the failures were known. These are two known programs with distinct integers. The comparison measures behavior on a bounded input distribution. It cannot establish a general repair rate, performance on new tasks or independent human review.

## Reproduce

Run [Benchmark replay → transfer-audit](../../.github/workflows/benchmark-replay.yml). It fetches the pinned QuixBugs revision and compares all four reports byte for byte in read-only, network-disabled containers. The search executes generated Python. Use the isolated workflow for the pinned corpus. The offline tests in [test_refinement.py](../../tests/test_refinement.py) check the saved evidence without running the candidates.
