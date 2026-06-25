# Data retention and deletion

Make hosted/self-hosted deployments safer for pilots with configurable retention
and irreversible deletion.

## Retention

```bash
codetrials retention status
codetrials retention set --reports-days 90 --artifacts-days 30
codetrials retention run --dry-run     # show what would be pruned
codetrials retention run               # prune; records an audit event (no content)
```

`0` means keep forever. Pruning removes local report files and artifact
directories older than the windows.

## Deletion

```bash
codetrials data delete-report REPORT_ID --export report.json --confirm
codetrials data delete-org ORG_ID --dry-run
codetrials data delete-org ORG_ID --export org.json --confirm
```

Deletion targets the hosted backend DB (`CODETRIALS_CLOUD_DB` or
`.codetrials/cloud.db`). It is **irreversible** and requires `--confirm`; export
before delete is supported. The audit log records the deletion request by ID
only — never the deleted content.
