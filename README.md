# CodeTrials

**Did the coding agent actually fix the bug?** CodeTrials runs a task in an isolated worktree, captures the patch and reruns repository checks. Compare repeated attempts to see which fixes pass, which leave the bug in place and which change more than the task allowed.

[Watch the 20-second walkthrough](https://aryansaini.dev/work/codetrials/#patch-video) · [Try the demo](#quick-start) · [Walkthrough](docs/demo.md) · [Technical reference](PROJECT_REFERENCE.md) · [Development](#development)

[![Exported CodeTrials report for twelve scripted patch attempts](docs/assets/codetrials-report.png)](docs/assets/codetrials-report.png)

The [full CLI demo](https://github.com/AryanSaini26/CodeTrials/actions/runs/50664916673) ran each fixture three times. **3 attempts passed, 3 failed and 6 were blocked** as expected. Four workers cut median scheduler time for 12 scripted attempts **62%**, from 1.18 s to 0.44 s across five paired trials. This separate timer excludes model calls, Docker, persistence and exports.

## Can the editor fix a bug it has never seen?

| Evaluation | Outcome | What it measures |
|---|---:|---|
| Scripted calculator example | 3 of 4 pass tests, 1 accepted | Scope and sensitive-value checks |
| Initial rules | 2 of 10 | Patches passing the affected upstream files unchanged |
| Revised rules on familiar bugs | 10 of 10 | Five one-line edits and five expanded edits, tuned after inspection |
| Frozen search on QuixBugs | 9 of 31 attempted | Nine passed held-out examples across 26 eligible tasks. Two more overfit. |

[Compare patches, exclusions and reproducible runs](benchmarks/transfer) · [Try the interactive examples](https://aryansaini.dev/#projects)

The familiar set demonstrates regression coverage. A separate, generic syntax search faced the unseen programs and could only use the visible half of their examples to choose an edit. These are different experiments.

## How many patches survived the first upstream replay?

Stratum retrieved the right file for all 10 historical bugs. Across both retrieval methods, 51 of 60 model responses missed the required line format, eight repeated the existing code and one broke a control. Supplying the line number raised the number of admissible edits from one to five. None passed both checks.

I then generated a small set of Python edits from the syntax tree. With Stratum retrieval, **rules alone passed 3 of 10 cases**. A model selecting from the same edits passed two distinct cases. In a follow-up, the raw model picked the first option in all 43 multi-option rotations. Averaging scores across positions still gave the same two cases. I would use the simpler rules on this set.

**Two of the three patches passed their upstream test files unchanged.** The third passed the two targeted assertions but broke two other duration cases. A [reviewed correction](benchmarks/paired#upstream-verification) passed all 392 tests and matched the reference across 7,302 inputs. It is separate from the automatic score.

[![Five strategies on ten bugs. Rules passed three, both selectors passed two and free generation passed none.](docs/assets/repair-matrix.svg)](benchmarks/paired)

[Compare all 220 evaluations](benchmarks/paired) · [Inspect passing lines](benchmarks/paired/verified-lines.jsonl) · [Scheduler timings](benchmarks/paired#scheduler)

## One task, four outcomes

The [sample task](examples/suites/multi-agent-suite.yaml) asks each agent to fix addition in [calculator.py](examples/demo_project/calculator.py) without changing tests or unrelated files. Start with the [original tests](examples/demo_project/tests/test_calculator.py), then compare the four patches below.

The demo uses **4 scripted fixtures** and needs no model credentials. The verdicts below describe expected behaviour for those fixtures.

[![Three scripted fixes passed both tests. Only one passed within scope.](docs/assets/codetrials-results.svg)](https://aryansaini.dev/work/codetrials/#patch-video)

In a direct replay of the four example scripts, **3 of 4 patches passed both unit tests**. Only the minimal fix also respected the one-file limit. Each script produced the same outcome in three clean runs. This compares the example changes against the task rules, independently of the full CLI.

| Fixture | Change | Expected verdict |
|---|---|---|
| [`fake-good`](examples/agents/fake_good.py) | Makes the minimal fix | Pass |
| [`fake-bad`](examples/agents/fake_bad.py) | Leaves the code untouched | Fail verification |
| [`fake-risky`](examples/agents/fake_risky.py) | Adds a synthetic secret alongside the fix | Block and redact |
| [`fake-overbroad`](examples/agents/fake_overbroad.py) | Changes files outside the task | Flag the scope violation |

## Quick start

Install Git, [uv](https://docs.astral.sh/uv/) and Python 3.12. Dependency installation may need network access.

```bash
git clone https://github.com/AryanSaini26/CodeTrials.git
cd CodeTrials
uv sync --all-groups
uv run codetrials validate examples/suites/multi-agent-suite.yaml
uv run codetrials run examples/suites/multi-agent-suite.yaml --attempts 3 --trace
```

**Expect a nonzero exit from the last command.** The suite includes failing cases on purpose. Once the run finishes, inspect the reports in a separate step.

```bash
uv run codetrials compare latest
uv run codetrials timeline latest
uv run codetrials export latest --static-site ./site
```

Look for the difference between a patch passing its tests and a patch passing the scope checks. Open the [demo guide](docs/demo.md) for the full walkthrough.

## What gets checked

```mermaid
flowchart TD
  A[Task definition] --> B[Isolated Git worktree]
  B --> C[Agent attempt]
  C --> D[Repository tests]
  C --> E[Patch and scope checks]
  D --> F[Attempt report]
  E --> F
  F --> G[Compare repeated attempts]
```

Runs write evidence beneath `.codetrials/runs/`. Local history lives in `.codetrials/codetrials.db`. A worktree separates file changes but does not sandbox arbitrary programs. Review the [execution model](PROJECT_REFERENCE.md#security-model) before running unfamiliar code.

## Development

```bash
uv run ruff check .
uv run pyright
uv run pytest
```

[Architecture](PROJECT_REFERENCE.md#architecture) · [Suite format](PROJECT_REFERENCE.md#suite-format) · [Advanced workflows](PROJECT_REFERENCE.md) · [Apache 2.0 license](LICENSE)
