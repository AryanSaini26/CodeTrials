"""Source-free blast-radius simulator (Phase 7).

Simulates safe, deterministic, non-exploitative blast-radius scenarios over the exposure graph and
enumerated paths. No live system is touched and no exploit payload is generated. Output is
source-free: reachable-count/category buckets, control/evidence gaps, and a blast-radius bucket.
"""

from __future__ import annotations

from typing import cast

from codetrials.exposure.common import find_forbidden_keys, hash_obj
from codetrials.exposure.reasons import (
    BLAST_RADIUS_SCENARIOS,
    risk_rank,
    state_for_blast_radius,
    worst_bucket,
)

SCHEMA_VERSION = "1.0"

# Node categories a scenario "starts" from and which controls/evidence it stresses.
_SCENARIO_SEEDS: dict[str, tuple[str, ...]] = {
    "compromised-agent": ("agent_identity", "authorization_envelope"),
    "stale-authorization": ("authorization_envelope",),
    "poisoned-mcp-tool": ("mcp_tool", "mcp_server"),
    "overbroad-credential": ("credential_scope",),
    "github-write-abuse": ("github_scope",),
    "ci-write-abuse": ("ci_scope",),
    "missing-proof-before-merge": ("agentic_change",),
    "gateway-policy-gap": ("gateway_decision",),
    "trust-evidence-stale": ("trust_gap",),
    "adr-detection-missing": ("adr_incident",),
}

_SINK_CATEGORIES = ("mcp_tool", "credential_scope", "github_scope", "ci_scope", "agentic_change")
_PERMISSION_CATEGORIES = ("credential_scope", "github_scope", "ci_scope")
_CONTROL_CATEGORIES = ("gateway_decision", "policy")
_EVIDENCE_CATEGORIES = ("proof", "adr_incident", "trust_gap")


def _count_bucket(count: int) -> str:
    if count == 0:
        return "none"
    if count <= 2:
        return "few"
    if count <= 5:
        return "several"
    return "many"


def _index(graph: dict[str, object]) -> tuple[
        dict[str, dict[str, object]], dict[str, list[tuple[str, str]]]]:
    node_by_hash: dict[str, dict[str, object]] = {}
    for node in cast("list[object]", graph.get("nodes", [])):
        if isinstance(node, dict):
            n = cast("dict[str, object]", node)
            node_by_hash[str(n.get("node_hash"))] = n
    adjacency: dict[str, list[tuple[str, str]]] = {}
    for edge in cast("list[object]", graph.get("edges", [])):
        if isinstance(edge, dict):
            e = cast("dict[str, object]", edge)
            adjacency.setdefault(str(e.get("source_hash")), []).append((
                str(e.get("target_hash")), str(e.get("status_bucket", "unknown"))))
    return node_by_hash, adjacency


def _reachable(
    node_by_hash: dict[str, dict[str, object]],
    adjacency: dict[str, list[tuple[str, str]]],
    seeds: tuple[str, ...],
) -> tuple[set[str], int, int, int]:
    """Return reachable node hashes and blocked/unblocked/review-required path-edge counts."""
    start = [h for h, n in node_by_hash.items() if str(n.get("node_category")) in seeds]
    reachable: set[str] = set(start)
    blocked = unblocked = review = 0
    stack = list(start)
    while stack:
        current = stack.pop()
        for target, status in adjacency.get(current, []):
            if status == "blocked":
                blocked += 1
                continue  # a blocked edge stops propagation
            if status == "unblocked":
                unblocked += 1
            elif status == "review_required":
                review += 1
            if target not in reachable:
                reachable.add(target)
                stack.append(target)
    return reachable, blocked, unblocked, review


def simulate(
    scenario: str, graph: object, *, paths: object = None,
) -> dict[str, object]:
    """Run a safe, deterministic blast-radius simulation for a scenario."""
    if scenario not in BLAST_RADIUS_SCENARIOS:
        return _invalid(scenario)
    data = cast("dict[str, object]", graph) if isinstance(graph, dict) else {}
    node_by_hash, adjacency = _index(data)
    if not node_by_hash:
        return _insufficient(scenario)

    seeds = _SCENARIO_SEEDS.get(scenario, ("agent_identity",))
    reachable, blocked, unblocked, review = _reachable(node_by_hash, adjacency, seeds)

    reachable_nodes = [node_by_hash[h] for h in reachable if h in node_by_hash]
    reachable_categories = sorted({str(n.get("node_category")) for n in reachable_nodes})
    tool_categories = [c for c in reachable_categories if c in ("mcp_tool", "mcp_server")]
    permission_categories = [c for c in reachable_categories if c in _PERMISSION_CATEGORIES]
    change_categories = [c for c in reachable_categories if c == "agentic_change"]

    present_controls = {
        str(n.get("node_category")) for n in node_by_hash.values()
        if str(n.get("node_category")) in _CONTROL_CATEGORIES}
    present_evidence = {
        str(n.get("node_category")) for n in node_by_hash.values()
        if str(n.get("node_category")) in _EVIDENCE_CATEGORIES}
    missing_controls = sorted(set(_CONTROL_CATEGORIES) - present_controls)
    missing_evidence = sorted(set(_EVIDENCE_CATEGORIES) - present_evidence)

    reachable_risk = worst_bucket(
        tuple(str(n.get("risk_bucket", "unknown")) for n in reachable_nodes), default="low")
    blast = _blast_radius(
        len(reachable), unblocked, len(missing_controls), len(missing_evidence), reachable_risk)

    reason_codes = ["EXPOSURE_BLAST_RADIUS_READY"]
    if blast == "critical":
        reason_codes.append("EXPOSURE_BLAST_RADIUS_CRITICAL")

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "scenario": scenario,
        "exposure_graph_hash": str(data.get("exposure_graph_hash", "unknown")),
        "reachable_node_count_bucket": _count_bucket(len(reachable)),
        "reachable_tool_categories": tool_categories,
        "reachable_permission_categories": permission_categories,
        "reachable_change_categories": change_categories,
        "blocked_path_count_bucket": _count_bucket(blocked),
        "unblocked_path_count_bucket": _count_bucket(unblocked),
        "review_required_path_count_bucket": _count_bucket(review),
        "missing_control_categories": missing_controls,
        "missing_evidence_categories": missing_evidence,
        "blast_radius_bucket": blast,
        "reason_codes": reason_codes,
        "state": state_for_blast_radius(blast),
        "reason_code": (
            "EXPOSURE_BLAST_RADIUS_CRITICAL" if blast == "critical"
            else "EXPOSURE_BLAST_RADIUS_READY"),
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return result


def _blast_radius(
    reachable: int, unblocked: int, missing_controls: int, missing_evidence: int, risk: str,
) -> str:
    score = 0
    if reachable >= 8:
        score += 2
    elif reachable >= 4:
        score += 1
    if unblocked >= 3:
        score += 2
    elif unblocked >= 1:
        score += 1
    score += missing_controls
    if missing_evidence >= 2:
        score += 1
    score += max(0, risk_rank(risk) - 1)
    if score >= 6:
        return "critical"
    if score >= 4:
        return "high"
    if score >= 2:
        return "medium"
    if score >= 1:
        return "low"
    return "none"


def _invalid(scenario: str) -> dict[str, object]:
    return {
        "schema_version": SCHEMA_VERSION, "scenario": scenario,
        "blast_radius_bucket": "unknown", "reason_codes": ["EXPOSURE_POLICY_SIMULATION_INVALID"],
        "state": "exposure_unknown", "reason_code": "EXPOSURE_POLICY_SIMULATION_INVALID",
        "artifact_hash": hash_obj({"scenario": scenario, "invalid": True}),
    }


def _insufficient(scenario: str) -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION, "scenario": scenario,
        "reachable_node_count_bucket": "none", "blast_radius_bucket": "unknown",
        "missing_control_categories": sorted(_CONTROL_CATEGORIES),
        "missing_evidence_categories": sorted(_EVIDENCE_CATEGORIES),
        "reason_codes": ["EXPOSURE_PATHS_INSUFFICIENT_EVIDENCE"],
        "state": "exposure_insufficient_evidence",
        "reason_code": "EXPOSURE_PATHS_INSUFFICIENT_EVIDENCE",
    }
    result["artifact_hash"] = hash_obj(result)
    return result


def validate_simulation(simulation: object) -> dict[str, object]:
    if not isinstance(simulation, dict):
        return {"valid": False, "forbidden": [],
                "reason_code": "EXPOSURE_POLICY_SIMULATION_INVALID"}
    data = cast("dict[str, object]", simulation)
    forbidden = find_forbidden_keys(data)
    structural = "blast_radius_bucket" in data and "scenario" in data
    ok = structural and not forbidden
    return {
        "valid": ok,
        "forbidden": forbidden,
        "reason_code": (
            "EXPOSURE_PRIVACY_VIOLATION" if forbidden else (
                "EXPOSURE_BLAST_RADIUS_READY" if ok else "EXPOSURE_POLICY_SIMULATION_INVALID")),
    }


def explain_simulation(simulation: object) -> str:
    if not isinstance(simulation, dict):
        return "Blast-radius simulation: unknown."
    data = cast("dict[str, object]", simulation)
    return (
        f"Blast-radius simulation [{data.get('scenario', 'unknown')}]: radius "
        f"{data.get('blast_radius_bucket', 'unknown')}, reachable "
        f"{data.get('reachable_node_count_bucket', 'none')}, missing controls "
        f"{len(cast('list[object]', data.get('missing_control_categories', [])))}. "
        "Safe, deterministic, non-exploitative — buckets and categories only, no live systems."
    )
