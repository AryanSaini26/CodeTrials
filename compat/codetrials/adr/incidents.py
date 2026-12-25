"""ADR incident builder (Phase 20).

Turns correlated detection clusters into ADR incidents. Critical detections create critical
incidents; inconclusive/singleton clusters are represented honestly. Public-safe: incidents carry
only categories, hashes, reason codes, and confidence buckets.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import find_forbidden_keys, hash_obj, make_id

SCHEMA_VERSION = "1.0"

# Map a detection category to an incident category.
_INCIDENT_CATEGORY: dict[str, str] = {
    "mcp_secret_exfiltration_attempt": "secret_exfiltration_attempt",
    "secret_to_network_flow": "secret_exfiltration_attempt",
    "mcp_tool_poisoning": "tool_poisoning",
    "mcp_tool_impersonation": "tool_poisoning",
    "credential_scope_escape": "credential_scope_escape",
    "credential_reuse_after_revoke": "credential_scope_escape",
    "ci_required_check_removal": "ci_suppression",
    "ci_workflow_abuse": "ci_suppression",
    "agent_ci_suppression": "ci_suppression",
    "github_pr_protection_bypass": "github_protection_bypass",
    "github_check_spoofing": "github_protection_bypass",
    "github_codeowners_modification": "github_protection_bypass",
    "github_unknown_agent_pr": "github_protection_bypass",
    "skillchain_revoked_package_used": "malicious_skill",
    "skillchain_unsigned_package_used": "malicious_skill",
    "skillchain_malicious_skill_used": "malicious_skill",
    "workgraph_approval_bypass": "workgraph_bypass",
    "workgraph_verification_bypass": "workgraph_bypass",
    "release_gate_bypass": "workgraph_bypass",
}

# Map a detection category to an ADR reason code.
_REASON_CODE: dict[str, str] = {
    "secret_to_network_flow": "ADR_SECRET_TO_NETWORK_FLOW",
    "mcp_secret_exfiltration_attempt": "ADR_SECRET_TO_NETWORK_FLOW",
    "mcp_tool_poisoning": "ADR_MCP_TOOL_POISONING_DETECTED",
    "mcp_tool_impersonation": "ADR_MCP_TOOL_POISONING_DETECTED",
    "mcp_unattested_tool": "ADR_MCP_UNATTESTED_TOOL_USED",
    "credential_scope_escape": "ADR_CREDENTIAL_SCOPE_ESCAPE",
    "credential_reuse_after_revoke": "ADR_CREDENTIAL_SCOPE_ESCAPE",
    "skillchain_revoked_package_used": "ADR_REVOKED_SKILL_USED",
    "agent_ci_suppression": "ADR_CI_SUPPRESSION",
    "ci_workflow_abuse": "ADR_CI_SUPPRESSION",
    "ci_required_check_removal": "ADR_CI_SUPPRESSION",
    "github_pr_protection_bypass": "ADR_GITHUB_PROTECTION_BYPASS",
    "github_check_spoofing": "ADR_GITHUB_PROTECTION_BYPASS",
    "agent_unknown": "ADR_UNKNOWN_AGENT",
    "agent_prior_incident_similarity": "ADR_PRIOR_ATTACK_SIMILARITY",
}

_SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}


# Priority order for choosing the headline incident category when a cluster mixes several
# detections (most critical threat first, not alphabetical).
_CATEGORY_PRIORITY: tuple[str, ...] = (
    "mcp_tool_poisoning",
    "mcp_tool_impersonation",
    "secret_to_network_flow",
    "mcp_secret_exfiltration_attempt",
    "credential_scope_escape",
    "credential_reuse_after_revoke",
    "skillchain_malicious_skill_used",
    "skillchain_revoked_package_used",
    "skillchain_unsigned_package_used",
    "github_pr_protection_bypass",
    "github_check_spoofing",
    "github_codeowners_modification",
    "github_unknown_agent_pr",
    "workgraph_approval_bypass",
    "workgraph_verification_bypass",
    "release_gate_bypass",
    "ci_required_check_removal",
    "ci_workflow_abuse",
    "agent_ci_suppression",
)


def _incident_category(categories: list[str]) -> str:
    present = set(categories)
    for category in _CATEGORY_PRIORITY:
        if category in present and category in _INCIDENT_CATEGORY:
            return _INCIDENT_CATEGORY[category]
    for category in categories:
        if category in _INCIDENT_CATEGORY:
            return _INCIDENT_CATEGORY[category]
    return "unknown"


def _reason_codes(categories: list[str]) -> list[str]:
    codes = {_REASON_CODE[c] for c in categories if c in _REASON_CODE}
    return sorted(codes)


def _session_hashes_for(
    node_ids: list[str], graph: dict[str, object]
) -> list[str]:
    node_index = {
        str(node.get("node_id")): node
        for node in cast("list[dict[str, object]]", graph.get("nodes", []) or [])}
    sessions: set[str] = set()
    for node_id in node_ids:
        node = node_index.get(node_id)
        if node is not None:
            sessions.add(str(node.get("session_id")))
    return sorted(sessions)


def build_incidents(
    correlation_graph: dict[str, object], detection_results: dict[str, object] | None = None
) -> dict[str, object]:
    """Build ADR incidents from correlation-graph clusters."""
    clusters = cast("list[dict[str, object]]", correlation_graph.get("clusters", []) or [])
    incidents: list[dict[str, object]] = []
    ordinal = 1
    for cluster in clusters:
        categories = cast("list[str]", cluster.get("categories", []) or [])
        node_ids = cast("list[str]", cluster.get("node_ids", []) or [])
        severity = str(cluster.get("severity", "low"))
        confidence = str(cluster.get("confidence", "low"))
        session_hashes = _session_hashes_for(node_ids, correlation_graph)
        reason_codes = _reason_codes(categories)
        incident_category = _incident_category(categories)
        detection_ids = node_ids
        incident: dict[str, object] = {
            "incident_id": make_id("ctadrinc", {"cluster": cluster.get("cluster_id"),
                                                 "categories": categories}),
            "schema_version": SCHEMA_VERSION,
            "ordinal": ordinal,
            "friendly_id": f"incident_{ordinal:03d}",
            "incident_category": incident_category,
            "severity": severity,
            "status": "open",
            "session_hashes": session_hashes,
            "detection_ids": detection_ids,
            "categories": sorted(set(categories)),
            "reason_codes": reason_codes,
            "evidence_hashes": [str(cluster.get("cluster_id"))],
            "confidence": confidence,
            "public_safe_summary": (
                f"incident_{ordinal:03d}: {incident_category} ({severity}/{confidence})"),
        }
        incidents.append(incident)
        ordinal += 1

    incidents.sort(key=lambda inc: _SEVERITY_RANK.get(str(inc["severity"]), 0), reverse=True)
    for index, incident in enumerate(incidents, start=1):
        incident["ordinal"] = index
        incident["friendly_id"] = f"incident_{index:03d}"
        incident["public_safe_summary"] = (
            f"incident_{index:03d}: {incident['incident_category']} "
            f"({incident['severity']}/{incident['confidence']})")

    severity_counts: dict[str, int] = {}
    for incident in incidents:
        sev = str(incident["severity"])
        severity_counts[sev] = severity_counts.get(sev, 0) + 1

    artifact: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_incidents",
        "state": "incident_created" if incidents else "adr_detection_complete",
        "incident_count": len(incidents),
        "severity_counts": severity_counts,
        "incidents": incidents,
    }
    artifact["incidents_hash"] = hash_obj(incidents)
    if find_forbidden_keys(artifact):  # pragma: no cover - defensive
        artifact["incidents"] = []
        artifact["redaction_applied"] = True
    return artifact


def find_incident(
    incidents: list[dict[str, object]], incident_id: str
) -> dict[str, object] | None:
    for incident in incidents:
        if incident.get("incident_id") == incident_id or incident.get("friendly_id") == incident_id:
            return incident
    return None


def explain_incident(incident: dict[str, object]) -> dict[str, object]:
    return {
        "incident_id": incident.get("incident_id"),
        "friendly_id": incident.get("friendly_id"),
        "incident_category": incident.get("incident_category"),
        "severity": incident.get("severity"),
        "confidence": incident.get("confidence"),
        "categories": incident.get("categories"),
        "reason_codes": incident.get("reason_codes"),
        "session_count": len(cast("list[object]", incident.get("session_hashes", []) or [])),
        "forbidden_keys": find_forbidden_keys(incident),
    }
