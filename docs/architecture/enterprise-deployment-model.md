# Enterprise deployment model (v2.3)

CodeTrials Enterprise is **local-first and self-hostable**. There is no hosted SaaS in this
release.

## Targets

- **docker-compose** — single host. `codetrials enterprise deploy bundle --target docker-compose`
  generates `compose.yaml`, `.env.example` (placeholders only), `README.md`, `configs/`, `volumes/`.
- **helm** — Kubernetes. `--target helm` generates `Chart.yaml`, `values.yaml`, `templates/`,
  `README.md`. Secrets are supplied via an existing Kubernetes Secret, never inlined.
- **local CLI** — run the full loop with no server.

## Secret handling

No secrets are hardcoded in any generated file. `.env.example` and `values.yaml` use
`REPLACE_ME` placeholders. `enterprise deploy validate <dir>` scans generated files for
accidental secret-looking material and required files, and fails if any is found.

## Data location

All state lives under `.codetrials/enterprise/` (latest-pointer artifacts plus record-kind
directories). Nothing leaves the host.
