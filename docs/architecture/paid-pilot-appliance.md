# Paid Pilot Appliance (v4.0)

The Paid Pilot Appliance packages CodeTrials as a **self-hosted** pilot a real design partner can
install, run, review, and buy. It is the packaging and pilot-operations layer around the existing
v3.x platform — not a new detection engine, and not hosted SaaS.

## What it provides

- A self-hosted **Docker Compose** pilot package (`codetrials pilot-appliance compose generate`) with
  a backend service, a frontend service, a local artifact volume, an isolated internal network,
  healthchecks, and an `.env` reference only. No secrets are embedded.
- **Env and secret safety** (`codetrials pilot-appliance env validate`): env-variable names only;
  secret values are never read, printed, or persisted; private-key paths are path-contained; webhook
  URLs are forbidden in public artifacts.
- **Dry-run/confirm-gated lifecycle** (`start`/`stop`/`logs`/`reset`): dry-run by default, confirm
  required for mutation, reset is destructive and gated. No Docker daemon calls happen in tests; the
  default runner performs no process I/O.
- A **fresh-clone install doctor** (`codetrials pilot-appliance health` and `fresh-clone-test`) so a
  stranger can validate the install. Blocking and advisory issues are separated; no secrets printed.

## Boundaries

CodeTrials is **not hosted SaaS yet**. The pilot appliance is self-hosted / local-first: artifacts
stay in a local volume, and in local self-hosted mode there are no subprocessors. There is no
billing, multi-tenant cloud, SSO/RBAC, scanner, generic dashboard, or compliance framework pack.

## Reuse

The appliance reuses the shared proof-signing, hashing, and privacy helpers and the v3.x readiness/
benchmark/demo patterns. See
[v4.0-pilot-appliance-integration-map.md](../engineering/v4.0-pilot-appliance-integration-map.md).
