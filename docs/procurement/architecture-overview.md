# Architecture overview

```text
agent work (PR / diff / Slack)
      | local or self-hosted
  ingestion + secret redaction
      | local
  verification + policy + evidence
      | local
  report  --opt-in, redacted only-->  hosted/self-hosted dashboard
```

Components: CLI engine, sandboxed runner, verification + policy gate, evidence
bundles, optional hosted report backend. The hosted backend stores redacted
report summaries only.
