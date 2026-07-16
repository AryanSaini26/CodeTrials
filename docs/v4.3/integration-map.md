# v4.3 integration map — reuse before you build

v4.3 (**External Agent Trust Pilot Runtime**) turns the technically complete v4.0–v4.2 platform into
a real *bilateral* trust workflow: a vendor issues a public-key-signed Assurance Passport, and an
independent enterprise relying party verifies it and admits/refuses a specific action — **with no
shared signing secret**. This map records what already exists so v4.3 extends rather than duplicates.

## Reuse table

| Component | Path | Responsibility | v4.3 use | Must not duplicate |
| --- | --- | --- | --- | --- |
| Exchange package | `src/codetrials/exchange/` | v4.2 admission (HMAC-signed) | **Extended** to v2 (public-key) | Admission pipeline, reason codes, privacy guard |
| Exchange store | `exchange/store.py` | `.codetrials/exchange` layout | **Extended** with issuers/permits/receipts/revocations/replay/pilot dirs | Path containment, atomic-ish writes |
| Reason codes | `exchange/reasons.py` | `ExchangeReasonCode` registry, `worst_decision` | **Extended** with v4.3 codes | The registry + precedence |
| Privacy guard | `exchange/privacy.py` | source-free key/secret/claim rejection | **Reused as-is** | `assert_exchange_public_artifact`, tree scan |
| HMAC signing | `gateway/common.py` (`sign_canonical`/`verify_signature`) | shared-secret proofs | **Wrapped** by a signing-provider interface | Canonical serialization |
| Credentials | `exchange/credentials.py` | presented-credential verification | Reused; feeds admission | Identity verification |
| Authority | `exchange/authority.py` | delegation/attenuation | Reused; extended for authority binding | Delegation-chain logic |
| Passport (v1) | `exchange/passport.py` | HMAC passport + posture | **Superseded** by Passport v2 with a compatibility adapter | Posture compilation |
| Admission (v1) | `exchange/admission.py` | v4.2 decision + receipt | **Superseded** by v2 evaluator with compatibility | Most-restrictive precedence |
| Permits (v1) | `exchange/permits.py` | short-lived permits | **Superseded** by signed Action Permits v2 | Single-use/expiry semantics |
| Federation | `exchange/federation.py` | trust bundles, cross-org proofs | **Extended** to public-key trust bundles | Bundle/issuer trust model |
| Feedback | `exchange/feedback.py` | posture degradation → revoke | Reused for posture events | Degradation logic |
| MCP Trust | `src/codetrials/mcp_trust/` | source-free MCP posture | Read-only evidence source for MCP profiles | MCP posture detection |
| Live GitHub/CI | `src/codetrials/live/` | webhook verify, event normalize, check previews | **Reused** for GitHub enforcement adapter | Webhook HMAC verify, dedup |
| Commercial | `src/codetrials/commercial/` | honesty guard, pilot/pricing assets | **Reused** for the v4.3 pilot offer | Fabricated-claim guard |
| Standalone verifier | `external_verify.py` | offline artifact verify | **Extended** with Envelope v2 artifact types | Dispatch-by-content |
| Release readiness | `release/v1.py` (`ReadinessCheck`) | readiness primitives | **Reused** for v4.3 readiness | Summary/markdown/html |
| Exchange API | `exchange/api.py` | `/api/exchange/v1/*` | **Extended** with `/v2/*` (v1 preserved) | Auth, source-free guard |
| Python SDK | `sdk/python/codetrials_exchange/` | ExchangeClient | **Extended** with v2 clients | Local/HTTP dual mode |
| TS SDK | `sdk/typescript/src/exchange.ts` | ExchangeClient | **Extended** with v2 clients | Fetch wrapper |
| Frontend | `frontend/` (Next.js) | `/exchange` page | **One focused** pilot view added | Design system, source-free banner |

## Duplicate-risk areas (explicit)

- **Signing.** v4.2 is HMAC-only. Do **not** thread public-key logic through the exchange package;
  introduce a single signing-provider interface (`exchange/signing.py`) that both HMAC and Ed25519
  implement, and route all v2 signing through it.
- **Reason codes.** Extend the one registry in `reasons.py`; never define a second list.
- **Privacy.** Reuse `exchange/privacy.py` for every new artifact; never write a parallel guard.
- **Webhooks.** Reuse `live/` GitHub webhook verification; do not reimplement HMAC/dedup.
- **Admission precedence.** One most-restrictive-wins evaluator; v2 supersedes v1 behind a
  compatibility adapter, never a fork.

## Compatibility

- v4.2 exchange fixtures, artifacts, `/api/exchange/v1/*`, and the v4.2 demo/attack-suite must keep
  working. Passport/receipt/permit v1 stay readable through adapters.
- New Envelope v2 artifacts are additive; the standalone verifier recognizes both.

## No new code before this map

Every v4.3 subsystem below maps to an existing component or a justified new one:
`signing.py` (new; wraps existing HMAC), `envelope.py` (new; DSSE-shaped), `issuers.py`,
`trust_bundle_v2` (extends federation), `passport_v2`, `evidence_manifest`, `action_profiles`,
`admission_v2`, `receipts_v2`, `permits_v2`, `revocation`, `replay`, `mcp_adapter`, `github_adapter`,
`bilateral` (pilot lab), `pilot_appliance`, `readiness (release/v4_3.py)`.
