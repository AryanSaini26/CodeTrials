"""AgentOps Intelligence integration.

Contributes AgentOps outcomes to the Intelligence Network as *aggregate-only* buckets — never raw
task text, traces, prompts, diffs, logs, paths, repo names, or secrets. Every leaf value is a count
of a bucket. Also builds AgentOps advisories and policy packs from the aggregated buckets.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

CONTRIBUTION_FIELDS: tuple[str, ...] = (
    "task_category_bucket",
    "risk_domain_bucket",
    "agent_category_bucket",
    "routing_decision_bucket",
    "trust_level_bucket",
    "confidence_bucket",
    "monitor_signal_bucket",
    "intervention_bucket",
    "guardrail_profile_bucket",
    "cost_bucket",
    "latency_bucket",
    "outcome_bucket",
    "fallback_used_bucket",
    "human_handoff_bucket",
)


def _tally(values: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for value in values:
        if value:
            counts[value] = counts.get(value, 0) + 1
    return counts


def agentops_contribution_buckets(repo_root: Path) -> dict[str, dict[str, int]]:
    """Aggregate stored AgentOps records into public-safe bucket tallies."""
    from codetrials.agentops.store import list_records

    routing = [cast("dict[str, object]", r) for r in list_records(repo_root, "routing")]
    monitors = [cast("dict[str, object]", r) for r in list_records(repo_root, "monitors")]
    interventions = [cast("dict[str, object]", r) for r in list_records(repo_root, "interventions")]
    trust_models = [cast("dict[str, object]", r) for r in list_records(repo_root, "trust-models")]

    task_categories = [str(r.get("task_category")) for r in routing if r.get("task_category")]
    routing_decisions = [str(r.get("decision")) for r in routing if r.get("decision")]
    monitor_signals = [
        str(s)
        for m in monitors
        for s in cast("list[object]", m.get("signals", []))
    ]
    intervention_actions = [str(i.get("action")) for i in interventions if i.get("action")]
    fallback_used = ["fallback" if r.get("decision") == "route_to_fallback" else "no_fallback"
                     for r in routing]
    human_handoff = ["human" if r.get("decision") == "route_to_human" else "no_human"
                     for r in routing]

    trust_levels: list[str] = []
    confidences: list[str] = []
    for model in trust_models:
        for profile in cast("list[dict[str, object]]", model.get("agent_profiles", [])):
            if profile.get("trust_level"):
                trust_levels.append(str(profile.get("trust_level")))
            if profile.get("confidence"):
                confidences.append(str(profile.get("confidence")))

    return {
        "task_category_bucket": _tally(task_categories),
        "routing_decision_bucket": _tally(routing_decisions),
        "trust_level_bucket": _tally(trust_levels),
        "confidence_bucket": _tally(confidences),
        "monitor_signal_bucket": _tally(monitor_signals),
        "intervention_bucket": _tally(intervention_actions),
        "fallback_used_bucket": _tally(fallback_used),
        "human_handoff_bucket": _tally(human_handoff),
    }


def build_agentops_advisories(buckets: dict[str, dict[str, int]]) -> list[dict[str, object]]:
    advisories: list[dict[str, object]] = []
    signals = buckets.get("monitor_signal_bucket", {})
    weakening = signals.get("test_weakening", 0)
    if weakening:
        advisories.append({
            "advisory_id": "ao-test-weakening",
            "category": "early_warning",
            "severity": "high",
            "summary": "Agents weakened tests during runs; enforce PR Firewall test-integrity "
                       "checks for affected task classes.",
            "observation_bucket": weakening,
        })
    ci_touch = signals.get("ci_file_touched", 0)
    if ci_touch:
        advisories.append({
            "advisory_id": "ao-ci-touch",
            "category": "early_warning",
            "severity": "medium",
            "summary": "Agents touched CI outside scope; require release-assurance guardrails for "
                       "CI changes.",
            "observation_bucket": ci_touch,
        })
    handoffs = buckets.get("human_handoff_bucket", {}).get("human", 0)
    if handoffs:
        advisories.append({
            "advisory_id": "ao-human-handoff",
            "category": "routing",
            "severity": "info",
            "summary": "Sensitive tasks routed to human ownership; keep human-required guardrails "
                       "for these categories.",
            "observation_bucket": handoffs,
        })
    return advisories


def agentops_policy_pack(name: str = "agentops-routing") -> dict[str, object]:
    return {
        "pack_id": f"ctpack_agentops_{name}",
        "type": "agentops",
        "name": name,
        "rules": [
            {"when": "task_category in (auth_change, payment_change, infra_change)",
             "decision": "route_to_human"},
            {"when": "monitor_signal=secret_access_attempt", "decision": "monitor_block"},
            {"when": "monitor_signal=test_weakening", "decision": "monitor_pause"},
            {"when": "trust_level=trust_insufficient_evidence", "decision": "route_shadow_only"},
        ],
        "note": "Aggregate-derived AgentOps policy pack; categories and buckets only.",
    }


def contribution_is_aggregate_only(buckets: dict[str, dict[str, int]]) -> bool:
    """True iff every leaf is a non-negative integer count (no raw values)."""
    for field_values in buckets.values():
        if not isinstance(field_values, dict):
            return False
        for count in field_values.values():
            if not isinstance(count, int) or count < 0:
                return False
    return True
