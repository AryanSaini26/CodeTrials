# v4.4.1 pilot provisioning and onboarding

Phase 9 reuses the existing CodeTrials pilot appliance and assessment stores. It prepares a
source-free bilateral continuous-assurance pilot package, but it does not start containers, connect
to live systems, or record customer data.

Provision the local package:

```bash
uv run codetrials commercial pilot-onboarding provision
```

This writes source-free status artifacts under:

- `.codetrials/pilot-appliance/latest/`;
- `.codetrials/assessment/latest/`.

Run the onboarding doctor:

```bash
uv run codetrials commercial pilot-onboarding doctor
```

The doctor checks signing readiness, Passport readiness, Trust Bundle, relying-party policy, signal
transmitter/receiver, MCP or GitHub adapter, clock synchronization, replay ledger, revocation,
storage, privacy, verifier, and reports. Missing live connector evidence may block onboarding even
when local provisioning succeeds.

Vendor and enterprise onboarding measurements use category buckets only:

```bash
uv run codetrials commercial pilot-onboarding vendor-template --out vendor-onboarding.json
uv run codetrials commercial pilot-onboarding enterprise-template --out enterprise-onboarding.json
uv run codetrials commercial pilot-onboarding measure vendor-onboarding.json
```

Real observations belong in `.codetrials/commercial/private/pilot-observations/`.
