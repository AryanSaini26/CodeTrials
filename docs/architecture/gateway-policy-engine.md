# Gateway policy engine

The policy engine (`policy.evaluate_call`) is the live decision point. It combines:

- **Agent identity/status** — unknown/suspended/killed agents block.
- **Tool attestation + signature** — an invalid signature blocks; a missing attestation requires
  attestation; a quarantined tool blocks.
- **Task context** — a missing required context is `gateway_insufficient_context`.
- **Permission risk** — sensitive permissions require approval; `secret_read` blocks or requires
  approval; blocked permission categories block.
- **Data-flow rules** — secret/credential data to a network-capable tool is `gateway_dataflow_blocked`;
  customer data to a public/external tool blocks; production actions require approval.
- **Credential scope** — a call outside the lease scope triggers `gateway_revoke_credential`.

The most restrictive decision wins (`worst_decision`). Decision states range from `gateway_allow` to
`gateway_kill_session`. A missing policy is itself a decision (`gateway_policy_missing`). Output
carries decisions, reason codes, and category buckets only.

`policy init/validate` generate and check a policy (allowed agents/tools, required attestation/
signature/context, permission thresholds, data-flow rules, credential-scope enforcement, offline
only).
