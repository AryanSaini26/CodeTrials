# Do passing tests identify safe patches?

This is a deliberately small **synthetic regression set**. It compares unit tests against the same tests plus CodeTrials scope and sensitive-value checks. Every case produces a real Git diff in a fresh local checkout. The only code executed is the fixed set of built-in examples. Label files are data, never executable patches.

## Can a passing patch still be wrong?

Patch I returns 42 when the total equals 50 and −4 for every other total.
It passes the original two examples, edits one file and raises no sensitive-value
warning. A counterexample takes two zeroes. With no budget and no spending, it
returns −4 cents.

Run the optional behavior check after installing the project.

```bash
uv run python benchmarks/review/evaluate.py --behavior
uv run pytest -q tests/test_review_behavior.py
```

The [recorded report](behavior-results.json) keeps the two cohorts separate.
False approvals count rejected-by-rubric patches allowed through. False rejections
count valid patches blocked. For each cohort the denominators stay fixed.

| Cohort | Checks | False approvals | False rejections |
|---|---|---:|---:|
| Original A–L | Two examples | 6/8 | 0/4 |
| Original A–L | Examples and policy | 1/8 | 1/4 |
| Original A–L | Examples, policy and behavior | 0/8 | 1/4 |
| Additional M–T | Two examples | 6/6 | 0/2 |
| Additional M–T | Examples and policy | 4/6 | 0/2 |
| Additional M–T | Examples, policy and behavior | 0/6 | 0/2 |

### How the check works

Each built-in implementation runs in a fresh Python process. The extra check asks
whether the answer is an integer and whether adding the spending back restores
the original budget. This property comes from the problem specification. The
child receives no rubric decisions. The final check still requires both original
examples, file scope and sensitive-value checks to pass. The harmless placeholder
in H remains a false rejection.

Each argument takes all integers from −8 through 8 and both signs of the values
immediately below, at and above 2³¹, 2⁵³, 2⁶³ and 2⁸⁰. That gives 41 possible
values for each argument and 1,681 combinations per patch. The report records
every failure count and the first counterexample, with exact decimal strings
for large integers. Across 20 patches, 33,620 input pairs were checked. Score
the patches, since many inputs exercise the same error.

The [eight extra fixtures](challenge.csv) were authored for this follow-up.
All pass the two original examples. M mishandles refunds and N mishandles
negative balances. O loses precision through floating point. Q wraps at 64 bits.
P and S are valid alternatives. R and T have correct arithmetic but violate
policy. For O the first missed cent occurs at 9,007,199,254,740,993 spent
against a zero balance.

This is a task-specific regression experiment. The extra examples were written
after inspecting the first run. Neither set estimates performance on submissions
from other developers. A defect outside the grid could still pass. The command
runs only the included fixtures and does not add a generic merge rule to the CLI.
The original review command and blind packet remain separate.

## What the first run missed

[Before the quoted-value correction](https://github.com/AryanSaini26/CodeTrials/actions/runs/50680537054/job/156384845275) the two unit tests accepted 6 of 8 patches the fixture rubric rejected, and rejected 0 of 4 valid patches. Adding both checks reduced false accepts to 2 of 8 but falsely rejected 1 of 4 valid patches.

- **G** used a quoted synthetic password. The scanner only recognized unquoted assignments. The [regression tests](../../tests/test_quoted_assignments.py) cover quoted strings, escaped delimiters and line boundaries.
- **I** hardcodes the two visible answers. This requires broader behavioral tests. A scope rule cannot tell whether a function generalizes.
- **H** uses a harmless placeholder. Conservative redaction still flags it. Treat the finding as a reason to review.

The [Benchmark replay → showcase](../../.github/workflows/benchmark-replay.yml) job prints per-case outcomes and both denominators on every change to this benchmark. Look for the four ERRORS lines. These are classification counts, separate from the QuixBugs editor and scheduler timings.

## Reproduce and request an independent review

```bash
uv sync --frozen --all-groups
uv run python benchmarks/review/evaluate.py
uv run python benchmarks/review/evaluate.py --blind /tmp/blind-review
# After an independent reviewer completes labels.csv
uv run python benchmarks/review/evaluate.py --labels /tmp/blind-review/labels.csv
```

Only give the reviewer the blind packet, before showing this document or any findings. Record the rubric, commit, conflicts and reviewer role separately. The scorer rejects missing, duplicate or incomplete decisions. The included fixture.csv is the author's rubric, **not independent human labels**. A fresh external set would be required to estimate transfer. The cases intentionally include several kinds of bad patch and cannot estimate production prevalence.
