# Continuous Agent Assurance Design-Partner Pilot

The design-partner pilot is intentionally narrow:

- one vendor;
- one enterprise;
- one agent;
- one protected workflow;
- one identity source;
- one Assurance Passport;
- one signal stream;
- fourteen to thirty days.

Generate the machine-readable package:

```bash
uv run codetrials commercial offer pilot --out design-partner-pilot.json
```

## Required scenarios

- Trusted baseline admission
- Evidence becomes stale
- Assurance objective becomes at risk
- Delegated authority narrows
- Passport revoked
- Issuer key compromised

## Boundary

Customer-specific engineering requires a signed scope and payment commitment. The pilot does not
promise unlimited custom integration work.
