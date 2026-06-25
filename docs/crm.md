# Design-partner CRM-lite

Track potential customers and pilots locally — no separate CRM needed.

```bash
codetrials leads add --name "Dana" --email dana@acme.test --company Acme --team-size 20
codetrials leads list
codetrials leads update <lead_id> --status qualified --notes "had intro call"

codetrials pilot create Acme --plan team-beta --success-criteria "block rate visible" --next-step kickoff
codetrials pilot status
codetrials pilot report
```

## What's tracked

- **Leads**: name, email, company, team size, agents used, repo host, status,
  notes.
- **Pilots**: company, status, plan, success criteria, and next step.

`pilot report` summarizes how many pilots are active and the next step for each —
enough to run early design-partner motions without extra tooling. Everything is
stored locally in `.codetrials/crm.db`. Pair with the
[lead-capture endpoint](lead-capture.md) on the hosted backend.
