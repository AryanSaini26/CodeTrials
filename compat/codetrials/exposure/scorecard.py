"""Source-free exposure scorecard (Phase 10).

Summarizes exposure across 11 dimensions as low/medium/high/critical/unknown buckets — never fake
exact scores. Coverage dimensions (gateway control, ADR detection, trust evidence, proof, policy)
report how well controls/evidence cover the graph. Missing evidence is explicit.
"""

from __future__ import annotations

from typing import cast

from codetrials.exposure.common import find_forbidden_keys, hash_obj
from codetrials.exposure.reasons import SCORECARD_DIMENSIONS, risk_rank, worst_bucket

SCHEMA_VERSION = "1.0"

# exposure dimension -> node categories whose risk drives it.
_EXPOSURE_DIMENSIONS: dict[str, tuple[str, ...]] = {
    "agent_exposure": ("agent_identity",),
    "identity_exposure": ("authorization_envelope",),
    "delegation_exposure": ("delegation",),
    "mcp_tool_exposure": ("mcp_tool", "mcp_server"),
    "github_ci_exposure": ("github_scope", "ci_scope"),
    "change_exposure": ("agentic_change",),
}

# coverage dimension -> the control/evidence node category that provides coverage.
_COVERAGE_DIMENSIONS: dict[str, str] = {
    "gateway_control_coverage": "gateway_decision",
    "adr_detection_coverage": "adr_incident",
    "trust_evidence_coverage": "trust_gap",
    "proof_coverage": "proof",
    "policy_coverage": "policy",
}


def _index_categories(graph: dict[str, object]) -> dict[str, list[str]]:
    by_category: dict[str, list[str]] = {}
    for node in cast("list[object]", graph.get("nodes", [])):
        if isinstance(node, dict):
            n = cast("dict[str, object]", node)
            by_category.setdefault(str(n.get("node_category")), []).append(
                str(n.get("risk_bucket", "unknown")))
    return by_category


def _coverage_bucket(present: bool, exposure_present: bool) -> str:
    if not exposure_present:
        return "unknown"
    return "high" if present else "none"


def build_scorecard(
    graph: object, *, paths: object = None, blast_radius: object = None,
) -> dict[str, object]:
    """Build a source-free exposure scorecard from the graph and prior analyses."""
    graph_data = cast("dict[str, object]", graph) if isinstance(graph, dict) else {}
    by_category = _index_categories(graph_data)
    if not by_category:
        return _insufficient()

    dimensions: dict[str, str] = {}
    missing_evidence: list[str] = []

    for dimension, categories in _EXPOSURE_DIMENSIONS.items():
        risks: list[str] = []
        for cat in categories:
            risks.extend(by_category.get(cat, []))
        dimensions[dimension] = (
            worst_bucket(tuple(risks), default="unknown") if risks else "unknown")

    has_exposure = any(cat in by_category for cat in (
        "agentic_change", "mcp_tool", "github_scope", "ci_scope"))
    for dimension, coverage_cat in _COVERAGE_DIMENSIONS.items():
        present = coverage_cat in by_category
        dimensions[dimension] = _coverage_bucket(present, has_exposure)
        if not present and has_exposure:
            missing_evidence.append(coverage_cat)

    # Overall exposure = worst exposure dimension, tempered by coverage.
    exposure_values = tuple(dimensions[d] for d in _EXPOSURE_DIMENSIONS)
    overall = worst_bucket(exposure_values, default="low")
    coverage_none = sum(1 for d in _COVERAGE_DIMENSIONS if dimensions[d] == "none")
    if coverage_none >= 3 and risk_rank(overall) >= 2:
        overall = worst_bucket((overall, "high"), default=overall)

    # Optional blast-radius escalation.
    if isinstance(blast_radius, dict):
        br = str(cast("dict[str, object]", blast_radius).get("blast_radius_bucket", "unknown"))
        if br == "critical":
            overall = "critical"

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "exposure_graph_hash": str(graph_data.get("exposure_graph_hash", "unknown")),
        "dimensions": dict(sorted(dimensions.items())),
        "overall_exposure_bucket": overall,
        "missing_evidence_categories": sorted(missing_evidence),
        "limitations": [
            "scorecard_uses_low_medium_high_critical_unknown_buckets_not_exact_scores",
            "scorecard_reflects_recorded_source_free_evidence_not_global_runtime_safety",
        ],
        "state": f"exposure_{_state_suffix(overall)}",
        "reason_code": "EXPOSURE_SCORECARD_READY",
    }
    if paths is not None and isinstance(paths, dict):
        result["worst_path_risk_bucket"] = str(
            cast("dict[str, object]", paths).get("worst_path_risk_bucket", "unknown"))
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return result


def _state_suffix(bucket: str) -> str:
    return bucket if bucket in ("low", "medium", "high", "critical") else "unknown"


def _insufficient() -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "dimensions": {d: "unknown" for d in SCORECARD_DIMENSIONS},
        "overall_exposure_bucket": "unknown",
        "missing_evidence_categories": [],
        "state": "exposure_insufficient_evidence",
        "reason_code": "EXPOSURE_GRAPH_SOURCE_MISSING",
    }
    result["artifact_hash"] = hash_obj(result)
    return result


def validate_scorecard(scorecard: object) -> dict[str, object]:
    if not isinstance(scorecard, dict):
        return {"valid": False, "forbidden": [], "reason_code": "EXPOSURE_SCORECARD_READY"}
    data = cast("dict[str, object]", scorecard)
    forbidden = find_forbidden_keys(data)
    structural = isinstance(data.get("dimensions"), dict)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "EXPOSURE_PRIVACY_VIOLATION" if forbidden else "EXPOSURE_SCORECARD_READY"),
    }


def explain_scorecard(scorecard: object) -> str:
    if not isinstance(scorecard, dict):
        return "Exposure scorecard: unknown."
    data = cast("dict[str, object]", scorecard)
    missing = len(cast("list[object]", data.get("missing_evidence_categories", [])))
    return (
        f"Exposure scorecard: overall {data.get('overall_exposure_bucket', 'unknown')}, "
        f"{missing} missing evidence categor(ies). "
        "Low/medium/high/critical/unknown buckets only — no exact scores or private data."
    )
