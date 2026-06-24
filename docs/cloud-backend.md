# CodeTrials Cloud (hosted report backend)

A small, self-contained backend that receives **redacted report uploads** and
serves them — for a hosted beta or your own deployment. It is intentionally
minimal: SQLite + server-rendered HTML, no heavy SaaS.

```bash
docker compose -f deploy/cloud/docker-compose.yml up
# backend on http://localhost:8765
```

## Endpoints

| Method & path | Purpose |
|---|---|
| `GET  /api/v1/health` | Liveness check |
| `POST /api/v1/tokens` | Mint an API token (dev) |
| `POST /api/v1/uploads` | Receive a redacted report (private uploads need a token) |
| `GET  /api/v1/reports/{id}` | Full uploaded payload (summary only) |
| `GET  /api/v1/reports/{id}/summary` | Just the summary block |
| `GET  /api/v1/public/reports/{slug}` | Public, server-rendered report page |

## Auth & visibility

Public uploads need no token and get a shareable `public_slug`. Private uploads
require `Authorization: Bearer <token>` from `POST /api/v1/tokens`. The backend
only ever stores the **redacted summary** the CLI sends — never source, diffs,
logs, or secrets.

## Connecting the CLI

```bash
codetrials cloud login --url http://localhost:8765 --token <token>
codetrials cloud upload latest --private
```

## Production

SQLite and local storage are the reference defaults. For production, point the
data layer at Postgres and an S3-compatible object store (the schema in
`db.py` maps directly). See [`deploy/cloud/`](../deploy/cloud/).
