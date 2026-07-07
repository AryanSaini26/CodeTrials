# Quickstart

Get from clone to a reliability report in minutes. Everything runs locally.

## Install

```bash
git clone https://github.com/AryanSaini26/CodeTrials
cd CodeTrials
uv sync --all-groups
```

## Try the fake-agent demo (no API keys)

```bash
uv run codetrials run examples/suites/multi-agent-suite.yaml --attempts 3 --trace
uv run codetrials compare latest
uv run codetrials trust-profiles latest
uv run codetrials policy check latest
uv run codetrials timeline latest
```

`fake-good` passes, `fake-risky` is blocked (synthetic secret), and
`fake-overbroad` is blocked by scope policy — so the demo shows the safety
surface without any provider credentials.

## Point it at your repo

```bash
# 1. Initialize and write a starter policy.
uv run codetrials init

# 2. Generate agent definitions and a candidate suite.
uv run codetrials agent preset all --out agents.yaml
uv run codetrials generate-suite --from-git --since 180d --limit 15 --out suites/mine.yaml

# 3. Edit suites/mine.yaml: paste your agents, review prompts/globs/verify.

# 4. Run, gate, and share.
uv run codetrials run suites/mine.yaml --attempts 3 --trace
uv run codetrials policy check latest
uv run codetrials github-comment latest --out report.md
uv run codetrials export latest --static-site ./site
```

## Next

- [Onboarding](onboarding.md) — the longer guided path
- [Real agents](real-agents.md) — wiring Codex/Claude/Cursor/OpenHands
- [Policy gate](policy.md) — turn findings into a CI pass/block
- [Sandboxing](sandboxing.md) — worktree vs Docker
