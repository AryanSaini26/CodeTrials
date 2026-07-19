# v4.7 underwriting evidence graph

The underwriting evidence graph is a source-free exchange artifact for connecting CodeTrials
technical evidence to insurance-review workflows without making coverage, pricing, or claims
decisions.

## Evidence adapters

Phase 6 normalizes these source-free inputs into typed evidence nodes:

- AuditOps Technical Testing Records
- TrustOps Answer Evidence Records
- Passports
- Continuous assurance contracts
- Signals
- Exposure records
- Incident profiles
- Identity records
- MCP Trust records
- GitHub and CI assurance records
- Privacy results
- Conformance results

Adapters keep only public categories, hashes, statuses, limitations, and narrow claim buckets. Raw
source material, repository locations, logs, prompts, diffs, URLs, secrets, insurance terms, and
private incident values stay out of public artifacts.

## Evidence quality

Every node receives a deterministic quality projection across:

- integrity
- freshness
- scope match
- subject match
- independence
- test realism
- reviewer status
- completeness
- conflict status
- fixture versus observed provenance

The quality score is the rounded average of status weights. The level is `high`, `medium`, `low`, or
`insufficient`; limitations and reason codes explain stale, missing, or conflicting evidence.

## Graph relationships

The graph supports the roadmap relationship vocabulary:

- `supports`
- `partially_supports`
- `contradicts`
- `expired_for`
- `missing_for`
- `limited_by`
- `independently_reviewed_by`
- `derived_from`
- `superseded_by`
- `affected_by_incident`
- `affected_by_dependency`

Missing required evidence is represented explicitly with `missing_for` edges so an underwriter can
see why follow-up evidence is requested.

## Conflicts and evidence requests

Conflict detection covers the initial v4.7 examples:

- submitted restricted authority versus broader Passport authority
- passing technical evidence versus recent breach signal
- no-incident submission claims versus an incident-history profile
- tested agent release hash mismatch
- stale TrustOps answer evidence
- submitted dependency categories narrower than observed exposure evidence

The graph then emits follow-up requests for updated tests, updated Passports, clarification,
incident information, dependency information, control demonstrations, independent reviewer judgment,
and remediation evidence.

## Evidence package

The Underwriting Evidence Package binds:

- the Agent Risk Submission
- exposure profile
- incident profile
- evidence graph
- testing-record count
- conflicts
- evidence requests
- limitations
- verification instructions
- signed manifest

The package remains source-free and includes `certification_claim=false` and
`insurability_claim=false`. CodeTrials records technical evidence support only; it does not decide,
recommend, quote, bind, cancel, or price insurance coverage.
