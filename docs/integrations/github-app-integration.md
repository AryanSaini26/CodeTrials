# GitHub App integration (v2.3)

`codetrials integrations github-app manifest` generates a **least-privilege** GitHub App
manifest for governing AI coding agents. No private key is ever generated or stored — GitHub
creates the key at install time and it is supplied to the deployment at runtime.

## Least-privilege permissions

`metadata: read`, `contents: read`, `pull_requests: write`, `issues: read`, `checks: write`,
`actions: read`, `statuses: read`. Write access is limited to posting gateway decisions (PR
comments and check-runs). `members: read` is optional and off by default.

## Commands

```bash
codetrials integrations github-app manifest --out github-app-manifest.json
codetrials integrations github-app validate github-app-manifest.json
codetrials integrations github-app permissions explain github-app-manifest.json
```

Validation rejects any manifest that is public, requests write on read-only scopes
(contents/actions/statuses), or contains private key material.

## Event ingestion

`integrations github ingest-fixture` ingests GitHub-like events (PR, check suite/run, issue
comment, workflow run, repository, installation, member) into **public-safe** normalized
records — buckets, hashes, and categories only. Raw PR/issue text, paths, logins, and emails
are never stored.
