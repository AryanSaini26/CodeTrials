# ISO/IEC 42001 readiness mapping

**This is a readiness/mapping document, not a certification or compliance claim.** It shows how
CodeTrials controls provide *evidence* toward ISO/IEC 42001 (AI management system) objectives. It is
not legal advice and does not assert conformance or auditor approval.

`codetrials trust frameworks map --framework iso-42001` maps the following objectives to controls:

| Objective | CodeTrials controls (evidence) |
| --- | --- |
| AI system inventory and ownership | `agent_inventory_control`, `agent_owner_control`, `tool_inventory_control` |
| Operational controls for AI agents | `gateway_enforcement_control`, `credential_scope_control`, `dataflow_control` |
| Human oversight | `human_approval_control`, `workgraph_oversight_control` |
| Monitoring and validation | `adr_monitoring_control`, `redteam_validation_control` |
| Auditable evidence | `audit_log_integrity_control`, `proof_verification_control`, `evidence_freshness_control` |

Each objective is reported as `mapped`, `partial`, `missing`, `not_applicable`, or `unknown` based on
which controls have satisfying, fresh evidence. Gaps feed the remediation roadmap. Conformance to
ISO/IEC 42001 is determined by an accredited certification body, not by this mapping.
