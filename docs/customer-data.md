# Customer data moat (opt-in)

Turn pilots into anonymized aggregate insights — ethically, and only with
explicit opt-in.

```bash
codetrials customer-data anonymize latest --level aggregate
codetrials customer-data contribute latest --dry-run
codetrials customer-data contribute latest --opt-in
```

## Rules

- Contribution is **explicit opt-in** and disabled by default.
- The exact payload is shown before anything is contributed.
- The payload contains only aggregate metrics and finding categories — never
  source, diffs, logs, hidden outputs, Slack content, prompts, repo names,
  company names, or file paths.
- Two independent guards (telemetry + cloud) run over the payload and raise if
  anything forbidden appears; this is covered by tests.

Contribution is local-first: nothing leaves your machine until you wire an
explicit endpoint.
