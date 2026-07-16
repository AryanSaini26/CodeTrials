# Action Permits & Decision Receipts v2

## Action Permit (`exchange/permits_v2.py`)

After an `admit`, the exchange issues a short-lived, EdDSA-signed Action Permit bound to one issuer,
subject, audience, action profile, and resource. Claims: `iss`/`sub`/`aud`/`iat`/`nbf`/`exp`/`jti`,
an explicit **token type** (`codetrials-action-permit`), passport and policy hashes, action profile,
resource hash, scope, `max_use`, optional confirmation-key thumbprint, and receipt reference.

`verify_permit` enforces the algorithm allowlist, explicit token-type checking (a permit is not an
id/passport/receipt — a Decision Receipt presented as a permit fails as `wrong_type`), audience/
issuer/action-profile/resource binding (a permit for one resource or a read profile cannot authorize
another), short expiry, and clock skew.

## Replay, revocation, posture (`exchange/replay.py`)

An atomic, restart-safe `ReplayLedger` consumes permits by `jti` (single-use or bounded `max_use`),
with idempotency-key support so legitimate retries return the original result without a second side
effect. A `RevocationStore` revokes permits, passports, issuers, and keys immediately. Posture events
(critical finding, objective breach, evidence expiry, identity revocation, permission expansion, MCP
descriptor drift, tampered evidence, key compromise) fail closed and revoke the affected passport.

## Decision Receipt (`exchange/receipts_v2.py`)

A public-key-signed record (Envelope v2, type `decision_receipt`) of *why* an action was admitted,
refused, or sent for approval — hashes, buckets, and reason codes only. Verifiable with the relying
party's public key; never a repository name, URL, tool argument, or identity; never replayable as a
permit.
