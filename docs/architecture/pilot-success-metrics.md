# Pilot success metrics

Pilot success is measured honestly with **buckets and limitations** — never fake ROI, exact money
saved, or customer claims.

## Metrics

`agentic_changes_reviewed_bucket`, `critical_findings_bucket`, `control_failures_bucket`,
`untrusted_mcp_tools_bucket`, `stale_authorizations_bucket`, `exposure_paths_bucket`,
`exposure_paths_reduced_bucket`, `proof_coverage_bucket`, `evidence_connected_bucket`,
`findings_reviewed_bucket`, `remediation_status_bucket`, `time_to_triage_bucket`,
`renewal_signal_bucket`.

Each metric is a source-free bucket (for example `none`, `few`, `several`, `many`). The success
state moves through `not_started → configured → evidence_connected → assessment_run →
findings_reviewed → report_delivered → renewal_candidate` (or `not_ready`).

## No fabricated claims

The success summary makes **no** fake ROI, exact money saved, revenue, customer, production, or
compliance claims. The renewal proposal describes the continuous-monitoring path (weekly snapshots,
drift detection, control validation, signed continuous evidence, evidence routing) in source-free
terms only. See
[continuous-monitoring-renewal-path.md](../sales/continuous-monitoring-renewal-path.md).
