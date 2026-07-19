# v4.7 appetite profiles and risk-selection support

Phase 7 adds deterministic appetite-profile support for source-free underwriting evidence reviews.
The profile is controlled by the insurer, broker, MGA, or review operator; CodeTrials compiles and
evaluates it as technical decision support only.

## Appetite profile fields

The profile captures:

- agent categories
- deployment categories
- prohibited actions
- maximum authority
- data restrictions
- required human oversight
- required controls
- testing frequency
- incident tolerances
- dependency tolerances
- required evidence
- referral rules
- condition templates

Compilation detects missing required fields, contradictions, impossible combinations, unsafe
permissive defaults, and version mismatches. Critical compile findings make the profile invalid for
automated decision-support evaluation until corrected.

## Evaluation order

Evaluation is recorded in the roadmap order:

1. validate submission
2. validate subject and scope
3. verify technical testing
4. evaluate evidence quality
5. evaluate exposure
6. evaluate incidents
7. evaluate dependencies
8. evaluate required controls
9. identify conditions
10. apply the most restrictive applicable rule
11. produce decision support

Allowed recommendation buckets are:

- `within_appetite`
- `within_appetite_with_conditions`
- `refer_to_underwriter`
- `outside_configured_appetite`
- `insufficient_evidence`
- `unsupported_risk`

These are configured-appetite support buckets, not insurance determinations.

## Human underwriter decisions

CodeTrials can record an external human decision category:

- `continue_review`
- `request_information`
- `conditionally_acceptable`
- `acceptable`
- `outside_appetite`
- `withdrawn`

The record explicitly marks that CodeTrials did not make the human decision.

## Signed evidence records

The signed Underwriting Evidence Record binds the submission hash, appetite version, evidence package,
exposure and incident hashes, dependency hashes, recommendation bucket, conditions, optional external
human decision, limitations, timestamp bucket, and fixture signature.

The record keeps `certification_claim=false` and `insurability_claim=false`; it is a source-free
evidence exchange artifact and not a regulated insurance transaction.
