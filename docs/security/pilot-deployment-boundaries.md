# Pilot deployment boundaries

The pilot appliance is **self-hosted and local-first**. This document describes the deployment
boundaries.

## Self-hosted, no hosted SaaS

CodeTrials is **not hosted SaaS yet**. The pilot runs in your environment via Docker Compose;
artifacts stay in a local volume; and in local self-hosted mode there are no subprocessors.

## Dry-run/confirm-gated lifecycle

Appliance lifecycle commands (`start`, `stop`, `logs`, `reset`) are **dry-run by default and
confirm-gated**. A dry-run prints the planned command category and executes nothing. `reset` is
destructive and always confirm-gated. The default runner performs **no process I/O**, and there are
**no Docker daemon calls in tests** — tests inject a mocked runner.

## No embedded secrets

The generated `compose.yaml` embeds no secrets; values come from a referenced `.env` file (names
only). Env validation rejects secret values and webhook URLs. Secrets are referenced by
environment-variable name only and are never read, printed, or persisted.

## Live connectors are gated

Live connectors are disabled by default and are dry-run/confirm-gated. No live external calls are
made in tests. The appliance never auto-remediates or auto-revokes permissions.

See [pilot-appliance-privacy-boundaries.md](pilot-appliance-privacy-boundaries.md) and
[security-review-package-model.md](security-review-package-model.md).
