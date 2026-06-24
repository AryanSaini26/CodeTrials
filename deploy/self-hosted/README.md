# CodeTrials self-hosted deployment

Run the full CodeTrials stack — server, runner, Postgres, MinIO, Redis — on your
own infrastructure. Local and private by default; nothing is exposed publicly.

## Quick start

```bash
cd deploy/self-hosted
cp example.env .env
docker compose up

# from your workstation:
codetrials cloud login --url http://localhost:8765
codetrials runner register --url http://localhost:8765   # see queue docs
```

## Services

| Service | Role |
|---|---|
| `server` | Receives redacted reports, serves the dashboard/report pages |
| `runner` | Processes queued evaluation jobs (`codetrials queue run`) |
| `postgres` | Metadata store (SQLite works for a pilot) |
| `minio` | S3-compatible artifact store |
| `redis` | Job queue backend |

## Operating

```bash
codetrials deploy init --target self-hosted   # scaffold these files into ./deploy
codetrials deploy check                        # verify the compose files exist
codetrials deploy doctor                       # diagnose Docker + config
```

All data stays on your infrastructure. No source code leaves the deployment.
