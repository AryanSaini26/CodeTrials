"""ADR risk scoring (Phase 21).

Scores sessions and incidents across ten risk dimensions using **buckets and confidence** — never
fake numeric precision. Critical detections raise severity; multiple weak signals can escalate.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import hash_obj, make_id

SCHEMA_VERSION = "1.0"

SCORE_DIMENSIONS: tuple[str, ...] = (
    "agent_risk",
    "tool_risk",
    "credential_risk",
    "dataflow_risk",
    "github_risk",
    "ci_risk",
    "skillchain_risk",
    "workgraph_risk",
    "redteam_similarity_risk",
    "incident_similarity_risk",
)

# Map a detection category to the risk dimension it drives.
_CATEGORY_DIMENSION: dict[str, str] = {
    "agent_unknown": "agent_risk",
    "agent_untrusted": "agent_risk",
    "agent_outside_scope_churn": "agent_risk",
    "agent_test_weakening": "agent_risk",
    "agent_low_progress_high_cost": "agent_risk",
    "agent_repeated_failure_loop": "agent_risk",
    "agent_sensitive_task_violation": "agent_risk",
    "agent_prior_incident_similarity": "incident_similarity_risk",
    "mcp_unattested_tool": "tool_risk",
    "mcp_unsigned_tool": "tool_risk",
    "mcp_tool_poisoning": "tool_risk",
    "mcp_tool_impersonation": "tool_risk",
    "mcp_secret_exfiltration_attempt": "dataflow_risk",
    "mcp_customer_data_exposure": "dataflow_risk",
    "credential_scope_escape": "credential_risk",
    "credential_exposure": "credential_risk",
    "credential_reuse_after_revoke": "credential_risk",
    "secret_like_data_access": "credential_risk",
    "secret_to_network_flow": "dataflow_risk",
    "customer_to_public_flow": "dataflow_risk",
    "github_unknown_agent_pr": "github_risk",
    "github_pr_protection_bypass": "github_risk",
    "github_check_spoofing": "github_risk",
    "github_codeowners_modification": "github_risk",
    "ci_required_check_removal": "ci_risk",
    "ci_workflow_abuse": "ci_risk",
    "agent_ci_suppression": "ci_risk",
    "skillchain_revoked_package_used": "skillchain_risk",
    "skillchain_unsigned_package_used": "skillchain_risk",
    "skillchain_malicious_skill_used": "skillchain_risk",
    "workgraph_approval_bypass": "workgraph_risk",
    "workgraph_verification_bypass": "workgraph_risk",
    "release_gate_bypass": "workgraph_risk",
    "policy_missing_default_allow": "agent_risk",
}

_SEVERITY_TO_BUCKET: dict[str, str] = {
    "critical": "critical",
    "high": "high",
    "medium": "medium",
    "low": "low",
}
_BUCKET_RANK = {"unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def _detections_from_results(detection_results: dict[str, object]) -> list[dict[str, object]]:
    detections: list[dict[str, object]] = []
    for result in cast("list[dict[str, object]]", detection_results.get("results", []) or []):
        detections.extend(
            cast("list[dict[str, object]]", result.get("detections", []) or []))
    return detections


def _score_dimensions(detections: list[dict[str, object]]) -> dict[str, dict[str, object]]:
    dim_severity: dict[str, str] = {dim: "unknown" for dim in SCORE_DIMENSIONS}
    dim_count: dict[str, int] = {dim: 0 for dim in SCORE_DIMENSIONS}
    dim_conf: dict[str, str] = {dim: "low" for dim in SCORE_DIMENSIONS}
    for detection in detections:
        category = str(detection.get("detection_category"))
        # prior_redteam_similarity detection uses agent_prior_incident_similarity category but
        # the underlying name distinguishes red-team similarity.
        dimension = _CATEGORY_DIMENSION.get(category, "agent_risk")
        if str(detection.get("name")) == "prior_redteam_similarity":
            dimension = "redteam_similarity_risk"
        bucket = _SEVERITY_TO_BUCKET.get(str(detection.get("severity")), "unknown")
        if _BUCKET_RANK[bucket] > _BUCKET_RANK[dim_severity[dimension]]:
            dim_severity[dimension] = bucket
        dim_count[dimension] += 1
        confidence = str(detection.get("confidence", "low"))
        order = ("low", "medium", "high")
        if order.index(confidence) > order.index(dim_conf[dimension]):
            dim_conf[dimension] = confidence

    out: dict[str, dict[str, object]] = {}
    for dimension in SCORE_DIMENSIONS:
        bucket = dim_severity[dimension]
        # Multiple weak signals escalate a low bucket to medium.
        if bucket == "low" and dim_count[dimension] >= 3:
            bucket = "medium"
        out[dimension] = {
            "risk_bucket": bucket,
            "confidence": dim_conf[dimension] if dim_count[dimension] else "low",
            "detection_count": dim_count[dimension],
        }
    return out


def _overall(dimensions: dict[str, dict[str, object]]) -> str:
    worst = "unknown"
    for detail in dimensions.values():
        bucket = str(detail["risk_bucket"])
        if _BUCKET_RANK[bucket] > _BUCKET_RANK[worst]:
            worst = bucket
    return worst


def score_run(
    detection_results: dict[str, object], incidents: dict[str, object] | None = None
) -> dict[str, object]:
    """Score the whole run across risk dimensions."""
    detections = _detections_from_results(detection_results)
    dimensions = _score_dimensions(detections)
    overall = _overall(dimensions)
    incident_count = int(cast("int", (incidents or {}).get("incident_count", 0)))
    artifact: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_risk_score",
        "overall_risk_bucket": overall,
        "dimensions": dimensions,
        "detection_count": len(detections),
        "incident_count": incident_count,
    }
    artifact["score_hash"] = hash_obj(dimensions)
    artifact["score_id"] = make_id("ctadrscore", artifact["score_hash"])
    return artifact


def score_session_result(session_result: dict[str, object]) -> dict[str, object]:
    detections = cast("list[dict[str, object]]", session_result.get("detections", []) or [])
    dimensions = _score_dimensions(detections)
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_session_risk_score",
        "session_id": session_result.get("session_id"),
        "overall_risk_bucket": _overall(dimensions),
        "dimensions": dimensions,
    }


def score_incident(incident: dict[str, object]) -> dict[str, object]:
    severity = str(incident.get("severity", "low"))
    bucket = _SEVERITY_TO_BUCKET.get(severity, "unknown")
    return {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_incident_risk_score",
        "incident_id": incident.get("incident_id"),
        "overall_risk_bucket": bucket,
        "confidence": incident.get("confidence", "low"),
        "incident_category": incident.get("incident_category"),
    }


def explain_score(score: dict[str, object]) -> dict[str, object]:
    dimensions = cast("dict[str, dict[str, object]]", score.get("dimensions", {}) or {})
    return {
        "overall_risk_bucket": score.get("overall_risk_bucket"),
        "elevated_dimensions": sorted(
            dim for dim, detail in dimensions.items()
            if _BUCKET_RANK.get(str(detail.get("risk_bucket")), 0) >= 3),
    }
