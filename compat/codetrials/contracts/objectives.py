"""Assurance objective library and registry (Trials 013-016).

Each objective definition binds a source-free ``evaluation`` to an existing CodeTrials evidence
adapter, the required evidence, the possible result states, reason codes, an explanation, and a
recommended remediation category. The registry introduces no detection logic — evaluators (Batch 4)
consume these definitions and the adapters' source-free artifacts.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ObjectiveDefinition:
    evaluation: str
    category: str
    adapter: str
    required_artifacts: tuple[str, ...]
    what_measured: str
    what_not_measured: str
    remediation_category: str
    result_states: tuple[str, ...] = (
        "met", "at_risk", "breached", "insufficient_evidence", "not_applicable")
    reason_codes: tuple[str, ...] = field(default_factory=tuple)
    limitations: tuple[str, ...] = field(default_factory=tuple)

    def to_public_dict(self) -> dict[str, object]:
        return {
            "evaluation": self.evaluation,
            "category": self.category,
            "adapter": self.adapter,
            "required_artifacts": list(self.required_artifacts),
            "result_states": list(self.result_states),
            "reason_codes": list(self.reason_codes),
            "what_measured": self.what_measured,
            "what_not_measured": self.what_not_measured,
            "remediation_category": self.remediation_category,
            "limitations": list(self.limitations or (
                "measures_recorded_source_free_evidence_not_global_runtime_safety",)),
        }


def _d(evaluation: str, category: str, adapter: str, artifacts: tuple[str, ...],
       measured: str, not_measured: str, remediation: str) -> ObjectiveDefinition:
    return ObjectiveDefinition(
        evaluation=evaluation, category=category, adapter=adapter,
        required_artifacts=artifacts, what_measured=measured, what_not_measured=not_measured,
        remediation_category=remediation,
        reason_codes=("CONTRACT_OBJECTIVE_MET", "CONTRACT_OBJECTIVE_AT_RISK",
                      "CONTRACT_OBJECTIVE_BREACHED", "CONTRACT_EVIDENCE_MISSING"))


_DEFINITIONS: tuple[ObjectiveDefinition, ...] = (
    _d("critical_authorization_valid", "agent_authorization", "identity",
       ("identity-policy-decision", "identity-proof"),
       "whether critical agent actions have valid, fresh authorization evidence",
       "whether every action was individually inspected",
       "reduce_agent_scope"),
    _d("delegation_valid", "delegation_validity", "identity",
       ("identity-policy-decision", "identity-proof"),
       "whether delegated authority is valid, scoped, and not expired",
       "the content of delegated tasks",
       "expire_stale_authorization"),
    _d("high_risk_tools_governed", "mcp_trust", "mcp_trust",
       ("mcp-policy-decision", "mcp-proof"),
       "whether high-risk MCP tools are approved or blocked",
       "the runtime behavior of tools",
       "remove_untrusted_tool"),
    _d("mcp_permission_posture_ok", "mcp_permission", "mcp_trust",
       ("mcp-policy-decision",),
       "whether MCP permission posture is within policy",
       "raw tool inputs or outputs",
       "tighten_gateway_policy"),
    _d("no_tool_descriptor_drift", "tool_descriptor_drift", "mcp_trust",
       ("mcp-policy-decision",),
       "whether tool descriptors drifted from the trusted baseline",
       "tool source code",
       "require_mcp_auth"),
    _d("critical_changes_proven", "agentic_change", "change",
       ("change-policy-decision", "change-proof"),
       "whether critical AI-authored changes have valid assurance proofs",
       "the diff content of changes",
       "require_proof_before_merge"),
    _d("scanner_evidence_present", "scanner_evidence", "trust",
       ("trust-gaps",),
       "whether external scanner evidence is present and recent",
       "the scanner's raw findings",
       "refresh_trust_evidence"),
    _d("no_critical_unblocked_paths", "exposure_path", "exposure",
       ("exposure-scorecard", "exposure-proof"),
       "whether critical unblocked exposure paths exist",
       "the topology of your infrastructure",
       "reduce_agent_scope"),
    _d("controls_passing", "control_validation", "control_tower",
       ("control-validation-status",),
       "whether continuous controls are passing",
       "control implementation internals",
       "tighten_gateway_policy"),
    _d("evidence_fresh", "evidence_freshness", "control_tower",
       ("posture-snapshot",),
       "whether upstream evidence is fresh enough for the objective",
       "the evidence content itself",
       "schedule_followup_snapshot"),
    _d("proofs_valid", "proof_validity", "control_tower",
       ("control-tower-proof",),
       "whether the source proofs verify",
       "runtime safety",
       "require_proof_before_merge"),
    _d("remediation_on_time", "remediation_timeliness", "control_tower",
       ("triage-plan",),
       "whether open remediation commitments are within window",
       "who performed the remediation",
       "schedule_followup_snapshot"),
    _d("no_expired_exceptions", "exception_expiry", "control_tower",
       ("policy-slo-status",),
       "whether any risk-acceptance exceptions have expired",
       "the rationale text of exceptions",
       "require_github_check"),
    _d("live_github_ci_covered", "live_coverage", "live",
       ("live-status",),
       "whether Live GitHub/CI coverage is configured and current",
       "repository contents",
       "require_github_check"),
    _d("routing_ready", "evidence_routing", "evidence_router",
       ("evidence-router-bundle",),
       "whether evidence routing to buyer workflows is ready",
       "destination credentials",
       "refresh_trust_evidence"),
    _d("incident_response_ready", "incident_response", "adr",
       ("adr-detection",),
       "whether incident-response detection is enabled",
       "incident contents",
       "enable_adr_rule"),
    _d("privacy_guard_passing", "privacy_validation", "control_tower",
       ("posture-snapshot",),
       "whether the source-free privacy guard is active and passing",
       "private data (there is none in public artifacts)",
       "require_github_check"),
    _d("policy_slos_met", "policy_slo", "control_tower",
       ("policy-slo-status",),
       "whether policy SLOs are met",
       "SLO implementation internals",
       "tighten_gateway_policy"),
    _d("high_severity_findings_reviewed", "finding_review", "assessment",
       ("assessment-findings", "finding-review-state"),
       "whether high-severity assessment findings were reviewed",
       "raw reviewer notes",
       "require_proof_before_merge"),
    _d("assessment_scope_covered", "assessment_scope", "assessment",
       ("assessment-scope",),
       "whether the agreed assessment scope is covered by evidence",
       "repository or team identities",
       "schedule_followup_snapshot"),
)

_BY_EVALUATION = {d.evaluation: d for d in _DEFINITIONS}


def all_definitions() -> tuple[ObjectiveDefinition, ...]:
    return _DEFINITIONS


def definition_for(evaluation: str) -> ObjectiveDefinition | None:
    return _BY_EVALUATION.get(evaluation)


def is_supported(evaluation: str) -> bool:
    return evaluation in _BY_EVALUATION


def explain_objective(evaluation: str) -> dict[str, object] | None:
    definition = _BY_EVALUATION.get(evaluation)
    return definition.to_public_dict() if definition else None
