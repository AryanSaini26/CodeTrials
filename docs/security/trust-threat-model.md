# Trust Center threat model

The Trust Center packages governance evidence for AI coding agents. This document states what it
protects, what it explicitly does **not** claim, and the safety boundaries.

## What it does

- Indexes existing, signed evidence and verifies proof signatures generically.
- Maps controls to AI-governance frameworks as **readiness** signals.
- Scores trust posture in buckets, finds gaps, and answers questionnaires from evidence.
- Produces a signed, independently verifiable trust proof binding every artifact.

## What it does NOT do

- **No legal advice.**
- **No certification or compliance claims** (ISO 42001, SOC 2, EU AI Act, auditor approval).
- **No fabricated customers, revenue, usage, compliance status, or certifications.**
- **No fake audit evidence.** Demo data is labeled and never treated as production evidence.

## Safety boundaries

- **Evidence-backed.** Every governance claim links to an evidence hash; unsupported claims are
  flagged, not asserted.
- **Local-first, deterministic.** No live network calls in tests; no background jobs.
- **Privacy-preserving.** Every public artifact passes `find_forbidden_keys == []`.
- **Confirm-gated mutation.** Expiring an evidence exception requires `--confirm`; `clean` is
  dry-run by default.
- **Proof-backed.** Tampering with any bound artifact invalidates the trust proof signature.

## Trust and verification

`codetrials trust proof verify trust-proof.json` recomputes the HMAC signature offline. Tampering
with the evidence index, framework map, questionnaire answers, or any bound artifact fails
verification.
