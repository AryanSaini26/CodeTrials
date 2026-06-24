# Self-hosted deployment

Run CodeTrials on your own infrastructure — local and private by default.

```bash
codetrials deploy init --target self-hosted --out deploy
cd deploy/self-hosted
cp example.env .env
docker compose up

codetrials cloud login --url http://localhost:8765
codetrials runner register --url http://localhost:8765
```

## Commands

| Command | Purpose |
|---|---|
| `codetrials deploy init --target self-hosted` | Scaffold the compose stack and env |
| `codetrials deploy check` | Verify the deployment files exist |
| `codetrials deploy doctor` | Diagnose Docker availability and `.env` |

## Stack

The full stack in [`deploy/self-hosted/`](../deploy/self-hosted/) runs:

- **server** — receives redacted reports, serves dashboard/report pages
- **runner** — processes queued evaluation jobs
- **postgres** — metadata (SQLite works for a pilot)
- **minio** — S3-compatible artifact store
- **redis** — job queue backend

Nothing is exposed publicly and no source code leaves the deployment. A hosted
report-only backend is also available under
[`deploy/cloud/`](../deploy/cloud/) for teams that only want to publish report
summaries.
