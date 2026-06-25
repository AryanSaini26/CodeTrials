# Integrations

CodeTrials integrates with the AI-agent ecosystem. Some integrations are fully
implemented; others are documented stubs to be filled in after pilot feedback.

```bash
codetrials integrations list
codetrials integrations configure slack --set channel=#alerts
codetrials integrations test slack
```

## Implemented

- **GitHub** — PR ingestion, checks, comments.
- **Slack** — agent-risk alerts via incoming webhook.
- **Microsoft Teams** — agent-risk alerts via incoming webhook.
- **Linear** — create issues from findings (GraphQL).
- **Jira** — create issues from findings.
- **Datadog** — export redacted events.

Stubs (planned): GitLab, Bitbucket, Sentry, Semgrep, Snyk, Socket, Buildkite,
CircleCI, Vercel, Cloudflare.

## Secrets

Config (channels, project keys) is stored locally; **secrets are read from
environment variables only** (e.g. `CODETRIALS_SLACK_WEBHOOK_URL`,
`LINEAR_API_TOKEN`, `JIRA_API_TOKEN`, `DATADOG_API_KEY`). Missing tokens fail
gracefully.

## Redaction

Every outbound payload is redacted before sending — it never includes source
code, diffs, logs, or secrets.
