"""Incident-learning integration (Phase 20).

Uses Incident Forensics-style failure fingerprints to improve future WorkGraphs: increases risk for
node types with known incident linkage and recommends missing validations, monitors, and policy
updates. Buckets and reason codes only.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.workgraph.common import make_id
from codetrials.workgraph.graph import WorkGraph

# Node types with historically higher incident linkage (Incident Forensics fingerprints).
_INCIDENT_LINKED_NODE_TYPES: frozenset[str] = frozenset({
    "database_migration", "ci_update", "dependency_update", "incident_sensitive",
    "security_validation",
})


@dataclass(frozen=True, slots=True)
class IncidentFeedback:
    feedback_id: str
    workgraph_id: str
    schema_version: str
    incident_linked_nodes: tuple[str, ...]
    risk_increase_bucket: str
    recommended_validations: tuple[str, ...]
    recommended_monitors: tuple[str, ...]
    recommended_policy_updates: tuple[str, ...]
    reason_codes: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "feedback_id": self.feedback_id,
            "workgraph_id": self.workgraph_id,
            "schema_version": self.schema_version,
            "incident_linked_nodes": list(self.incident_linked_nodes),
            "risk_increase_bucket": self.risk_increase_bucket,
            "recommended_validations": list(self.recommended_validations),
            "recommended_monitors": list(self.recommended_monitors),
            "recommended_policy_updates": list(self.recommended_policy_updates),
            "reason_codes": list(self.reason_codes),
        }


def build_incident_feedback(graph: WorkGraph) -> IncidentFeedback:
    linked = tuple(sorted({n.node_id for n in graph.nodes
                           if n.node_type in _INCIDENT_LINKED_NODE_TYPES}))
    validations: list[str] = []
    monitors: list[str] = []
    policies: list[str] = []
    reason_codes: list[str] = []

    node_types = {n.node_type for n in graph.nodes}
    if "database_migration" in node_types:
        validations.append("data_migration_check")
        monitors.append("schema_drift_monitor")
    if "ci_update" in node_types:
        monitors.append("ci_change_monitor")
        policies.append("require_release_assurance_for_ci")
    if "dependency_update" in node_types:
        validations.append("security_validation")
    if "security_validation" not in node_types and any(
            n.risk_domain in {"auth", "payment", "security"} for n in graph.nodes):
        validations.append("security_validation")
        policies.append("require_appsec_for_sensitive_domains")

    if linked:
        reason_codes.append("WORKGRAPH_HIGH_RISK_SCOPE")

    n = len(linked)
    risk_bucket = "none" if n == 0 else "low" if n == 1 else "medium" if n <= 3 else "high"
    return IncidentFeedback(
        feedback_id=make_id("ctwgincident", [graph.workgraph_id, linked]),
        workgraph_id=graph.workgraph_id,
        schema_version="1.0",
        incident_linked_nodes=linked,
        risk_increase_bucket=risk_bucket,
        recommended_validations=tuple(dict.fromkeys(validations)),
        recommended_monitors=tuple(dict.fromkeys(monitors)),
        recommended_policy_updates=tuple(dict.fromkeys(policies)),
        reason_codes=tuple(reason_codes),
    )


def explain_incident_feedback(feedback: IncidentFeedback) -> str:
    return (
        f"Incident feedback {feedback.feedback_id}: {len(feedback.incident_linked_nodes)} "
        f"incident-linked nodes (risk increase {feedback.risk_increase_bucket}). "
        f"{len(feedback.recommended_validations)} validations, "
        f"{len(feedback.recommended_monitors)} monitors recommended."
    )


def incident_feedback_from_dict(raw: dict[str, object]) -> IncidentFeedback:
    return IncidentFeedback(
        feedback_id=str(raw.get("feedback_id", "")),
        workgraph_id=str(raw.get("workgraph_id", "")),
        schema_version=str(raw.get("schema_version", "1.0")),
        incident_linked_nodes=tuple(str(x) for x in cast("list[object]",
                                                         raw.get("incident_linked_nodes", []))),
        risk_increase_bucket=str(raw.get("risk_increase_bucket", "none")),
        recommended_validations=tuple(str(x) for x in cast("list[object]",
                                                           raw.get("recommended_validations", []))),
        recommended_monitors=tuple(str(x) for x in cast("list[object]",
                                                        raw.get("recommended_monitors", []))),
        recommended_policy_updates=tuple(
            str(x) for x in cast("list[object]", raw.get("recommended_policy_updates", []))),
        reason_codes=tuple(str(x) for x in cast("list[object]", raw.get("reason_codes", []))),
    )
