"""Source-free control choke-point finder (Phase 8).

Finds controls that, if applied, would reduce the greatest number of risky exposure paths. Output is
source-free: choke-point categories ranked by bucketed impact (never fake precision) and reason
codes. Recommendations are non-executing — they never grant, revoke, or block anything.
"""

from __future__ import annotations

from typing import cast

from codetrials.exposure.common import find_forbidden_keys, hash_obj
from codetrials.exposure.reasons import CHOKEPOINT_CATEGORIES, risk_rank

SCHEMA_VERSION = "1.0"

# Which node/edge categories in a path a choke point would neutralize.
_CHOKEPOINT_TRIGGERS: dict[str, tuple[str, ...]] = {
    "require_human_approval": ("agent_identity", "authorization_envelope", "delegation"),
    "reduce_github_scope": ("github_scope",),
    "reduce_ci_scope": ("ci_scope",),
    "block_mcp_tool": ("mcp_tool", "mcp_server"),
    "require_mcp_auth": ("mcp_tool", "mcp_server"),
    "expire_authorization": ("authorization_envelope",),
    "rotate_credential": ("credential_scope",),
    "enforce_gateway_policy": ("agentic_change", "gateway_decision"),
    "require_scanner_evidence": ("agentic_change",),
    "require_proof_before_merge": ("agentic_change", "proof"),
    "refresh_trust_evidence": ("trust_gap",),
    "enable_adr_detection": ("adr_incident",),
}


def _impact_bucket(covered: int, total: int) -> str:
    if total == 0 or covered == 0:
        return "none"
    ratio = covered / total
    if ratio >= 0.66:
        return "high"
    if ratio >= 0.33:
        return "medium"
    return "low"


def find_chokepoints(paths: object) -> dict[str, object]:
    """Find source-free control choke points ranked by bucketed impact over risky paths."""
    data = cast("dict[str, object]", paths) if isinstance(paths, dict) else {}
    risky_paths: list[dict[str, object]] = []
    for raw in cast("list[object]", data.get("paths", [])):
        if not isinstance(raw, dict):
            continue
        path = cast("dict[str, object]", raw)
        if (risk_rank(str(path.get("risk_bucket", "low"))) >= 2
                and str(path.get("status_bucket")) != "blocked"):
            risky_paths.append(path)
    total = len(risky_paths)

    chokepoints: list[dict[str, object]] = []
    for category in CHOKEPOINT_CATEGORIES:
        triggers = _CHOKEPOINT_TRIGGERS.get(category, ())
        covered = 0
        worst_reduced = "low"
        for path in risky_paths:
            categories = {
                str(c) for c in cast("list[object]", path.get("node_category_sequence", []))}
            if categories.intersection(triggers):
                covered += 1
                risk = str(path.get("risk_bucket", "low"))
                if risk_rank(risk) > risk_rank(worst_reduced):
                    worst_reduced = risk
        if covered:
            chokepoints.append({
                "choke_point_category": category,
                "covered_path_count_bucket": _count_bucket(covered),
                "impact_bucket": _impact_bucket(covered, total),
                "worst_risk_reduced_bucket": worst_reduced,
                "reason_codes": ["EXPOSURE_CHOKEPOINTS_READY"],
            })

    chokepoints.sort(
        key=lambda c: (
            -_impact_rank(str(c["impact_bucket"])),
            -risk_rank(str(c["worst_risk_reduced_bucket"])),
            str(c["choke_point_category"])))

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "exposure_graph_hash": str(data.get("exposure_graph_hash", "unknown")),
        "risky_path_count_bucket": _count_bucket(total),
        "chokepoint_count": len(chokepoints),
        "chokepoints": chokepoints,
        "top_choke_point_category": (
            str(chokepoints[0]["choke_point_category"]) if chokepoints else "none"),
        "state": "exposure_medium" if chokepoints else "exposure_low",
        "reason_code": "EXPOSURE_CHOKEPOINTS_READY",
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return result


def _count_bucket(count: int) -> str:
    if count == 0:
        return "none"
    if count <= 2:
        return "few"
    if count <= 5:
        return "several"
    return "many"


_IMPACT_RANK = {"none": 0, "low": 1, "medium": 2, "high": 3}


def _impact_rank(bucket: str) -> int:
    return _IMPACT_RANK.get(bucket, 0)


def validate_chokepoints(chokepoints: object) -> dict[str, object]:
    if not isinstance(chokepoints, dict):
        return {"valid": False, "forbidden": [], "reason_code": "EXPOSURE_CHOKEPOINTS_READY"}
    data = cast("dict[str, object]", chokepoints)
    forbidden = find_forbidden_keys(data)
    structural = isinstance(data.get("chokepoints"), list)
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "EXPOSURE_PRIVACY_VIOLATION" if forbidden else "EXPOSURE_CHOKEPOINTS_READY"),
    }


def explain_chokepoints(chokepoints: object) -> str:
    if not isinstance(chokepoints, dict):
        return "Control choke points: unknown."
    data = cast("dict[str, object]", chokepoints)
    return (
        f"Control choke points: {data.get('chokepoint_count', 0)} control(s), top "
        f"{data.get('top_choke_point_category', 'none')} over "
        f"{data.get('risky_path_count_bucket', 'none')} risky path(s). "
        "Ranked by bucketed impact — recommends only, never executes a control."
    )
