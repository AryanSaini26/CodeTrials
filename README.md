# CodeTrials

**Did the coding agent actually fix the bug?** CodeTrials runs a task in an isolated worktree, captures the patch and reruns repository checks. Compare repeated attempts to see which fixes pass, which leave the bug in place and which change more than the task allowed.

**[Try the browser demo](https://aryansaini.dev/#try-codetrials)** · Compare patches 3 and 4. Both pass the example tests. Only one clears the scope and sensitive-value checks.

[Watch the 20-second walkthrough](https://aryansaini.dev/work/codetrials/#patch-video) · [Try the demo](#quick-start) · [Walkthrough](docs/demo.md) · [Technical reference](PROJECT_REFERENCE.md) · [Development](#development)

[![Of four scripted changes, three pass tests. Only one passes scope and sensitive data checks.](docs/assets/walkthrough.gif)](https://aryansaini.dev/work/codetrials/#patch-video)

## Frozen repair results

| What changed | Result | Limit |
| --- | --- | --- |
| [Expanded syntax search](benchmarks/transfer/external.md) | 68 → 82 of 164 passing HumanEvalPack tasks | Fixed ranker, visible examples |
| [Extra inputs](benchmarks/transfer/expanded-audit.json) | 723 wrong outputs from three otherwise passing fixes | Two references had to agree |
| [Follow-up on all 12 incomplete tasks](benchmarks/transfer/gaps.md) | 13 mismatches in 3,070 additional checks | Separate contracts, same frozen selections |
| [QuixBugs](benchmarks/transfer) | 9 of 26 eligible tasks passed held-out examples | No task-specific corrections included |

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
