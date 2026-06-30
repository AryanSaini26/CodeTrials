# AI Release Assurance — Threat Model

What the AI Release Assurance Control Plane defends against, what it will not do, and the
assumptions behind its guarantees.

## Assets

- The change under release (private; never leaves the host).
- Public-safe release artifacts: candidate, evidence context, risk profile, blast radius, plan,
  gate result, monitor pack, telemetry summary, outcome, rollback plan, signed attestation.
- The HMAC signing key (`CODETRIALS_RELEASE_KEY`); a local default is used if unset.

## Adversaries and concerns

1. **A malicious or buggy AI agent shipping a risky change.** The gate requires policy-mandated
   evidence (ACV, validation proof for sensitive changes), flags high blast radius, and blocks
   when required controls (monitor pack, rollback plan/availability) are missing.
2. **An operator trying to bypass controls.** Release Assurance never auto-deploys and never
   auto-rolls back production unless explicitly configured and confirmed. Rollback is a *plan*,
   not an action. Provider adapters run in fixture mode without credentials and never mutate
   real systems by default.
3. **A tamperer altering a decision or proof.** The release attestation is HMAC-SHA256 signed
   over canonical JSON binding every artifact; the evidence bundle stores a hashed manifest.
   Any change to any bound artifact fails verification.
4. **Accidental leakage of sensitive data.** Public artifacts carry only categories, buckets,
   decisions, reason codes, hashes, and signatures. Owner identifiers are hashed; telemetry is
   reduced to signal categories and baseline/current buckets.

## Non-goals (explicit refusals)

- No deployment platform; does not replace CI/CD, observability, or incident tools.
- No auto-deploy and no unattended production rollback.
- No claim of production access when operating on fixtures.
- No fabricated production, customer, or revenue metrics.

## Assumptions

- The host running CodeTrials is trusted and isolated.
- Telemetry is fixture/synthetic unless an operator explicitly configures a live adapter (still
  read-only and disabled by default).
- Reviewers treat `local fixture` and `demo` results as such — not production assurances.

## Reason codes

Decisions use a fixed release reason-code registry (see
[release-attestation-format.md](release-attestation-format.md)), including
`MISSING_ACV_EVIDENCE`, `MISSING_VALIDATION_PROOF`, `HIGH_BLAST_RADIUS_AI_CHANGE`,
`PAYMENT_ROUTE_CHANGED`, `AUTH_ROUTE_CHANGED`, `MONITOR_PACK_MISSING`, `CANARY_REQUIRED`,
`POST_RELEASE_ERROR_SPIKE`, `POST_RELEASE_SECURITY_REGRESSION`, `ROLLBACK_PLAN_MISSING`, and
`RELEASE_ATTESTATION_INVALID`.
