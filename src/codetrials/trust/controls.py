"""Trust control library (Phase 7).

A reusable library of AI-agent governance controls. Each control declares a description, the
evidence that satisfies it (source system + evidence category), and the framework categories it
supports.
Public-safe: categories only. Controls are governance controls, not compliance certifications.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.trust.common import make_id


@dataclass(frozen=True, slots=True)
class ControlSpec:
    control_id: str
    description: str
    # Evidence requirements: (source_system, evidence_category) pairs that satisfy the control.
    evidence_requirements: tuple[tuple[str, str], ...]
    framework_tags: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "control_id": self.control_id,
            "schema_version": "1.0",
            "description": self.description,
            "evidence_requirements": [
                {"source_system": s, "evidence_category": c}
                for s, c in self.evidence_requirements],
            "framework_tags": list(self.framework_tags),
            "library_ref": make_id("cttrustctl", self.control_id),
        }


_GOV = ("iso_42001", "nist_ai_rmf", "internal_ai_policy")
_SEC = ("soc2_ai_agent_controls", "owasp_llm_agentic_risks")

_SPECS: tuple[ControlSpec, ...] = (
    ControlSpec("agent_inventory_control", "An inventory of AI agents exists and is evidenced.",
                (("enterprise", "proof"), ("gateway", "proof")), _GOV),
    ControlSpec("agent_owner_control", "Each agent has an accountable owner.",
                (("enterprise", "proof"),), _GOV),
    ControlSpec("approved_agent_control", "Only approved agent categories operate.",
                (("gateway", "proof"), ("enterprise", "policy")), _GOV),
    ControlSpec("tool_inventory_control", "Tools and MCP servers are inventoried.",
                (("gateway", "proof"), ("enterprise", "proof")), _GOV),
    ControlSpec("mcp_attestation_control", "MCP tools require attestation.",
                (("gateway", "proof"), ("skillchain", "proof")), _SEC),
    ControlSpec("mcp_auth_control", "MCP servers require authentication.",
                (("gateway", "proof"),), _SEC),
    ControlSpec("credential_scope_control", "Credential scopes are least-privilege and evidenced.",
                (("gateway", "proof"),), _SEC),
    ControlSpec("credential_revocation_control", "Credentials can be revoked with evidence.",
                (("gateway", "proof"),), _SEC),
    ControlSpec("dataflow_control", "Sensitive data flows are controlled.",
                (("gateway", "proof"), ("adr", "proof")), _SEC),
    ControlSpec("human_approval_control", "Sensitive actions require human approval.",
                (("workgraph", "proof"),), _GOV),
    ControlSpec("skillchain_signature_control", "Skills/playbooks are signed.",
                (("skillchain", "proof"),), _SEC),
    ControlSpec("skillchain_revocation_control", "Revoked skills are blocked.",
                (("skillchain", "proof"),), _SEC),
    ControlSpec("workgraph_oversight_control", "WorkGraph orchestration has oversight.",
                (("workgraph", "proof"),), _GOV),
    ControlSpec("gateway_enforcement_control", "A gateway enforces agent access policy.",
                (("gateway", "proof"),), _SEC),
    ControlSpec("adr_monitoring_control", "Agent sessions are monitored for risk (ADR).",
                (("adr", "proof"),), _SEC),
    ControlSpec("redteam_validation_control", "Controls are red-team validated.",
                (("redteam", "proof"),), _SEC),
    ControlSpec("incident_response_control", "Agent incidents have a response process.",
                (("adr", "incident"), ("adr", "proof")), _GOV),
    ControlSpec("audit_log_integrity_control", "An integrity-protected audit log exists.",
                (("enterprise", "audit_log"),), _GOV),
    ControlSpec("proof_verification_control", "Evidence is backed by verifiable proofs.",
                (("gateway", "proof"), ("enterprise", "proof"), ("adr", "proof")), _GOV),
    ControlSpec("policy_exception_control", "Policy exceptions are tracked.",
                (("enterprise", "policy"),), _GOV),
    ControlSpec("evidence_freshness_control", "Governance evidence is kept fresh.",
                (("gateway", "proof"),), _GOV),
)

_BY_ID = {spec.control_id: spec for spec in _SPECS}


def catalog() -> tuple[ControlSpec, ...]:
    return _SPECS


def get_control(control_id: str) -> ControlSpec | None:
    return _BY_ID.get(control_id)


def export_library() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "kind": "trust_control_library",
        "count": len(_SPECS),
        "controls": [spec.to_dict() for spec in _SPECS],
    }


def validate_library() -> tuple[bool, list[str]]:
    from codetrials.trust.reasons import CONTROL_CATEGORIES, FRAMEWORK_CATEGORIES

    errors: list[str] = []
    known_frameworks = set(FRAMEWORK_CATEGORIES)
    required = set(CONTROL_CATEGORIES)
    seen: set[str] = set()
    for spec in _SPECS:
        if spec.control_id in seen:
            errors.append(f"duplicate control: {spec.control_id}")
        seen.add(spec.control_id)
        if not spec.description:
            errors.append(f"{spec.control_id}: missing description")
        if not spec.evidence_requirements:
            errors.append(f"{spec.control_id}: no evidence requirements")
        for tag in spec.framework_tags:
            if tag not in known_frameworks:
                errors.append(f"{spec.control_id}: unknown framework tag {tag}")
    # Every canonical control category (except approved_agent alias) must be present.
    for category in required:
        if category not in seen:
            errors.append(f"missing control: {category}")
    return (not errors), errors
