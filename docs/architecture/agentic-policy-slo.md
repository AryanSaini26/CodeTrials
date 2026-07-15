# Agentic policy SLOs (v3.8)

Policy SLOs evaluate agentic policy health objectives against the posture snapshot. States use
buckets only — never fake exact percentages.

## Default policy SLOs (10)

`no_critical_unblocked_exposure_paths`, `no_stale_high_risk_authorization`,
`no_untrusted_mcp_network_tool`, `no_agentic_pr_without_proof`,
`no_failed_scanner_promoted_to_approve`, `no_expired_authorization_with_write_access`,
`no_missing_gateway_policy_for_sensitive_tool`, `no_proof_older_than_freshness_bucket`,
`no_critical_adr_without_response_plan`, `all_public_artifacts_source_free`.

## Status buckets

`met`, `at_risk`, `breached`, `missing_evidence`, `unknown`. Breaches link to the evidence hashes and
reason codes; a breach emits `CONTROL_TOWER_SLO_BREACHED`.

```console
codetrials control-tower slo template --out policy-slo.yaml
codetrials control-tower slo validate policy-slo.yaml
codetrials control-tower slo evaluate --out policy-slo-status.json
codetrials control-tower slo explain policy-slo-status.json
```

SLO categories and status buckets only — never fake percentages or private data.
