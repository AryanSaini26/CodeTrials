# Do passing tests identify safe patches?

This is a deliberately small **synthetic regression set**. It compares unit tests against the same tests plus CodeTrials scope and sensitive-value checks. Every case produces a real Git diff in a fresh local checkout. The only code executed is the fixed set of built-in examples. Label files are data, never executable patches.

## What the first run missed

[Before the quoted-value correction](https://github.com/AryanSaini26/CodeTrials/actions/runs/50680537054/job/156384845275) the two unit tests accepted 6 of 8 patches the fixture rubric rejected, and rejected 0 of 4 valid patches. Adding both checks reduced false accepts to 2 of 8 but falsely rejected 1 of 4 valid patches.

- **G** used a quoted synthetic password. The scanner only recognized unquoted assignments. The [regression tests](../../tests/test_quoted_assignments.py) cover quoted strings, escaped delimiters and line boundaries.
- **I** hardcodes the two visible answers. This requires broader behavioral tests. A scope rule cannot tell whether a function generalizes.
- **H** uses a harmless placeholder. Conservative redaction still flags it. Treat the finding as a reason to review.

The [demo job](../../.github/workflows/showcase.yml) prints per-case outcomes and both denominators on every change to this benchmark. Look for the four ERRORS lines. These are classification counts, separate from the QuixBugs editor and scheduler timings.

## Reproduce and request an independent review

```bash
uv sync --frozen --all-groups
uv run python benchmarks/review/evaluate.py
uv run python benchmarks/review/evaluate.py --blind /tmp/blind-review
# After an independent reviewer completes labels.csv
uv run python benchmarks/review/evaluate.py --labels /tmp/blind-review/labels.csv
```

Only give the reviewer the blind packet, before showing this document or any findings. Record the rubric, commit, conflicts and reviewer role separately. The scorer rejects missing, duplicate or incomplete decisions. The included fixture.csv is the author's rubric, **not independent human labels**. A fresh external set would be required to estimate transfer. The cases intentionally include several kinds of bad patch and cannot estimate production prevalence.
