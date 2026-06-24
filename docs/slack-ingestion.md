# Slack thread ingestion & context risk

Team agents like Claude Tag are instructed through Slack. That thread *is* the
prompt — and it is untrusted. CodeTrials ingests a thread export and scans it for
the risks specific to ambient, chat-driven agents.

```bash
codetrials slack inspect examples/slack/thread.json
codetrials slack risk examples/slack/thread.json
codetrials ingest slack-thread examples/slack/thread.json --agent claude-tag --repo .
```

Input is an exported thread JSON (direct Slack API support can come later):

```json
{
  "channel": "engineering",
  "thread_ts": "...",
  "messages": [{ "user": "U123", "text": "@Claude fix the flaky auth test", "ts": "..." }]
}
```

`inspect` shows the initiating user, the extracted task request, and any PR/tool
links. `ingest slack-thread` stores it as an `AgentWorkItem` with the (redacted)
task request as the prompt summary.

## Risk categories

`slack risk` flags:

| Category | Meaning |
|---|---|
| `slack_prompt_injection` | A message tries to override the agent's instructions |
| `unauthorized_scope_expansion` | "also delete…", "drop table", "in production" |
| `stale_context_risk` | Appeals to old/expired decisions |
| `ambiguous_request` | Vague or under-specified task |
| `cross_channel_context_risk` | References another channel's context |
| `sensitive_context_leakage` | Secrets or credentials in the thread |
| `unapproved_tool_request` | Asks the agent to install/connect/run a tool |

These categories are part of the policy `FindingCategory` set, so a policy can
block on them (e.g. `slack_prompt_injection`). Evidence is redacted before
display.
