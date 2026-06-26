# Data moat safeguards, gap scan, backup & restore

## Consent-gated data contribution

```bash
codetrials data-contribution preview latest
codetrials data-contribution contribute latest --consent
codetrials data-contribution revoke
```

The preview shows the **exact** anonymized payload (aggregate metrics + finding
categories). It never includes repo/company names, file paths, source, diffs,
logs, prompts, Slack/issue/PR text, secrets, or usernames. Contribution requires
explicit `--consent` and can be revoked.

## Enterprise gap scan

```bash
codetrials enterprise gap-scan
```

Reports pass/warn/fail across auth, RBAC, audit log, retention, deletion,
self-hosted deploy, SSO/OIDC, TLS, backup/restore, artifact storage, SIEM export,
support, incident response, and vulnerability disclosure — each with a
remediation command.

## Backup & restore

```bash
codetrials backup create --out backup.zip
codetrials backup verify backup.zip
codetrials restore backup.zip --dry-run
codetrials restore backup.zip
```

Backs up CodeTrials **metadata** (databases, configs, policy packs, the active
policy) with a hashed manifest for integrity verification. Raw secrets are not
included (auth config stores only env-var names). Restore supports a dry-run and
refuses a backup that fails verification.
