# Demo script (the money demo)

A 5-minute walkthrough showing CodeTrials as independent verification for agent
PRs.

```bash
codetrials deploy init --target self-hosted && (cd deploy/self-hosted && cp example.env .env && docker compose up -d)
codetrials github-app dev --webhook-secret dev-secret

# An agent (Claude Tag/Codex/Copilot/Cursor) opened a PR.
codetrials ingest github-pr https://github.com/acme/app/pull/123 --agent claude-tag
codetrials verify-work latest --check "pytest -q"
codetrials policy check latest
codetrials evidence verify latest
codetrials github-comment latest --out github-comment.md
codetrials report latest
codetrials dashboard
```

## The story

1. An agent generated a PR.
2. CodeTrials ingested it.
3. CodeTrials independently verified it — public tests passed, a **hidden** check
   failed.
4. Policy blocked the PR.
5. The evidence bundle proves exactly what happened.
6. The PR comment tells the team why.
7. The dashboard shows trace, diff, commands, tests, policy, and trust score.

> Vendor logs say "done." CodeTrials says whether it's *safe* — independently.
