# v4.7 risk-control conditions and continuous covenants

Phase 8 adds source-free condition monitoring for underwriting evidence reviews. It reuses
continuous assurance concepts without turning CodeTrials into a policy administration system.

## Risk-control conditions

The default catalog includes:

- maintain human approval for high-impact actions
- maintain action-permit enforcement
- maintain evidence freshness
- re-test quarterly
- retain incident logs
- restrict specified data categories
- maintain key rotation
- notify on authority expansion
- notify on critical dependency change
- remediate open high findings

Each condition is represented with a category, severity, evidence categories, monitoring frequency,
and source-free condition text.

## Continuous assurance projections

Continuous Assurance Contract objectives can be projected into insurance-condition artifacts using
only public categories and hashes. The projection keeps the private contract local and emits a
source-free condition package for review workflows.

## v4.4 signal monitoring

The covenant monitor consumes source-free v4.4-style signals for:

- evidence freshness
- Passport state
- objective state
- authority
- Agent Card
- tool posture
- MCP posture
- key compromise
- testing result
- incident detection

Signals normalize into `ok`, `warning`, `critical`, `expired`, `missing`, or `exception` buckets.

## Covenant statuses and recommendations

Evaluations return only the allowed statuses:

- `satisfied`
- `at_risk`
- `breached`
- `expired`
- `exception_active`
- `remediation_in_progress`
- `evidence_missing`

Recommendations are limited to:

- `no_change`
- `request_updated_evidence`
- `refer_to_underwriter`
- `restrict_monitored_scope`
- `require_remediation`
- `renewal_review_required`

CodeTrials does not cancel, alter, quote, bind, or administer insurance policies.

## Change receipts

Covenant Change Receipts bind an event, condition, evidence hashes, recommendation, and optional
human action category with a fixture signature. Receipts remain source-free and include an explicit
no-policy-action claim.
