# Audit & compliance export

Produce a reviewable record of how an AI-agent change was evaluated and decided —
the kind of evidence a manager or security team keeps.

```bash
codetrials audit export latest --format markdown
codetrials audit export latest --format json --out audit.json
codetrials audit export latest --format zip --out audit.zip
```

## What's included

- CodeTrials version and a **versioned schema** (`schema_version`)
- Suite identity, status, base commit, and timestamps
- Per-run agent, task, attempt, status, score, and **finding metadata**
  (category / severity / blocking — no raw logs)
- Artifact hash per run and the evidence-manifest hash if present
- Approval decisions (from the [approval workflow](approvals.md))

The `zip` format bundles `audit.json` + `audit.md`. Hidden logs are **not**
included unless you export them separately. The companion evidence bundle stays
verifiable with `codetrials evidence verify`, and the JSON schema is versioned so
downstream tooling can rely on it.
