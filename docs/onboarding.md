# Onboarding

Get from zero to a reliability report in well under an hour. Everything runs
locally; no account or hosted service is required.

## Prerequisites

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- Git
- (Optional) Docker, for `--sandbox docker`
- The agent CLIs you want to benchmark, plus their API keys

## 1. Install

```bash
git clone https://github.com/AryanSaini26/CodeTrials
cd CodeTrials
uv sync --all-groups
```

## 2. Smoke test with fake agents

```bash
uv run codetrials run examples/suites/multi-agent-suite.yaml --attempts 2 --trace
uv run codetrials timeline latest
uv run codetrials compare latest
```

If that works, the harness is healthy.

## 3. Point it at your repo

Create a suite (start from a preset):

```bash
uv run codetrials agent preset all --out my-agents.yaml
```

Then either write tasks by hand or mine them from history:

```bash
uv run codetrials generate-suite --from-git --since 90d --limit 15 --out my-suite.yaml
```

Review the generated prompts, `allowed_globs`, and `verify` commands, and paste
in your agent definitions from `my-agents.yaml`.

## 4. Configure agents and secrets

- Set each agent's `command_template` (see [real-agents.md](real-agents.md)).
- List required env vars under `pass_env`; export them in your shell.
- Choose a sandbox: `--sandbox worktree` (default) or `--sandbox docker`.

## 5. Run the benchmark

```bash
uv run codetrials run my-suite.yaml --attempts 3 --trace --sandbox docker
```

## 6. Read the results

```bash
uv run codetrials compare latest      # leaderboard
uv run codetrials trust-profiles latest        # trust by task type
uv run codetrials timeline latest     # one attempt, step by step
uv run codetrials dashboard           # browse everything locally
```

## 7. Share a report

```bash
uv run codetrials github-comment latest --out reliability-report.md
uv run codetrials export latest --static-site ./report-site
```

The static site opens offline and needs no server.

## Troubleshooting

- **"command must be run inside a Git repository"** — run from inside your repo.
- **Dirty repo error** — commit/stash changes or pass `--allow-dirty` (runs still
  use committed content).
- **Docker requested but unavailable** — start Docker or use `--sandbox worktree`.
- **Agent does nothing** — verify the `command_template` and that the CLI and
  env vars are present; inspect the attempt with `codetrials timeline latest`.
