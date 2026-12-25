# Evaluator commands

Run `uv run codetrials COMMAND --help` for arguments. Work from the repository root.

| Task | Commands |
| --- | --- |
| Inspect outcomes without running code | `review-pair`, `audit-harness`, `review-patch` |
| Check and execute a suite | `validate`, `run`, `rerun` |
| Inspect a recorded run | `show`, `timeline`, `report`, `replay` |
| Compare and export | `compare`, `differential`, `export` |

## Review a pair

Both arrays must contain the same unique, nonempty case IDs with matching suite names. Use `absent` for a missing verdict and `incomplete` for insufficient evidence. Exit 2 means invalid input. Exit 1 indicates a selected failure condition. Check the separate lists of observed regressions and lost coverage before making a decision.

## Audit a harness report

Pass a [JSON report](benchmarks/official/comparison.json) and [CSV controls](benchmarks/official/controls.csv). One row per issue and agent is required. The baseline must fail and the reference must pass. Each candidate must match the reference dataset, revision, image and check counts. The report classifies repair failures, broken previously passing tests and failures of both kinds. A valid report exits 0 even if some candidates failed. Invalid evidence exits 2. Pin both files to trusted sources because agreement between files cannot prove their origin.

The [historical checkout](ARCHIVE.md) preserves older commands and development instructions.
