# SOC 2-style AI-agent controls (mapping)

**This is a mapping document, not a SOC 2 report, certification, or compliance claim.** It shows how
CodeTrials controls provide *evidence* aligned with SOC 2-style trust-services themes for AI agents.
A SOC 2 examination is performed by a licensed CPA firm; this mapping is not an examination and does
not assert an opinion.

`codetrials trust frameworks map --framework soc2-ai-agent-controls` maps:

| Theme | CodeTrials controls (evidence) |
| --- | --- |
| Logical access controls | `gateway_enforcement_control`, `credential_scope_control`, `credential_revocation_control` |
| Change and oversight | `human_approval_control`, `workgraph_oversight_control` |
| Monitoring | `adr_monitoring_control`, `audit_log_integrity_control` |
| Integrity of evidence | `proof_verification_control`, `skillchain_signature_control` |

Use this mapping to prepare for a security review; it accelerates evidence collection but does not
replace an independent audit.
