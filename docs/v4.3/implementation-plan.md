# v4.3 implementation plan

Nine phases, fifty tickets. Each phase gates on `ruff` + `pyright` + `pytest` + `release check`
(plus frontend checks where relevant) and is committed separately. Reuse before building
(see [integration-map](integration-map.md)); never weaken an existing fail-closed behavior.

| Phase | Tickets | Deliverable |
| --- | --- | --- |
| 0 | 001–005 | Repo audit, RFC, storage layout, reason-code registry, scope-guard + readiness skeleton |
| 1 | 006–010 | Signing-provider interface, Ed25519, Envelope v2, issuer metadata, trust bundles |
| 2 | 011–015 | Assurance Passport v2, evidence binding, action profiles, delegation binding, lifecycle |
| 3 | 016–020 | Relying-party policy v2, admission evaluator, Decision Receipt v2, Action Permits, replay/revocation |
| 4 | 021–025 | MCP normalizer, enterprise-managed compat, tool policy, admission middleware, fixtures |
| 5 | 026–030 | GitHub webhook hardening, event normalize, profiles/policy, check runs, re-evaluation |
| 6 | 031–035 | Vendor fixture, enterprise fixture, bilateral demo, attack suite, perf/reliability |
| 7 | 036–040 | Pilot appliance, onboarding doctor, run-once orchestrator, metrics, security-review pack |
| 8 | 041–045 | Exchange v2 API, Python + TS SDKs, standalone verifier upgrade, focused pilot UI |
| 9 | 046–050 | Pilot offer, MAP/gates, demo pack, v4.3 readiness, release hardening + migration |

## Cryptographic approach

The repo has no `cryptography`/PyNaCl dependency and follows a local-first, dependency-light ethos.
v4.3 vendors a compact **pure-Python Ed25519 (RFC 8032 reference, public domain)** in
`exchange/signing.py`, behind a signing-provider interface alongside the existing HMAC provider. It
is explicitly labelled **development/pilot signing, not constant-time, not production** — matching
the RFC requirement that development key generation be clearly non-production. This enables true
cross-organization verify-with-public-key, offline and deterministically, without a compiled
dependency. See [cryptographic-model](cryptographic-model.md).

## Invariants

UTC-aware timestamps; deterministic serialization for signed payloads; atomic-ish managed writes;
path-containment + symlink rejection; explicit algorithm allowlists; no private keys/secrets/raw
credentials in public artifacts; network disabled/mocked in tests; external mutation dry-run +
confirm-gated; most-restrictive-wins; fail closed everywhere.
