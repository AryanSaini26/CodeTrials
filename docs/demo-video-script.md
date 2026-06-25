# Demo video script (~3 minutes)

A tight walkthrough showing CodeTrials as independent verification for agent PRs.

## 0:00 — Hook

> "AI agents are opening PRs in your repo. Can you prove they're safe? CodeTrials
> is the independent trust layer that tells you."

## 0:15 — Zero to value

```bash
codetrials demo run --scenario risky-pr
codetrials demo open
```

Show the report: an agent's PR "fixed" login but introduced SQL injection —
**blocked**. No API keys, nothing left the machine.

## 0:55 — Real PR

```bash
codetrials ingest github-pr <PR_URL> --agent claude
codetrials verify-work latest --check "pytest -q"
codetrials policy check latest
```

Public tests pass; a hidden security probe fails; policy blocks the PR.

## 1:45 — Evidence & governance

```bash
codetrials evidence verify latest
codetrials audit export latest --format markdown
codetrials rollout plan latest
```

Tamper-evident evidence, an audit record, and a conservative rollout plan:
allow / review / block per agent.

## 2:30 — Close

> "Local-first, self-hostable, with a GitHub App and private benchmark reports.
> CodeTrials tells you which agents are safe to trust — independently."

CTA: open an issue with the `private-benchmark` label.
