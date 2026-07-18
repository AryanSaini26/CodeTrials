# Production-pilot security review

v4.4.1 prepares CodeTrials for a paid sandbox pilot review. It must not be described as a certified
production platform.

## Review scope

- Architecture and trust boundaries between agent vendor, enterprise relying party, CodeTrials
  evidence, and protected GitHub/MCP/CI actions.
- Managed signing boundary: development and fixture signers are refused in production-pilot mode;
  managed signing references export public keys only.
- Replay and revocation: Action Permit replay ledgers, permit revocation, issuer-key compromise,
  stale evidence, and Signal Response Receipts.
- MCP and GitHub enforcement: enterprise authorization remains authoritative and assurance is an
  additional gate.
- Deployment: HTTPS required, secure headers required, explicit CORS required, request-size limits,
  separate vendor and enterprise storage, separate signing identities, persistent storage, health
  checks, and safe teardown.
- Backup/deletion: receipt archive, Trust Bundle restore, replay ledger restore, key-reference
  removal, customer-specific artifact removal, and source-free deletion receipt.

## Reviewer handoff

CodeTrials can generate source-free scope material with:

```bash
uv run codetrials commercial production-pilot security-review
uv run codetrials commercial production-pilot hardening
```

Aryan must obtain the real reviewer and record private reviewer notes only under
`.codetrials/commercial/private/`.
