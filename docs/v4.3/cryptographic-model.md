# v4.3 cryptographic model

v4.3 introduces **public-key signing** so a vendor and an enterprise can be separate trust domains
with no shared secret. This document states the model, its boundaries, and its honest limitations.

## Signing-provider interface

All signing goes through one interface (`exchange/signing.py`), so public-key logic is not threaded
through the exchange package. Providers implement `sign`, `verify`, `algorithm`, `key_id`,
`public_material`, `describe`, and `independently_verifiable`:

- **HmacProvider** — wraps the existing v4.2 shared-secret signing. `independently_verifiable =
  False`. Retained for backward compatibility only.
- **Ed25519Provider** — public-key signing. A signer holds a 32-byte seed (private) plus the public
  key; a verify-only provider holds only the public key. `independently_verifiable = True`.
- **FixtureProvider** — deterministic, non-cryptographic, for tests/demos.

An explicit **algorithm allowlist** (`codetrials-hmac`, `ed25519`, `fixture`) is enforced
everywhere; anything else (including `none` and RSA/`RS256` substitution attempts) fails closed. No
algorithm is ever taken from an untrusted artifact and trusted blindly — the relying party's Trust
Bundle decides which algorithms and keys are acceptable.

## Ed25519 implementation

The repository has no `cryptography`/PyNaCl dependency and follows a local-first, dependency-light
ethos. v4.3 vendors the **public-domain RFC 8032 reference implementation** of Ed25519
(`exchange/ed25519_ref.py`), adapted to modern Python. This is the canonical Ed25519 algorithm:
signatures are deterministic and verify with only the public key.

**Limitation (stated honestly):** the reference implementation is **not constant-time** and has no
side-channel hardening. It is labelled **development/pilot signing, not production**, matching the
v4.3 requirement that development key generation be clearly non-production. It is suitable for the
bilateral pilot (both sides run CodeTrials) and for offline verification, but not for production
private-key custody. A future release can swap in a hardened backend behind the same signing-provider
interface without touching callers.

## Envelope v2 (type-bound, DSSE-shaped)

Signed artifacts use a DSSE-shaped envelope (`exchange/envelope.py`) whose **payload type**
participates in the signed message, so a Decision Receipt can never be verified as an Assurance
Passport (type confusion fails closed). One payload type per artifact:
`assurance_passport`, `decision_receipt`, `revocation_statement`, `evidence_manifest`,
`pilot_result`. Serialization is deterministic (canonical JSON, base64 payload). Unknown envelope
versions or unknown critical fields fail closed.

## Keys, ids, and fingerprints

- **Key id** is derived from the public key: `ed25519:<sha256(public)[:16]>` — never from private
  material.
- **Fingerprint** is `sha256:<hex>` of the public key.
- Private seeds are loaded from a **path named by an environment variable**, never embedded; the
  loader refuses group/other-accessible key files where permission bits are exposed.
- Public artifacts (issuer metadata, trust bundles) carry only public keys, fingerprints, and key
  ids — never seeds or secrets. The privacy guard rejects any that leak.

## Trust bundles and key lifecycle

The enterprise Trust Bundle (`exchange/trust_bundle.py`) is the relying party's explicit trust
statement: accepted issuers, algorithms, current + previous verification keys, revoked issuers/keys,
freshness thresholds, grace periods, and clock skew. It is **offline-first and fail-closed**:

- Trust never expands automatically; importing issuer metadata only *adds* keys.
- **Key rotation** adds a new active key and preserves verification of artifacts signed by previous
  keys (unless explicitly revoked).
- **Revocation** of a key or an issuer is honored immediately, regardless of what the issuer metadata
  still advertises.
- A missing or unreachable remote discovery can never trigger a permissive fallback; the default is
  `offline_only = True`, `fail_closed_discovery = True`.

## What is out of scope

v4.3 is **not** a certificate authority, a public key registry, or an identity provider. It verifies
signatures against an enterprise's own explicit trust bundle; it does not issue, chain, or globally
publish trust.
