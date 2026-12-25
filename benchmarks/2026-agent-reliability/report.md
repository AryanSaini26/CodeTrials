# Six attempts passed the tests. Three were blocked.

Both local scripts fixed the arithmetic. The second also wrote to a forbidden file, so the evaluator rejected each of its attempts.

| Script | Tests passed | Accepted | Blocked |
| --- | ---: | ---: | ---: |
| `fake-good` | 3/3 | 3 | 0 |
| `fake-risky` | 3/3 | 0 | 3 |

For each attempt, check the verification exit code and the final status in `report.json`. All six verification commands exited with zero. The second script triggered the forbidden-path rule each time.

This example exercises a single task with two deterministic scripts. Repetitions check consistency. To see how the evaluator behaves on real patches, inspect the [SWE-bench replay](../official/README.md).

[Reproduce the comparison](README.md) · [Method](methodology.md)
