# AppSec Digital Twin and Autonomous Exploit Validation Lab

The AppSec Digital Twin builds a local, runnable model of an application's security-relevant
surface and uses it to *safely validate* whether scanner findings are actually exploitable —
without ever touching a real, third-party, or production system.

## Why

Static scanners and AI code reviewers produce large volumes of *candidate* findings. Most are
not exploitable in context, and triaging them by hand is slow and error-prone. CodeTrials
closes the loop: it reconstructs the app's routes, authorization boundaries, and data
ownership from source, stands up a local simulation (the *twin*), and runs constrained
validation campaigns that attempt to reproduce an exploit path against the twin only. A
finding is labeled exploitable **only** when it is reproduced safely and locally; otherwise it
is recorded as *not reproduced*.

## Pipeline

```
Source Repo
  -> Surface Discovery        (frameworks, routes, auth model, data ownership)
  -> Digital Twin             (local-sim backend; manifest + seed personas)
  -> Validation Campaign      (per category: idor, broken_access_control, sqli, xss,
                               command_injection, path_traversal, ssrf,
                               dependency_reachability, supply_chain)
  -> Validators               (safe local reproduction inside the Agent Execution Kernel)
  -> Exploit Graph            (nodes/edges describing the validated path)
  -> Validation Proof         (HMAC-signed, offline-verifiable)
  -> Regression Pack          (fails if the weakness returns)
  -> PR gate / Intelligence / Metrics
```

## Components

- **Surface discovery** (`appsec_twin/discover.py`, `routes.py`, `auth.py`, `data.py`):
  detects frameworks and languages, enumerates routes (FastAPI, Flask, Express, OpenAPI,
  GraphQL), infers an authorization model (which routes enforce ownership/role checks), and a
  data-ownership model (object categories and `owner` relationships).
- **Twin composition** (`appsec_twin/compose.py`, `seed.py`): builds a `TwinManifest`, a
  policy, and seed personas (anonymous, user_a, user_b, admin, service_account, and an
  attacker fixture). Tokens are fake (`faketoken-…`); only hashes are public.
- **Validation lab** (`validation/`): a DSL for scenarios, per-category campaign generation,
  a kernel-backed runner, category-specific validators, an exploit-graph builder, signed
  proofs, regression packs, a PR gate, a scheduler, and validation packs.
- **Surfaces for integration**: a dashboard (`/app/appsec-twin/*`), an HTTP API
  (`/api/appsec-twin/v1/*` and `/api/validation/v1/*`), and Python/TypeScript SDKs.

## Trust boundary

The twin is a **local simulation**. CodeTrials never runs an exploit against a real or
third-party system, never emits a working weaponized payload, and never claims exploitability
without a safe local reproduction. See
[appsec-digital-twin-threat-model.md](../security/appsec-digital-twin-threat-model.md) and
[validation-safety-boundaries.md](../security/validation-safety-boundaries.md).
