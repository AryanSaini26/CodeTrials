# Demo Request Schema

CodeTrials uses the demo-request schema to collect source-free buyer intent for local demos.

The demo-request schema captures buyer intent without private contact data. It is meant for local
forms, static demos, and founder-led qualification flows.

Generate and sample it:

```bash
codetrials market demo-request schema --out demo-request-schema.json
codetrials market demo-request sample --persona appsec --out demo-request-sample.json
codetrials market demo-request validate demo-request-sample.json
```

## Captured categories

- Persona category.
- Company-size bucket.
- Industry bucket.
- AI coding-agent usage bucket.
- GitHub, MCP, and CI usage buckets.
- Security review need.
- Privacy requirements.
- Pilot interest.
- Preferred next step.

The schema intentionally excludes names, email addresses, company names, URLs, repository names,
source snippets, prompts, implementation logs, diffs, and secrets.
