# AppSec Validation in CI and Pull Requests

CodeTrials can validate scanner findings and block security regressions as part of a pull
request, using only public-safe artifacts.

## PR gate

The validation PR gate (`validation/pr_gate.py`) combines a supply-chain scan of the change
with a remediation/patch scan and validation results, then renders a PR comment and a required
check.

```bash
codetrials validation pr-gate --pr path/to/pr.json
codetrials validation pr-comment --pr path/to/pr.json   # markdown comment
codetrials validation pr-check  --pr path/to/pr.json    # check-run JSON
```

The gate blocks when a validated exploit path or a security-weakening change (CI disable,
permission widening, lockfile drift, dependency downgrade, untrusted post-install) is present.

## API and SDK

Run the lab as a service and drive it from CI:

```bash
codetrials validation api --host 127.0.0.1 --port 8090
```

- `POST /api/appsec-twin/v1/twins` then `POST …/twins/{id}/discover`
- `POST /api/validation/v1/campaigns` then `…/campaigns/{id}/run`
- `GET  /api/validation/v1/runs/{run_id}/exploit-graph`
- `POST /api/validation/v1/proofs/{run_id}/verify`

Python: `from codetrials_appsec import AppSecClient`. TypeScript:
`import { AppSecClient } from "@codetrials/runtime"`.

## Scheduling

Continuous validation can be scheduled (`validation/scheduler.py`) so campaigns re-run on a
cadence and regressions are caught as the app evolves.

## Safety

The gate and API only ever target the local twin and only emit public-safe data (categories,
hashes, buckets, decisions, reason codes). See
[validation-safety-boundaries.md](../security/validation-safety-boundaries.md).
