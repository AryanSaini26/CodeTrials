# Continuous control validation (v3.8)

Continuous control validation tracks whether the key agentic-risk controls are present and working,
derived from the posture snapshot. Each control reports a status bucket and links to the source-free
artifact hashes it relied on.

## Control categories (15)

`proof_before_merge`, `github_check_required`, `mcp_auth_required`, `mcp_trusted_tools_only`,
`gateway_policy_enforced`, `identity_envelope_fresh`, `authorization_not_expired`,
`no_orphaned_agents`, `adr_detection_enabled`, `trust_evidence_fresh`, `scanner_evidence_present`,
`live_bridge_config_valid`, `privacy_guard_active`, `fake_claim_guard_active`,
`proof_verification_passing`.

## Status buckets

`passing`, `warning`, `failing`, `missing_evidence`, `not_applicable`, `unknown`. A control backed by
a source system that is absent from the snapshot is `missing_evidence`; the privacy and fake-claim
guards are structural guarantees and always `passing`.

```console
codetrials control-tower controls validate --out control-validation-status.json
codetrials control-tower controls catalog --out control-catalog.json
codetrials control-tower controls explain control-validation-status.json
```

Control categories, status buckets, and hashes only — no source or private data.
