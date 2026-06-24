# Self-hosted team beta

A paid/design-partner beta you can run entirely on your own infrastructure.

## What you get

- Docker Compose deployment (server, runner, Postgres, MinIO, Redis)
- GitHub App integration (PR checks and comments)
- Policy-as-code with [enterprise templates](policy-templates.md)
- Evidence bundles and provenance verification
- Team dashboard with [org analytics](org-analytics.md)
- Local/private data by default — nothing leaves your network

## Setup

```bash
codetrials deploy init --target self-hosted
cd deploy/self-hosted && cp example.env .env && docker compose up
codetrials cloud login --url http://localhost:8765
```

See [self-hosted deployment](self-hosted.md) for the full stack and
[`deploy/self-hosted/`](../deploy/self-hosted/).

## Price hypothesis

- Team hosted beta: ~$299/month
- Startup self-hosted: ~$999/month
- Enterprise: custom

Run `codetrials edition` to see which features map to which package. Licensing is
not enforced during the beta.
