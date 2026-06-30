# Release Attestation Format

A **release attestation** is a signed, offline-verifiable record binding every release artifact
into one HMAC-SHA256 signature over canonical JSON. Verification recomputes the signature;
tampering with any bound artifact invalidates it.

## Schema (`attestation_version` 1.0)

| Field | Meaning |
| --- | --- |
| `attestation_version` | Format version (`1.0`). |
| `attestation_id` | `ctrelatt_` + truncated hash of the candidate id. |
| `created_at` | ISO-8601 timestamp. |
| `codetrials_version` | Producing CodeTrials version. |
| `release_candidate_hash` | Hash of the release candidate. |
| `evidence_context_hash` | Hash of the collected evidence context. |
| `risk_profile_hash` | Hash of the risk profile. |
| `blast_radius_hash` | Hash of the blast-radius report. |
| `release_plan_hash` | Hash of the release plan. |
| `gate_result_hash` | Hash of the gate result. |
| `monitor_pack_hash` | Hash of the monitor pack manifest. |
| `outcome_hash` | Hash of the post-release outcome (empty if not yet evaluated). |
| `rollback_plan_hash` | Hash of the rollback plan (empty if not generated). |
| `decision` | The gate decision being attested. |
| `reason_codes` | Reason codes from the gate result. |
| `signature` | HMAC-SHA256 over the canonical JSON of all other fields. |

Absent artifacts hash to the empty string, so a partial pipeline still produces a verifiable
attestation. No raw source, diffs, paths, repo/company names, secrets, tokens, logs, or
production URLs appear.

## Reason-code registry

`MISSING_ACV_EVIDENCE`, `MISSING_VALIDATION_PROOF`, `HIGH_BLAST_RADIUS_AI_CHANGE`,
`PAYMENT_ROUTE_CHANGED`, `AUTH_ROUTE_CHANGED`, `MONITOR_PACK_MISSING`, `CANARY_REQUIRED`,
`POST_RELEASE_ERROR_SPIKE`, `POST_RELEASE_SECURITY_REGRESSION`, `ROLLBACK_PLAN_MISSING`,
`RELEASE_ATTESTATION_INVALID`. Each carries a severity and a default release decision.

## Signing and verification

The key comes from `CODETRIALS_RELEASE_KEY` (a local default is used if unset). Verification is
fully offline:

```bash
codetrials release-assurance attest latest --out release-attestation.json
codetrials release-assurance attest-verify release-attestation.json
```

The release evidence bundle additionally stores a hashed manifest of its members; verify it
with `codetrials release-assurance evidence-bundle-verify <bundle.zip>`.
