# Which added tests caught a defect?

In 20 historical Python changes, 11 added examples failed an assertion against the parent version and passed after the change. All 20 existing controls passed on both revisions. Four added examples already passed before the change. Five gave inconclusive results on the parent, including exceptions outside the assertion.

For each change we also tried one new defect on a changed line in the selected function.

| Outcome | Changes |
|---|---:|
| Only the added test detected it | 1 |
| Both detected it | 3 |
| Only the existing control detected it | 1 |
| Neither detected it | 4 |
| Inconclusive execution | 2 |
| No supported edit | 9 |

The [graph traversal change](https://github.com/TheAlgorithms/Python/blob/561cc383ec04ba61eb9bab5ae891ef5328551df9/graphs/check_bipatrite.py#L71) illustrates the one additional detection. The old example used an empty graph. The added graph referenced nodes missing from the adjacency map. Replacing the return value for a missing node with false made the added test fail twice. The old example never reached that line. This comparison concerns one existing example, not every test in that repository.

## Procedure

We selected 20 commits from [TheAlgorithms/Python](https://github.com/TheAlgorithms/Python/tree/9059f70e80e3be3c987b9e7c20d63f5053b0d440) after developing the detector on small local examples. We adjusted the history filters to obtain 20 eligible changes, then froze [the manifest](history.csv) before the first execution. This is a convenience sample of public corrections, including maintenance changes. It is neither a blind evaluation of an agent nor a random sample.

Selection favored standalone functions with a changed body and literal, direct-call doctest examples. Each row identifies the first unchanged example and first added or updated example by zero-based position in the changed function's doctests. We translated each into one equality assertion, used the commit's first parent for the original implementation, and compared the two assertions on fresh copies. See [all observation rows](observations.csv). Nearest-rank p95 of the 20 local audit calls was 895 ms, median 519 ms and maximum 5,979 ms on Python 3.12. These timings include subprocesses and exclude Git extraction.

For [negative controls](controls.csv), each existing assertion occupied both positions. No pair incorrectly reproduced a regression or attributed a new detection to the duplicate. Nine had no supported operator and one mutant run was inconclusive. No independent reviewer adjudicated the cases. Surviving edits can be equivalent. These observations are advisory and never block a merge.

## Replay

Use a disposable environment after reviewing the pinned sources. The replay executes Python. Clone the complete upstream history beside CodeTrials, then run from the CodeTrials root.

```sh
git clone https://github.com/TheAlgorithms/Python.git ../algorithm-history
uv run --frozen python examples/test-evidence/replay.py ../algorithm-history
uv run --frozen python examples/test-evidence/replay.py ../algorithm-history --negative-control
```

Both commands print CSV. Timings vary. The default unit tests validate the recorded rows offline.
