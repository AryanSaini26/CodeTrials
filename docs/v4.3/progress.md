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

## Phase 2 — Assurance Passport v2 (T011–015)

| Ticket | Status | Files | Tests | Completed |
| --- | --- | --- | --- | --- |
| 011 Passport v2 schema | completed | `exchange/passport_v2.py` | `test_v43_passport.py` | 2026-07-16 |
| 012 evidence binding | completed | `exchange/evidence_manifest.py` | `test_v43_passport.py` | 2026-07-16 |
| 013 action profiles | completed | `exchange/action_profiles.py` | `test_v43_passport.py` | 2026-07-16 |
| 014 delegated authority | completed | `exchange/delegation.py` | `test_v43_passport.py` | 2026-07-16 |
| 015 lifecycle + v1 migration | completed | `exchange/passport_v2.py` | `test_v43_passport.py` | 2026-07-16 |

See [passport-v2](passport-v2.md). Passport binds subject + authority hash + evidence-manifest hash;
mints into an Envelope v2; verifies cross-org with public key only; read vs. mutation profiles differ;
delegation rejects confused-deputy/escalation shapes; v1 migration is clearly identified.

## Phase 3 — admission core (T016–020)

| Ticket | Status | Files | Tests | Completed |
| --- | --- | --- | --- | --- |
| 016 relying-party policy v2 | completed | `exchange/policy_v2.py` | `test_v43_admission.py` | 2026-07-16 |
| 017 admission evaluator | completed | `exchange/admission_v2.py` | `test_v43_admission.py` | 2026-07-16 |
| 018 Decision Receipt v2 | completed | `exchange/receipts_v2.py` | `test_v43_admission.py` | 2026-07-16 |
| 019 Action Permits | completed | `exchange/permits_v2.py` | `test_v43_admission.py` | 2026-07-16 |
| 020 replay + revocation + posture | completed | `exchange/replay.py` | `test_v43_admission.py` | 2026-07-16 |

See [relying-party-policy](relying-party-policy.md) and [action-permits](action-permits.md). The
evaluator is deterministic and most-restrictive-wins; a receipt cannot be replayed as a permit;
single-use permits cannot be consumed twice; posture events revoke the passport.

## Phase 4 — MCP relying-party enforcement (T021–025)

| Ticket | Status | Files | Tests | Completed |
| --- | --- | --- | --- | --- |
| 021 MCP auth-context normalizer | completed | `exchange/mcp_adapter.py` | `test_v43_mcp.py` | 2026-07-16 |
| 022 enterprise-managed compat | completed | `exchange/mcp_adapter.py` | `test_v43_mcp.py` | 2026-07-16 |
| 023 protected-tool policy | completed | `exchange/mcp_adapter.py` | `test_v43_mcp.py` | 2026-07-16 |
| 024 admission middleware | completed | `exchange/mcp_adapter.py` | `test_v43_mcp.py` | 2026-07-16 |
| 025 conformance + attack fixtures | completed | `tests/test_v43_mcp.py` | `test_v43_mcp.py` | 2026-07-16 |

See [mcp-integration](mcp-integration.md). Both authz and assurance must pass; unknown tools need the
mutating profile; bypass (missing/mis-bound permit) is detected; permits are single-use.

## Phase 5 — GitHub relying-party enforcement (T026–030)

| Ticket | Status | Files | Tests | Completed |
| --- | --- | --- | --- | --- |
| 026 webhook hardening (reuse v3.4) | completed | `exchange/github_adapter.py` | `test_v43_github.py` | 2026-07-16 |
| 027 event normalization | completed | `exchange/github_adapter.py` | `test_v43_github.py` | 2026-07-16 |
| 028 action profiles + repo policy | completed | `exchange/github_adapter.py` | `test_v43_github.py` | 2026-07-16 |
| 029 check-run previews | completed | `exchange/github_adapter.py` | `test_v43_github.py` | 2026-07-16 |
| 030 pre-merge re-evaluation | completed | `exchange/github_adapter.py` | `test_v43_github.py` | 2026-07-16 |

See [github-integration](github-integration.md). Workflow changes get stricter profiles; unknown
authorship escalates to approval; revocation blocks a prior admit; check runs are dry-run/source-free.

## Phase 6 — bilateral pilot lab (T031–035)

| Ticket | Status | Files | Tests | Completed |
| --- | --- | --- | --- | --- |
| 031 vendor fixture | completed | `exchange/bilateral.py` | `test_v43_bilateral.py` | 2026-07-16 |
| 032 enterprise fixture | completed | `exchange/bilateral.py` | `test_v43_bilateral.py` | 2026-07-16 |
| 033 successful bilateral demo | completed | `exchange/bilateral.py` | `test_v43_bilateral.py` | 2026-07-16 |
| 034 adversarial attack suite | completed | `exchange/bilateral.py` | `test_v43_bilateral.py` | 2026-07-16 |
| 035 perf/reliability/recovery | completed | `exchange/bilateral.py` | `test_v43_bilateral.py` | 2026-07-16 |

See [bilateral-pilot](bilateral-pilot.md). Two separate trust domains, no shared signing secret,
13-case attack suite all blocked, observed metrics reported separately from targets.

## Phase 7 — pilot appliance (T036–040)

| Ticket | Status | Files | Tests | Completed |
| --- | --- | --- | --- | --- |
| 036 bilateral appliance | completed | `exchange/pilot_appliance.py` | `test_v43_pilot_appliance.py` | 2026-07-16 |
| 037 onboarding doctor | completed | `exchange/pilot_appliance.py` | `test_v43_pilot_appliance.py` | 2026-07-16 |
| 038 run-once orchestrator | completed | `exchange/pilot_appliance.py` | `test_v43_pilot_appliance.py` | 2026-07-16 |
| 039 pilot metrics | completed | `exchange/pilot_appliance.py` | `test_v43_pilot_appliance.py` | 2026-07-16 |
| 040 security-review package | completed | `exchange/pilot_appliance.py` | `test_v43_pilot_appliance.py` | 2026-07-16 |

See [security-review](security-review.md), [threat-model](threat-model.md),
[limitations](limitations.md). Appliance bundles are secret-free (env names only), doctor separates
blocking/advisory, run-once is idempotent + dry-run, metrics ship empty.

## Phase 8 — API, SDKs, verifier, UI (T041–045)

| Ticket | Files | Tests |
| --- | --- | --- |
| 041 Exchange v2 API | `exchange/api.py` | `test_v43_surfaces.py` |
| 042 Python SDK v2 | `sdk/python/codetrials_exchange/__init__.py` | `test_v43_surfaces.py` |
| 043 TypeScript SDK v2 | `sdk/typescript/src/exchange.ts` | frontend build |
| 044 standalone verifier upgrade | `external_verify.py` | `test_v43_surfaces.py` |
| 045 focused pilot UI | `frontend/app/exchange/pilot/` | `exchange-pilot.test.tsx` |

See [api-sdk-verifier](api-sdk-verifier.md). `codetrials-verify --public-key` verifies Envelope v2
offline; the `/exchange/pilot` page renders the bilateral flow source-free.

## Phase 9 — commercial pack, demo pack, readiness, release hardening (T046–050)

| Ticket | Files | Tests |
| --- | --- | --- |
| 046 pilot offer | `exchange/pilot_offer.py` | `test_v43_commercial.py` |
| 047 MAP + success criteria + gates | `exchange/pilot_offer.py` | `test_v43_commercial.py` |
| 048 complete v4.3 demo pack | `exchange/demo_pack_v43.py` | `test_v43_commercial.py` |
| 049 complete v4.3 readiness | `release/v4_3.py` | `test_v43_commercial.py` |
| 050 release hardening + migration | README, CHANGELOG, `docs/v4.3/*` | full gate |

All nine phases complete. `codetrials v4.3 readiness` overall status is `pilot_ready`; commercial
milestones remain warnings until observed evidence is recorded. The privacy guard was extended to be
Envelope v2-aware (it decodes and validates base64 payloads instead of flagging the blob).

## Status: v4.3 technically complete

Two separate trust domains; no shared signing secret; passport and receipt verify with public
material only; admission is deterministic and fail-closed; authority only narrows; replay/revocation
enforced; no source-free privacy violation; standalone verifier verifies offline. Commercial proof
(qualified vendor/enterprise, signed scope, paid pilot, renewal) is human field work reported as
warnings, never fabricated.

## Known limitations (running)

- Ed25519 is vendored pure-Python (RFC 8032 reference): correct and deterministic, **not
  constant-time**, labelled development/pilot signing only — not for production key custody.
- Commercial proof is human field work; readiness reports it as warnings and never fabricates it.
