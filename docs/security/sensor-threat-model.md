# Sensor threat model

## Assets
Canonical telemetry, event store, exports, feeds, and the sensor proof.

## Non-goals
The sensor does not detect (ADR does), score governance (Trust does), or enforce (Gateway does). It
does not auto-block, kill, or quarantine real actions.

## Threats and mitigations
- **Leakage of source/prompts/secrets** — the privacy engine rejects forbidden content before
  storage/export; canonical projection drops non-schema fields; `find_forbidden_keys` guards every
  public artifact.
- **Tampered evidence** — the event store is hash-chained and the proof is HMAC-signed; tampering
  invalidates verification.
- **Replay side effects** — replay is deterministic and read-only.
- **Untrusted schema evolution** — unknown future fields are preserved but flagged.
