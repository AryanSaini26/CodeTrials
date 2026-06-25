# Agent-risk alerting

Make CodeTrials operational: alert your team when an agent change is risky.

```bash
codetrials alerts test --channel slack          # send/print a sample alert
codetrials alerts send latest --channel teams   # alert on the latest suite run
```

## Alert types

`policy_blocked`, `approval_required`, `hidden_test_failed`,
`security_finding_high`, `agent_trust_dropped`, `new_agent_version_detected`,
`monthly_report_ready`.

## Message contents

Project, agent, PR link, policy decision, top finding category, report link, and
a recommended action. The message is **redacted** — never source, diffs, logs,
or secrets.

## Configuration

Set `CODETRIALS_SLACK_WEBHOOK_URL` or `CODETRIALS_TEAMS_WEBHOOK_URL`. With no
webhook configured, `alerts test`/`send` print the message (dry run) instead of
sending.
