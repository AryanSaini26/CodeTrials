# Enterprise audit log

An append-only log of sensitive actions, so teams can see who did what and when.

```bash
codetrials audit-log list
codetrials audit-log record report_uploaded --actor alice --org acme
codetrials audit-log export --format csv --out audit-log.csv
codetrials audit-log export --format json
```

## What is recorded

Actor, org, project, action, timestamp, and small non-sensitive metadata.
Tracked actions include logins, token create/revoke, report upload/view/delete,
policy changes, approvals, GitHub App install/remove, runner register/revoke,
evidence export, cloud upload, and billing plan changes.

Several CLI commands record audit events automatically (cloud upload, policy
template install, evidence export, approval approve/reject).

## What is never recorded

Source code, diffs, logs, prompts, secrets, hidden outputs, or file contents. A
forbidden-key guard rejects metadata keys like `diff`, `source`, `prompt`,
`secret`, and `file_path`, and is covered by tests.
