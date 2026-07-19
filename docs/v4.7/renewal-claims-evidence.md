# v4.7 renewal and claims evidence

Phase 10 adds source-free renewal comparisons and claims/incident evidence packages for underwriting
review workflows. The artifacts present technical facts only and do not determine legal or policy
causation.

## Renewal comparison

Renewal comparison covers:

- scope
- authority
- exposure
- testing
- incidents
- near misses
- dependencies
- conditions
- breaches
- remediation
- portfolio contribution

Evidence requests prioritize material changes and stale evidence. Requests remain categorical:
updated scope, authority, exposure, testing, incident information, near-miss information, dependency
information, condition status, breach information, remediation evidence, and portfolio updates.

## Claims and incident evidence timelines

Timelines can reuse source-free projections of:

- Decision Receipts
- permits
- signals
- incidents
- testing records
- remediation history

Timeline events include sequence, event kind, time bucket, subject hash, artifact hashes, summary
category, and reason codes.

## Factual causation support

Factual support presents:

- what action occurred
- which identity was involved
- which authority existed
- which controls existed
- which decisions were recorded
- which evidence changed
- which recovery occurred
- which facts remain unknown

The artifact explicitly sets `legal_causation_conclusion=false` and
`policy_causation_conclusion=false`.

## Claims Evidence Package

The package binds signed timeline, artifact hashes, verification results, control state, condition
state, incident state, limitations, factual support, and a chain-of-custody hash.
