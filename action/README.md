# CodeTrials GitHub Action

Run CodeTrials in CI to test AI coding agents on your repo tasks, gate risky
behaviour, and attach a reliability report to the workflow.

## Usage

```yaml
name: CodeTrials
on:
  pull_request:
  workflow_dispatch:

jobs:
  codetrials:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: AryanSaini26/CodeTrials/action@v1
        with:
          suite: examples/suites/multi-agent-suite.yaml
          attempts: 3
          sandbox: worktree
          parallel: 2
          policy: true
          comment: true
          upload-artifacts: true
```

## Inputs

| Input | Default | Description |
|---|---|---|
| `suite` | `examples/suites/multi-agent-suite.yaml` | Suite file to run |
| `attempts` | `3` | Attempts per agent/task |
| `sandbox` | `worktree` | `worktree` or `docker` |
| `parallel` | `1` | Max concurrent agent runs |
| `policy` | `true` | Run `codetrials policy check latest` (fails the job in block mode) |
| `comment` | `true` | Generate `codetrials-comment.md` |
| `upload-artifacts` | `true` | Upload `.codetrials/runs` and the comment |

## Notes

- The suite run uses `continue-on-error` so the report is always produced; the
  **policy gate** is what fails the job when `mode: block` and a run is blocked.
- To post the markdown as a PR comment, add a step that reads
  `codetrials-comment.md` and calls the GitHub API (e.g. `peter-evans/create-or-update-comment`).
- `codetrials init github-actions` generates an equivalent standalone workflow
  if you prefer not to depend on this action.
