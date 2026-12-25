"""Trust score engine (Phase 12).

Produces a bucketed AI-agent trust score across governance dimensions — buckets and confidence,
never fake numeric precision. Missing critical controls lower the score; stale evidence lowers
confidence.
"""

from __future__ import annotations

from typing import cast

from codetrials.trust.common import hash_obj, make_id

SCHEMA_VERSION = "1.0"

SCORE_DIMENSIONS: tuple[str, ...] = (
    "inventory_coverage",
    "policy_coverage",
    "gateway_enforcement_coverage",
    "adr_monitoring_coverage",
    "redteam_validation_coverage",
    "skillchain_governance_coverage",
    "workgraph_oversight_coverage",
    "credential_governance",
    "dataflow_governance",
    "human_oversight",
    "audit_integrity",
    "evidence_freshness",
    "incident_response_readiness",
    "framework_mapping_coverage",
    "questionnaire_readiness",
)

# Score dimension -> the control(s) that back it.
_DIMENSION_CONTROLS: dict[str, tuple[str, ...]] = {
    "policy_coverage": ("policy_exception_control", "approved_agent_control"),
    "gateway_enforcement_coverage": ("gateway_enforcement_control",),
    "adr_monitoring_coverage": ("adr_monitoring_control",),
    "redteam_validation_coverage": ("redteam_validation_control",),
    "skillchain_governance_coverage": (
        "skillchain_signature_control", "skillchain_revocation_control"),
    "workgraph_oversight_coverage": ("workgraph_oversight_control",),
    "credential_governance": ("credential_scope_control", "credential_revocation_control"),
    "dataflow_governance": ("dataflow_control",),
    "human_oversight": ("human_approval_control",),
    "audit_integrity": ("audit_log_integrity_control",),
    "incident_response_readiness": ("incident_response_control",),
    "questionnaire_readiness": ("proof_verification_control", "agent_inventory_control"),
}

_STATUS_BUCKET = {"satisfied": "high", "stale": "medium", "partial": "low",
                  "missing": "low", "unknown": "unknown"}
_BUCKET_RANK = {"unknown": 0, "low": 1, "medium": 2, "high": 3}
# Dimensions whose absence is critical (missing => overall cannot be high).
_CRITICAL = frozenset({
    "gateway_enforcement_coverage", "credential_governance", "dataflow_governance",
    "adr_monitoring_coverage"})


def _control_status(evaluation: dict[str, object]) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in cast("list[object]", evaluation.get("results", []) or []):
        if isinstance(raw, dict):
            result = cast("dict[str, object]", raw)
            out[str(result.get("control_id"))] = str(result.get("status"))
    return out


def _dimension_bucket(controls: tuple[str, ...], statuses: dict[str, str]) -> str:
    if not controls:
        return "unknown"
    buckets = [_STATUS_BUCKET.get(statuses.get(c, "unknown"), "unknown") for c in controls]
    known = [b for b in buckets if b != "unknown"]
    if not known:
        return "unknown"
    return min(known, key=lambda b: _BUCKET_RANK[b])


def score_trust(
    evaluation: dict[str, object],
    *,
    inventory_coverage: dict[str, object] | None = None,
    freshness: dict[str, object] | None = None,
    framework_map: dict[str, object] | None = None,
) -> dict[str, object]:
    """Score trust posture across dimensions from control evaluation and supporting artifacts."""
    statuses = _control_status(evaluation)
    dims: dict[str, dict[str, object]] = {}
    for dimension in SCORE_DIMENSIONS:
        if dimension == "inventory_coverage":
            bucket = str((inventory_coverage or {}).get("overall_bucket", "unknown"))
        elif dimension == "evidence_freshness":
            overall = str((freshness or {}).get("overall_bucket", "unknown"))
            bucket = {"fresh": "high", "current": "medium", "stale": "low"}.get(overall, "unknown")
        elif dimension == "framework_mapping_coverage":
            state = str((framework_map or {}).get("state", ""))
            bucket = "high" if state == "trust_framework_mapped" else (
                "low" if state == "trust_framework_gap" else "unknown")
        else:
            bucket = _dimension_bucket(_DIMENSION_CONTROLS.get(dimension, ()), statuses)
        dims[dimension] = {"bucket": bucket}

    known = [str(d["bucket"]) for d in dims.values() if d["bucket"] != "unknown"]
    unknown_count = sum(1 for d in dims.values() if d["bucket"] == "unknown")
    critical_missing = any(
        str(dims[c]["bucket"]) in ("low", "unknown") for c in _CRITICAL)
    if not known:
        overall = "unknown"
    else:
        avg = sum(_BUCKET_RANK[b] for b in known) / len(known)
        if avg >= 2.5 and not critical_missing:
            overall = "high"
        elif avg >= 1.5:
            overall = "medium"
        else:
            overall = "low"
    confidence = "low" if unknown_count >= 5 or str(
        (freshness or {}).get("overall_bucket")) == "stale" else (
        "high" if unknown_count == 0 else "medium")

    state = {"high": "trust_score_high", "medium": "trust_score_medium",
             "low": "trust_score_low", "unknown": "trust_score_unknown"}[overall]
    score: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "trust_score",
        "overall_bucket": overall,
        "confidence": confidence,
        "state": state,
        "dimensions": dims,
    }
    score["score_hash"] = hash_obj(dims)
    score["score_id"] = make_id("cttrustscore", score["score_hash"])
    return score


def explain_score(score: dict[str, object]) -> dict[str, object]:
    dims = cast("dict[str, dict[str, object]]", score.get("dimensions", {}) or {})
    return {
        "overall_bucket": score.get("overall_bucket"),
        "confidence": score.get("confidence"),
        "weak_dimensions": sorted(
            dim for dim, d in dims.items() if d.get("bucket") in ("low", "unknown")),
        "strong_dimensions": sorted(
            dim for dim, d in dims.items() if d.get("bucket") == "high"),
    }


def render_score_html(score: dict[str, object]) -> str:
    import html

    dims = cast("dict[str, dict[str, object]]", score.get("dimensions", {}) or {})
    rows = "".join(
        f"<tr><td>{html.escape(dim)}</td><td>{html.escape(str(d.get('bucket')))}</td></tr>"
        for dim, d in dims.items())
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials trust score</title></head><body>"
        "<h1>AI-agent trust score</h1>"
        f"<p>Overall: <strong>{html.escape(str(score.get('overall_bucket')))}</strong> "
        f"(confidence {html.escape(str(score.get('confidence')))}). Buckets only, not a numeric "
        "rating.</p>"
        "<table border='1' cellpadding='6'><tr><th>Dimension</th><th>Bucket</th></tr>"
        f"{rows}</table></body></html>\n")
