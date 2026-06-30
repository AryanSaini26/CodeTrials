# Release Risk Profile

The release risk profile classifies a change as `low`, `medium`, `high`, or `critical` from the
collected evidence, blast radius, change type, and history, and recommends a rollout strategy
and required controls.

## Inputs

- Collected evidence (which proofs are present/verified, which are missing).
- Blast radius (sensitive-domain flags, file/line buckets, services touched).
- Change type (`ai_generated` escalates high-blast-radius changes).
- Test coverage bucket and release history.

## Output (`risk_profile_id` = `ctriskrel_…`)

| Field | Meaning |
| --- | --- |
| `overall_risk` | low / medium / high / critical |
| `confidence` | low / medium / high (lower when evidence is missing) |
| `risk_factors` | reason-style factors (e.g. `PAYMENT_ROUTE_CHANGED`, `MISSING_ACV_EVIDENCE`) |
| `required_controls` | controls the gate should enforce (`monitor_pack`, `rollback_plan`, …) |
| `recommended_strategy` | standard / canary / blue_green / manual_hold / block |
| `limitations` | explicit note that this is local/fixture-derived, not a production assessment |

## Escalation rules (summary)

- Payment or auth route changes → at least `high`, require `validation_proof` + `monitor_pack`.
- Database migration → `high`, require `rollback_plan`.
- Missing ACV evidence on a sensitive change → `critical`.
- Missing validation proof on a payment/auth change → `high`.
- Rollback unavailable → `high`, require `rollback_plan`.
- Low-coverage tests raise the level by one bucket.

The profile is public-safe: factors and buckets only. Explain it with
`codetrials release-assurance risk-profile-explain latest`.
