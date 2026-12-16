# CodeTrials

**Did the coding agent actually fix the bug?** CodeTrials runs a task in an isolated worktree, captures the patch and reruns repository checks. Compare repeated attempts to see which fixes pass, which leave the bug in place and which change more than the task allowed.

[Try the demo](#quick-start) · [Walkthrough](docs/demo.md) · [Technical reference](PROJECT_REFERENCE.md) · [Development](#development)

## One task, four outcomes

The [sample task](examples/suites/multi-agent-suite.yaml) asks each agent to fix addition in [calculator.py](examples/demo_project/calculator.py) without changing tests or unrelated files. Start with the [original tests](examples/demo_project/tests/test_calculator.py), then compare the four patches below.

The demo uses **4 scripted fixtures** and needs no model credentials. The verdicts below describe expected behaviour for those fixtures.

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
