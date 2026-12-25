"""Source-free counterfactual policy simulator (Phase 9).

Simulates the effect of a policy change on the exposure graph *before* it is applied — never applies
a live policy. It re-labels graph edges the policy would gate/block, re-runs blast-radius, and
reports before/after blast-radius buckets. Source-free: policy-change categories and buckets only.
"""

from __future__ import annotations

from typing import cast

import yaml

from codetrials.exposure.common import find_forbidden_keys, hash_obj
from codetrials.exposure.reasons import POLICY_CHANGES, risk_rank
from codetrials.exposure.simulate import simulate

SCHEMA_VERSION = "1.0"

# Which node categories a policy change gates (edges into them become review_required/blocked).
_POLICY_GATES: dict[str, tuple[str, ...]] = {
    "require_approval_for_mcp_network_tools": ("mcp_tool", "mcp_server"),
    "block_tools_without_auth": ("mcp_tool",),
    "require_valid_identity_envelope": ("authorization_envelope", "credential_scope"),
    "reduce_ci_write_scope": ("ci_scope",),
    "require_proof_before_pr_success": ("agentic_change",),
    "require_scanner_evidence": ("agentic_change",),
    "expire_stale_authorizations": ("authorization_envelope",),
    "rotate_overbroad_credentials": ("credential_scope",),
}

# A "block_" policy blocks; the rest gate (review_required).
_BLOCKING_POLICIES = frozenset({"block_tools_without_auth"})


def default_template() -> str:
    """Return a source-free policy-simulation template YAML."""
    return (
        "# CodeTrials exposure counterfactual policy simulation\n"
        f'version: "{SCHEMA_VERSION}"\n'
        "scenario: compromised-agent\n"
        "policy_changes:\n"
        "  - require_approval_for_mcp_network_tools\n"
        "  - block_tools_without_auth\n"
    )


def validate_policy(text: str) -> tuple[bool, list[str]]:
    errors: list[str] = []
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError as error:
        return False, [f"invalid yaml: {error}"]
    if not isinstance(raw, dict):
        return False, ["policy is not a mapping"]
    data = cast("dict[str, object]", raw)
    if str(data.get("version")) != SCHEMA_VERSION:
        errors.append(f"version must be {SCHEMA_VERSION}")
    changes = data.get("policy_changes")
    if not isinstance(changes, list) or not changes:
        errors.append("policy_changes must be a non-empty list")
    else:
        for change in cast("list[object]", changes):
            if str(change) not in POLICY_CHANGES:
                errors.append(f"unknown policy_change: {change}")
    return (not errors), errors


def parse_policy(text: str) -> dict[str, object]:
    try:
        raw = yaml.safe_load(text)
    except yaml.YAMLError:
        return {"scenario": "compromised-agent", "policy_changes": []}
    data = cast("dict[str, object]", raw) if isinstance(raw, dict) else {}
    changes = data.get("policy_changes")
    change_list = (
        [str(c) for c in cast("list[object]", changes) if str(c) in POLICY_CHANGES]
        if isinstance(changes, list) else [])
    return {
        "scenario": str(data.get("scenario", "compromised-agent")),
        "policy_changes": change_list,
    }


def _apply_policy(graph: dict[str, object], policy_changes: list[str]) -> dict[str, object]:
    """Return a copy of the graph with edges into gated categories re-labeled."""
    gated_categories: set[str] = set()
    blocked_categories: set[str] = set()
    for change in policy_changes:
        targets = _POLICY_GATES.get(change, ())
        if change in _BLOCKING_POLICIES:
            blocked_categories.update(targets)
        else:
            gated_categories.update(targets)

    node_category: dict[str, str] = {}
    for node in cast("list[object]", graph.get("nodes", [])):
        if isinstance(node, dict):
            n = cast("dict[str, object]", node)
            node_category[str(n.get("node_hash"))] = str(n.get("node_category"))

    new_edges: list[dict[str, object]] = []
    for edge in cast("list[object]", graph.get("edges", [])):
        if not isinstance(edge, dict):
            continue
        e = dict(cast("dict[str, object]", edge))
        target_cat = node_category.get(str(e.get("target_hash")), "")
        if target_cat in blocked_categories:
            e["status_bucket"] = "blocked"
        elif target_cat in gated_categories and str(e.get("status_bucket")) in (
                "unblocked", "unknown"):
            e["status_bucket"] = "review_required"
        new_edges.append(e)
    return {**graph, "edges": new_edges}


def run_policy_simulation(policy: object, graph: object) -> dict[str, object]:
    """Run a counterfactual policy simulation, reporting before/after blast-radius buckets."""
    policy_data = cast("dict[str, object]", policy) if isinstance(policy, dict) else {}
    graph_data = cast("dict[str, object]", graph) if isinstance(graph, dict) else {}
    scenario = str(policy_data.get("scenario", "compromised-agent"))
    changes = [str(c) for c in cast("list[object]", policy_data.get("policy_changes", []))
               if str(c) in POLICY_CHANGES]
    if not changes:
        return _invalid()

    before = simulate(scenario, graph_data)
    after_graph = _apply_policy(graph_data, changes)
    after = simulate(scenario, after_graph)

    before_bucket = str(before.get("blast_radius_bucket", "unknown"))
    after_bucket = str(after.get("blast_radius_bucket", "unknown"))
    direction = _direction(before_bucket, after_bucket)

    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "scenario": scenario,
        "policy_changes": changes,
        "before_blast_radius_bucket": before_bucket,
        "after_blast_radius_bucket": after_bucket,
        "direction": direction,
        "reason_codes": ["EXPOSURE_POLICY_SIMULATION_READY"],
        "state": "exposure_medium",
        "reason_code": "EXPOSURE_POLICY_SIMULATION_READY",
    }
    result["artifact_hash"] = hash_obj(result)
    if find_forbidden_keys(result):
        result["reason_code"] = "EXPOSURE_PRIVACY_VIOLATION"
    return result


def _direction(before: str, after: str) -> str:
    b, a = risk_rank(before), risk_rank(after)
    if a < b:
        return "improved"
    if a > b:
        return "worsened"
    return "unchanged"


def _invalid() -> dict[str, object]:
    result: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "reason_codes": ["EXPOSURE_POLICY_SIMULATION_INVALID"],
        "state": "exposure_unknown",
        "reason_code": "EXPOSURE_POLICY_SIMULATION_INVALID",
    }
    result["artifact_hash"] = hash_obj(result)
    return result


def explain_policy_result(result: object) -> str:
    if not isinstance(result, dict):
        return "Policy simulation: unknown."
    data = cast("dict[str, object]", result)
    return (
        f"Policy simulation [{data.get('scenario', 'unknown')}]: blast radius "
        f"{data.get('before_blast_radius_bucket', 'unknown')} -> "
        f"{data.get('after_blast_radius_bucket', 'unknown')} ({data.get('direction', 'unknown')}). "
        "Counterfactual only — no live policy is applied. Buckets and categories only."
    )
