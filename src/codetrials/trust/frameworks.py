"""Trust framework library (Phase 9).

Framework mapping targets for AI-agent governance. Each framework has objectives, and each
objective maps to the CodeTrials controls that provide evidence for it. **These are
readiness/mapping artifacts, not certifications or compliance claims.** No framework here asserts
ISO, SOC 2, EU AI Act, or auditor approval.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.trust.common import make_id

MAPPING_DISCLAIMER = (
    "Readiness/mapping only — not a certification, audit, or compliance claim.")


@dataclass(frozen=True, slots=True)
class Objective:
    objective_id: str
    title: str
    required_controls: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class FrameworkSpec:
    framework_id: str
    name: str
    objectives: tuple[Objective, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "framework_id": self.framework_id,
            "schema_version": "1.0",
            "name": self.name,
            "label": "readiness_mapping",
            "disclaimer": MAPPING_DISCLAIMER,
            "objective_count": len(self.objectives),
            "objectives": [
                {"objective_id": o.objective_id, "title": o.title,
                 "required_controls": list(o.required_controls)}
                for o in self.objectives],
            "library_ref": make_id("cttrustfw", self.framework_id),
        }


def _obj(oid: str, title: str, *controls: str) -> Objective:
    return Objective(oid, title, tuple(controls))


_SPECS: tuple[FrameworkSpec, ...] = (
    FrameworkSpec("iso-42001", "ISO/IEC 42001 (AI management) readiness", (
        _obj("iso-42001-inventory", "AI system inventory and ownership",
             "agent_inventory_control", "agent_owner_control", "tool_inventory_control"),
        _obj("iso-42001-controls", "Operational controls for AI agents",
             "gateway_enforcement_control", "credential_scope_control", "dataflow_control"),
        _obj("iso-42001-oversight", "Human oversight",
             "human_approval_control", "workgraph_oversight_control"),
        _obj("iso-42001-monitoring", "Monitoring and validation",
             "adr_monitoring_control", "redteam_validation_control"),
        _obj("iso-42001-evidence", "Auditable evidence",
             "audit_log_integrity_control", "proof_verification_control",
             "evidence_freshness_control"),
    )),
    FrameworkSpec("nist-ai-rmf", "NIST AI RMF readiness", (
        _obj("nist-govern", "Govern: inventory and accountability",
             "agent_inventory_control", "agent_owner_control", "policy_exception_control"),
        _obj("nist-map", "Map: context and tools",
             "tool_inventory_control", "mcp_attestation_control"),
        _obj("nist-measure", "Measure: monitoring and testing",
             "adr_monitoring_control", "redteam_validation_control"),
        _obj("nist-manage", "Manage: response and enforcement",
             "gateway_enforcement_control", "incident_response_control"),
    )),
    FrameworkSpec("eu-ai-act-readiness", "EU AI Act readiness (informational)", (
        _obj("eu-risk-mgmt", "Risk management readiness",
             "redteam_validation_control", "adr_monitoring_control"),
        _obj("eu-data-governance", "Data governance readiness",
             "dataflow_control", "credential_scope_control"),
        _obj("eu-human-oversight", "Human oversight readiness",
             "human_approval_control", "workgraph_oversight_control"),
        _obj("eu-record-keeping", "Record-keeping readiness",
             "audit_log_integrity_control", "proof_verification_control"),
    )),
    FrameworkSpec("soc2-ai-agent-controls", "SOC 2-style AI-agent controls (mapping)", (
        _obj("soc2-access", "Logical access controls",
             "gateway_enforcement_control", "credential_scope_control",
             "credential_revocation_control"),
        _obj("soc2-change", "Change and oversight",
             "human_approval_control", "workgraph_oversight_control"),
        _obj("soc2-monitoring", "Monitoring",
             "adr_monitoring_control", "audit_log_integrity_control"),
        _obj("soc2-integrity", "Integrity of evidence",
             "proof_verification_control", "skillchain_signature_control"),
    )),
    FrameworkSpec("owasp-llm-agentic-risks", "OWASP LLM / agentic risks (mapping)", (
        _obj("owasp-excessive-agency", "Excessive agency",
             "gateway_enforcement_control", "human_approval_control"),
        _obj("owasp-supply-chain", "Supply chain",
             "skillchain_signature_control", "skillchain_revocation_control",
             "mcp_attestation_control"),
        _obj("owasp-data-exfil", "Sensitive data exfiltration",
             "dataflow_control", "adr_monitoring_control"),
    )),
    FrameworkSpec("csa-maestro-agentic-ai", "CSA MAESTRO agentic-AI (mapping)", (
        _obj("maestro-identity", "Agent identity and inventory",
             "agent_inventory_control", "approved_agent_control"),
        _obj("maestro-tools", "Tool and MCP governance",
             "tool_inventory_control", "mcp_auth_control", "mcp_attestation_control"),
        _obj("maestro-monitoring", "Runtime monitoring",
             "adr_monitoring_control", "redteam_validation_control"),
    )),
    FrameworkSpec("internal-ai-policy", "Internal AI policy (customizable)", (
        _obj("internal-inventory", "Maintain an agent inventory",
             "agent_inventory_control", "agent_owner_control"),
        _obj("internal-enforcement", "Enforce access policy",
             "gateway_enforcement_control"),
        _obj("internal-oversight", "Require human oversight",
             "human_approval_control"),
    )),
    FrameworkSpec("customer-security-review", "Customer security review readiness", (
        _obj("csr-access", "Access control",
             "gateway_enforcement_control", "credential_scope_control"),
        _obj("csr-monitoring", "Monitoring and response",
             "adr_monitoring_control", "incident_response_control"),
        _obj("csr-evidence", "Verifiable evidence",
             "proof_verification_control", "audit_log_integrity_control"),
    )),
    FrameworkSpec("vendor-risk", "Vendor risk readiness", (
        _obj("vendor-inventory", "Agent and tool inventory",
             "agent_inventory_control", "tool_inventory_control"),
        _obj("vendor-testing", "Security testing",
             "redteam_validation_control"),
    )),
    FrameworkSpec("privacy-review", "Privacy review readiness", (
        _obj("privacy-dataflow", "Data-flow governance",
             "dataflow_control"),
        _obj("privacy-credentials", "Credential governance",
             "credential_scope_control", "credential_revocation_control"),
    )),
)

_BY_ID = {spec.framework_id: spec for spec in _SPECS}

# CLI/framework-map accepts either the id form (iso-42001) or the category form (iso_42001).
_ALIAS = {spec.framework_id.replace("-", "_"): spec.framework_id for spec in _SPECS}


def normalize_framework_id(framework_id: str) -> str:
    if framework_id in _BY_ID:
        return framework_id
    return _ALIAS.get(framework_id, framework_id)


def catalog() -> tuple[FrameworkSpec, ...]:
    return _SPECS


def get_framework(framework_id: str) -> FrameworkSpec | None:
    return _BY_ID.get(normalize_framework_id(framework_id))


def export_library() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "kind": "trust_framework_library",
        "count": len(_SPECS),
        "disclaimer": MAPPING_DISCLAIMER,
        "frameworks": [spec.to_dict() for spec in _SPECS],
    }


def validate_library() -> tuple[bool, list[str]]:
    from codetrials.trust.controls import get_control

    errors: list[str] = []
    seen: set[str] = set()
    for spec in _SPECS:
        if spec.framework_id in seen:
            errors.append(f"duplicate framework: {spec.framework_id}")
        seen.add(spec.framework_id)
        if not spec.objectives:
            errors.append(f"{spec.framework_id}: no objectives")
        for objective in spec.objectives:
            if not objective.required_controls:
                errors.append(f"{objective.objective_id}: no required controls")
            for control in objective.required_controls:
                if get_control(control) is None:
                    errors.append(f"{objective.objective_id}: unknown control {control}")
    return (not errors), errors
