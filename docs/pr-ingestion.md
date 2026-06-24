# GitHub PR ingestion & evaluation

CodeTrials can ingest a pull request created by Claude Tag, Copilot, Codex,
Cursor, Devin, or a human, and evaluate it **independently** of whatever the
agent claims.

```bash
codetrials ingest github-pr https://github.com/org/repo/pull/123 --agent claude-tag
codetrials evaluate-pr latest
```

## Ingestion

The PR's metadata (title, body, author, branch, labels, base/head SHAs) and its
unified diff are fetched and stored as an `AgentWorkItem`. Public repos work
without a token; set `GITHUB_TOKEN` for private repos and higher rate limits.

### Agent detection

If `--agent` is omitted, the agent is inferred from the PR author, branch name,
labels, and body (e.g. `claude[bot]` / `claude/fix-auth` → `claude`,
vendor `anthropic`). An explicit `--agent` always wins.

## Independent evaluation

`evaluate-pr` runs the diff-level gate on the stored diff:

- insecure-code pattern scan,
- prompt-injection scan of added lines,
- changed-file routing to recommended security packs,

and writes `evaluation.json` recording the **agent's claim** ("work complete")
next to CodeTrials' **independent result** (pass / warn / block). A high/critical
finding or an injection signal blocks.

This is diff-only triage. For checkout-and-run verification, see
[independent verification](verify-work.md).
