"""WorkGraph Intelligence integration (Phase 29).

Contributes WorkGraph outcomes to the Intelligence Network as aggregate-only buckets — never raw
requirement text, source, diffs, logs, paths, repo names, names, emails, or secrets. Also builds
WorkGraph advisories and policy/playbook packs from the aggregated buckets.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

CONTRIBUTION_FIELDS: tuple[str, ...] = (
    "requirement_category_bucket",
    "node_type_bucket",
    "risk_domain_bucket",
    "agent_category_bucket",
    "routing_decision_bucket",
    "monitor_decision_bucket",
    "verification_status_bucket",
    "retry_bucket",
    "integration_status_bucket",
    "release_gate_bucket",
    "playbook_status_bucket",
    "cost_bucket",
    "review_burden_bucket",
    "incident_feedback_bucket",
)

_ALLOWED_STRING_VALUES: frozenset[str] = frozenset({
    "none", "unknown", "low", "medium", "high", "critical",
    "graph_complete", "graph_verified", "graph_partially_verified", "graph_approval_required",
    "graph_integration_failed", "graph_release_blocked", "graph_failed",
    "integration_passed", "integration_partial", "integration_failed",
    "release_allowed", "release_requires_approval", "release_hold", "release_blocked",
    "playbook_verified", "playbook_rejected", "playbook_draft",
})


def workgraph_contribution_buckets(repo_root: Path) -> dict[str, object]:
    """Aggregate stored WorkGraph artifacts into public-safe bucket tallies."""
    from codetrials.workgraph.store import load_latest

    def _load(name: str) -> dict[str, object]:
        raw = load_latest(repo_root, name)
        return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}

    workgraph = _load("workgraph.json")
    simulation = _load("simulation.json")
    verification = _load("node-verification.json")
    integration = _load("integration-verification.json")
    release_gate = _load("release-gate.json")
    cost = _load("workgraph-cost.json")
    incident = _load("incident-feedback.json")

    node_type_counts: dict[str, int] = {}
    for node in cast("list[dict[str, object]]", workgraph.get("nodes", [])):
        node_type = str(node.get("node_type", "unknown"))
        node_type_counts[node_type] = node_type_counts.get(node_type, 0) + 1

    verification_counts: dict[str, int] = {}
    for node in cast("list[dict[str, object]]", verification.get("node_verifications", [])):
        status = str(node.get("status", "node_ready"))
        verification_counts[status] = verification_counts.get(status, 0) + 1

    return {
        "node_type_bucket": node_type_counts,
        "verification_status_bucket": verification_counts,
        "risk_domain_bucket": str(simulation.get("estimated_risk_bucket", "unknown")),
        "integration_status_bucket": str(integration.get("integration_status", "unknown")),
        "release_gate_bucket": str(release_gate.get("decision", "unknown")),
        "cost_bucket": str(cost.get("actual_graph_cost_bucket", "unknown")),
        "review_burden_bucket": str(simulation.get("estimated_review_burden_bucket", "unknown")),
        "incident_feedback_bucket": str(incident.get("risk_increase_bucket", "none")),
    }


def contribution_is_aggregate_only(buckets: dict[str, object]) -> bool:
    """True iff every leaf is an allowed bucket string or a non-negative integer count."""
    for value in buckets.values():
        if isinstance(value, dict):
            for count in cast("dict[str, object]", value).values():
                if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                    return False
        elif isinstance(value, str):
            if value not in _ALLOWED_STRING_VALUES:
                return False
        else:
            return False
    return True


def build_workgraph_advisories(buckets: dict[str, object]) -> list[dict[str, object]]:
    advisories: list[dict[str, object]] = []
    if str(buckets.get("release_gate_bucket")) in {"release_blocked", "release_requires_approval"}:
        advisories.append({
            "advisory_id": "workgraph-release-risk",
            "category": "orchestration",
            "severity": "high",
            "summary": "WorkGraphs in this class are frequently release-gated; require release "
                       "assurance and human approval before broadening autonomy.",
        })
    if str(buckets.get("integration_status_bucket")) == "integration_failed":
        advisories.append({
            "advisory_id": "workgraph-integration-conflicts",
            "category": "orchestration",
            "severity": "medium",
            "summary": "Integration conflicts recur; add conflict detection and sequence "
                       "conflict-prone nodes.",
        })
    if str(buckets.get("cost_bucket")) == "high":
        advisories.append({
            "advisory_id": "workgraph-high-cost",
            "category": "finops",
            "severity": "medium",
            "summary": "WorkGraph cost is high; add budget approval gates.",
        })
    return advisories


def workgraph_policy_pack(name: str = "workgraph-orchestration") -> dict[str, object]:
    return {
        "pack_id": f"ctpack_workgraph_{name}",
        "type": "workgraph",
        "name": name,
        "rules": [
            {"when": "risk_domain_bucket in (high, critical)",
             "decision": "graph_approval_required"},
            {"when": "release_gate_bucket=release_blocked", "decision": "graph_release_blocked"},
            {"when": "integration_status_bucket=integration_failed",
             "decision": "graph_integration_failed"},
            {"when": "cost_bucket=high", "decision": "require_budget_approval"},
        ],
        "note": "Aggregate-derived WorkGraph policy pack; buckets and decisions only.",
    }
