# Agent work ingestion

CodeTrials evaluates work produced by agents *outside* CodeTrials — not only
agents it launches itself. Ingestion normalizes that work into an
`AgentWorkItem` so the rest of the platform (verification, policy, reports) can
act on it regardless of which agent or vendor produced it.

```bash
codetrials ingest local-diff --diff change.patch --agent claude-code
codetrials ingest worktree --path ../agent-worktree --agent cursor --base-ref HEAD
codetrials ingest trace --trace codex-log.jsonl --agent codex
codetrials ingest github-pr <PR_URL> --agent claude-tag      # see pr-ingestion.md
codetrials ingest slack-thread thread.json --agent claude-tag  # see slack-ingestion.md
codetrials ingest list
```

## What is stored

Each work item is written under `.codetrials/ingest/<work_item_id>/`:

```
metadata.json     # the normalized AgentWorkItem
source.json       # raw source payload (PR, thread, ...)
diff.patch        # the change, with secrets redacted
trace.jsonl       # vendor trace, if provided
normalized.json   # the normalized activity timeline
```

Diffs are run through the secret scanner on the way in, so an ingested change
never persists credentials.

## Agent and vendor detection

`--agent` is recorded verbatim, and the vendor (anthropic, openai, github,
cursor, …) is inferred from the agent name. When ingesting PRs, the agent can
also be inferred from the author, branch, labels, and body.

## Normalized activity

`normalize_activity` turns each source into a vendor-independent timeline of
`AgentActivityEvent`s (user requests, tool calls, file writes, commands,
errors). This is what the dashboard and reports render, so a Codex log and a
Claude PR look the same downstream.
