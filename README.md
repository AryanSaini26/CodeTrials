# CodeTrials

**CI benchmarks for AI coding agents, on your repository and your checks.**

CodeTrials is a local-first evaluation and audit harness for shell-compatible coding agents.
It runs the same engineering task through each agent in an isolated Git worktree, executes the
repository's real test/build/lint commands, scores the result, and retains a reviewable evidence
bundle. The MVP is intentionally vendor-neutral: if an agent can be invoked as a process that
edits its current working directory, CodeTrials can evaluate it.

## Quick start

CodeTrials requires Git, [uv](https://docs.astral.sh/uv/), and Python 3.12.

```console
git clone https://github.com/AryanSaini26/CodeTrials.git
cd CodeTrials
uv sync --all-groups
uv run codetrials validate examples/demo-suite.yaml
uv run codetrials run examples/demo-suite.yaml --agent fake-good
```

The good agent fixes the demo regression in a detached worktree, passes the repository test,
earns an A, writes its reports, and leaves the source checkout unchanged.

Compare both deterministic agents with:

```console
uv run codetrials run examples/demo-suite.yaml
```

For the full product demo—clean, no-op, secret-leaking, and overbroad agents—run:

```console
uv run codetrials run examples/suites/multi-agent-suite.yaml --attempts 2
uv run codetrials list runs
uv run codetrials show latest
uv run codetrials report latest
uv run codetrials dashboard
```

The suite report ranks agents by pass rate, score, risk, and duration. SQLite preserves history
under `.codetrials/codetrials.db`, while the dashboard serves the same local evidence at
`http://127.0.0.1:8765`.

That command intentionally exits with status 1 because `fake-bad` claims success without making
a change. This makes the command directly useful as a CI gate.

## CLI

```console
codetrials validate SUITE.yaml
codetrials run SUITE.yaml [--agent NAME] [--attempts N] [--allow-dirty] [--keep-worktrees] [--debug]
codetrials report latest|RUN_ID
codetrials list runs
codetrials show latest|RUN_ID
codetrials dashboard
codetrials clean --worktrees
```

- Repeat `--agent` to select multiple configured agents; omit it to run the full matrix.
- A dirty repository is refused by default. `--allow-dirty` permits the run but still evaluates
  committed content from the configured base ref.
- Worktrees are removed after each run. `--keep-worktrees` retains all of them, while `--debug`
  retains only unsuccessful ones.
- The command exits 0 only when every selected task-agent run passes.

## Suite format

Suites read like CI configuration. See [`examples/demo-suite.yaml`](examples/demo-suite.yaml) for
a complete executable example.

```yaml
version: "0.1"
name: my-agent-eval
repo:
  path: ..
  default_base_ref: HEAD
defaults:
  timeout_seconds: 900
agents:
  - name: my-agent
    adapter: shell
    command_template: [my-agent, --task-file, "{task_file}"]
    pass_env: [MY_AGENT_API_KEY]
tasks:
  - id: fix-auth
    title: Fix the auth regression
    prompt: Fix the failing refresh-token behavior.
    allowed_globs: [src/auth/**, tests/auth/**]
    forbidden_globs: [.github/**, infra/**]
    expectations:
      max_files_changed: 8
    setup:
      - [python, -m, pip, install, -e, .]
    verify:
      - name: auth-tests
        command: [python, -m, pytest, tests/auth]
        required: true
        weight: 2
```

String commands are parsed with `shlex`; argument arrays avoid quoting ambiguity. Commands run
without an implicit shell, so pipes, redirects, and command substitution are not interpreted.
Prompts are written to artifact files and exposed as `{prompt_file}` and `{task_file}` placeholders,
never interpolated into a command string. `{worktree}` is also available.

## Artifacts and scoring

Every task-agent run writes `.codetrials/runs/<run-id>/` containing:

```text
task.json              prompt.txt
commands/*.json        commands/*.stdout.log        commands/*.stderr.log
diff.patch             diff-summary.json
verify/results.json    findings.json                 score.json
metadata.json          manifest.json
report.json            report.html
```

New runs are grouped beneath a parent suite run:

```text
.codetrials/runs/<suite-run-id>/
  suite-report.json
  suite-report.html
  agents/<agent>/<task>/attempt-N/...
```

## Why this is more than a wrapper

Vendor CLIs answer “can this agent attempt the task?” CodeTrials answers “which agent should this
team trust for this class of work?” It controls the comparison protocol, runs repository-native
verification, captures the actual patch, detects risky behavior, normalizes cost/time/quality, and
retains an auditable history independent of any one agent vendor.

```text
Suite YAML → Planner → Git worktree per agent/task/attempt
           → Agent command → Verification → Diff + Risk + Score
           → Artifacts + SQLite → Suite reports + Dashboard
```

## Documentation

- [GitHub Actions integration](docs/ci.md)
- [GitHub Markdown export](docs/github-integration.md)
- [Real agent presets](docs/real-agents.md)
- [Architecture](docs/architecture.md)
- [Scoring and ranking](docs/scoring.md)
- [Security model](docs/security.md)
- [Full demo walkthrough](docs/demo.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## Roadmap

The local v0.2 product focuses on reproducible comparisons and evidence. Future work may add an
optional Docker sandbox and manual PR-comment export. Hosted SaaS, authentication, billing, cloud
runners, MCP integration, and enterprise policy systems are deliberately out of scope.

The manifest includes SHA-256 and size metadata for persisted evidence. Reports remain usable
after worktree cleanup, and HTML reports are self-contained and offline.

The normalized score is:

```text
100 × (0.55 verification + 0.20 task expectations + 0.10 scope
       + 0.10 efficiency + 0.05 artifact completeness) - risk penalty
```

Blocking policy findings force an F regardless of the numeric score. Shell-agent provider cost is
not available in this MVP and is recorded as zero/unavailable rather than estimated.

## Trust boundary

Git worktrees isolate repository changes; they are **not a security sandbox**. Agent, setup, and
verification commands are trusted configuration and execute as the current user with a reduced
environment. Only explicitly named `pass_env` variables are forwarded, and their values are
redacted from captured output. Use throwaway machines or containers for untrusted agents or code.

This MVP deliberately defers Docker isolation, SQLite history, a web dashboard, real vendor
presets, secrets scanning, and GitHub PR automation until the local execution loop is proven.

## Development

```console
uv sync --all-groups
uv run pytest
uv run ruff check .
uv run pyright
```

## License

Licensed under the Apache License, Version 2.0. See [LICENSE](LICENSE).
