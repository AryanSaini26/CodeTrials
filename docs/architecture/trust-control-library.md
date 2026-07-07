# Trust control library

`src/codetrials/trust/controls.py` is a reusable library of AI-agent governance controls. Each
control declares a description, the evidence that satisfies it (source system + evidence category),
and the framework categories it supports. `validate_library()` guarantees every canonical control
category is present with a description, evidence requirements, and valid framework tags.

## Controls

`agent_inventory_control`, `agent_owner_control`, `approved_agent_control`, `tool_inventory_control`,
`mcp_attestation_control`, `mcp_auth_control`, `credential_scope_control`,
`credential_revocation_control`, `dataflow_control`, `human_approval_control`,
`skillchain_signature_control`, `skillchain_revocation_control`, `workgraph_oversight_control`,
`gateway_enforcement_control`, `adr_monitoring_control`, `redteam_validation_control`,
`incident_response_control`, `audit_log_integrity_control`, `proof_verification_control`,
`policy_exception_control`, `evidence_freshness_control`.

## Evaluation

`src/codetrials/trust/control_eval.py` evaluates each control against the indexed evidence and
optional freshness report. A control is `satisfied` when at least one requirement is met with valid,
fresh evidence; `stale` when the evidence exists but is stale; `partial` when evidence is present but
not verifiable; `missing` when no evidence is found; and `unknown` when nothing applies. Each result
carries a coverage bucket, evidence hashes, reason codes, and limitations. These are governance
controls, not compliance certifications.
