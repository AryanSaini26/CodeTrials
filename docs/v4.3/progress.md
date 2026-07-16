# v4.3 progress

Status legend: `not_started` · `in_progress` · `completed` · `blocked`.

## Phase 0 — foundations (T001–005)

| Ticket | Status | Files | Tests | Verify | Completed |
| --- | --- | --- | --- | --- | --- |
| 001 audit / integration map | completed | `docs/v4.3/integration-map.md` | — | doc review | 2026-07-16 |
| 002 product RFC | completed | `docs/v4.3/product-rfc.md` | — | doc review | 2026-07-16 |
| 003 storage layout | completed | `exchange/store.py` (v4.3 dirs) | `test_v43_foundation.py` | `pytest -k v43_foundation` | 2026-07-16 |
| 004 reason-code registry | completed | `exchange/reasons.py` (V43 codes) | `test_v43_foundation.py` | `pytest -k v43_foundation` | 2026-07-16 |
| 005 scope-guard + readiness skeleton | completed | `exchange/scope.py`, `release/v4_3.py`, `cli.py` | `test_v43_foundation.py` | `codetrials v4.3 scope-check` | 2026-07-16 |

## Phase 1 — public-key signing and cross-organization trust (T006–010)

| Ticket | Status | Files | Tests | Verify | Completed |
| --- | --- | --- | --- | --- | --- |
| 006 signing-provider interface | completed | `exchange/signing.py` | `test_v43_signing.py` | `pytest -k v43_signing` | 2026-07-16 |
| 007 Ed25519 signing | completed | `exchange/ed25519_ref.py`, `exchange/signing.py` | `test_v43_signing.py` | round-trip/tamper/wrong-key | 2026-07-16 |
| 008 Envelope v2 | completed | `exchange/envelope.py` | `test_v43_signing.py` | type-confusion/tamper tests | 2026-07-16 |
| 009 issuer metadata + discovery | completed | `exchange/issuers.py` | `test_v43_signing.py` | offline metadata validate | 2026-07-16 |
| 010 enterprise trust bundles | completed | `exchange/trust_bundle.py` | `test_v43_signing.py` | rotation/revocation resolve | 2026-07-16 |

See [cryptographic-model](cryptographic-model.md). Cross-org proof: a vendor signs an envelope with a
private seed; an enterprise resolves the public key from its trust bundle and verifies with no shared
secret; wrong key, revoked key/issuer, unknown key, and unsupported algorithm all fail closed.

## Phases 2–9

All `not_started` — see [implementation-plan](implementation-plan.md). This file is updated after
every ticket with files changed, tests added, verification commands, known limitations, and the
completion date.

## Known limitations (running)

- Ed25519 is vendored pure-Python (RFC 8032 reference): correct and deterministic, **not
  constant-time**, labelled development/pilot signing only — not for production key custody.
- Commercial proof is human field work; readiness reports it as warnings and never fabricates it.
