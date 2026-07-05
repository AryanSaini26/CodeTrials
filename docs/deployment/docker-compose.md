# Docker Compose deployment (v2.3)

```bash
codetrials enterprise deploy bundle --target docker-compose --out deploy/docker-compose/
codetrials enterprise deploy validate deploy/docker-compose/
```

Generates `compose.yaml`, `.env.example`, `README.md`, `configs/`, and `volumes/`.

## Run

1. `cp .env.example .env` and replace every `REPLACE_ME` placeholder.
2. `docker compose up -d`
3. Open `http://localhost:8080/app/enterprise`.

No secrets are stored in the bundle. Data persists under `./volumes/data`; configs are mounted
read-only. This is a self-hosted, local-first deployment — not a hosted SaaS.
