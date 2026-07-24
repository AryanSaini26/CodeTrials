# CodeTrials v4.8 product RFC: Verifiable Agent Runtime

## Problem and outcome

CodeTrials can evaluate an agent and issue evidence about its authority and actions. v4.8 addresses
the deployment gap: a relying party needs evidence that the workload requesting a protected action
is the same declared image, executable, model, tool bundle, configuration, policy, and authority
that passed evaluation.

The result is an evidence-bound admission extension, not an assurance of vulnerability absence,
correct business logic, safe outputs, side-channel resistance, or trust beyond the declared boundary.

## RATS-aligned roles

| Role | v4.8 responsibility |
| --- | --- |
| Attester | Supplies platform or workload evidence and a fresh nonce response. |
| Verifier | Normalizes evidence and appraises it against configured policy, references, and endorsements. |
| Relying party | Uses the signed result with existing Passport, authority, and Action Permit rules. |
| Endorser | Supplies explicitly trusted platform, publisher, or enterprise endorsement material. |
| Reference-value provider | Supplies versioned expected measurements; trust never expands automatically. |

## Core artifacts

- **Runtime Reference Manifest:** deterministic binding of image/executable, model, tools,
  configuration, policy, dependency evidence, Passport, authority, expected platform, and limits.
- **Runtime Evidence:** normalized provider claims, a freshness result, measurements, debug state,
  and a source/assurance label.
- **Runtime Attestation Result:** a signed fail-closed verifier appraisal that records verified,
  failed, and unknown claims along with limitations.
- **Attested Workload Identity:** an ephemeral workload key binding to a valid result, manifest,
  Passport, authority, audience, and validity window.
- **Attested Execution Receipt:** a signed summary that binds one permitted action to its attested
  workload identity, not raw inputs, outputs, or tool data.
- **Re-attestation event:** a source-free Signals event that requests permit and secret-release
  re-evaluation after freshness expiry or meaningful drift.

## Trust states

Native statuses distinguish `attested`, `attested_with_limitations`, `partially_attested`, and
`software_attested` from failure or review states including `evidence_stale`,
`measurement_mismatch`, `endorsement_missing`, `reference_value_missing`, `debug_mode_detected`,
`untrusted_platform`, `revoked`, `verification_failed`, `unsupported`, and
`professional_review_required`.

## Scope controls

Every feature must map to at least one runtime-assurance dimension and an approved paid-pilot
blocker. Unmapped work is `deferred_by_scope`. Cloud and hardware adapters are fixture-first and
offline by default. External secret release is dry-run by default and a verifier error always denies
admission.
