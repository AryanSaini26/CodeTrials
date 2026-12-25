"""AgentOps metrics.

Computes engineering-leader metrics from local AgentOps records only. No production, customer, or
revenue metrics are fabricated; conservative estimates are labeled as estimates and demo data is
labeled as demo data.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import cast

METRICS: tuple[str, ...] = (
    "tasks_mined",
    "tasks_classified",
    "agents_registered",
    "benchmark_attempts_run",
    "agent_pass_rate_by_category",
    "agent_risk_rate_by_category",
    "agent_cost_by_category",
    "agent_latency_by_category",
    "routing_decisions",
    "shadow_mode_matches",
    "shadow_mode_mismatches",
    "monitor_warnings",
    "monitor_pauses",
    "monitor_blocks",
    "agent_switch_recommendations",
    "human_handoffs",
    "unsafe_runs_prevented_estimate",
)

_ESTIMATE_METRICS = frozenset({"unsafe_runs_prevented_estimate"})


def _len_items(repo_root: Path, name: str) -> int:
    from codetrials.agentops.store import load_latest

    raw = load_latest(repo_root, name)
    if not isinstance(raw, dict):
        return 0
    items = cast("dict[str, object]", raw).get("tasks", [])
    return len(cast("list[object]", items)) if isinstance(items, list) else 0


def compute_metrics(repo_root: Path) -> dict[str, object]:
    from codetrials.agentops.store import list_records, load_latest

    agents_raw = load_latest(repo_root, "agents.json")
    agents = len(cast("list[object]", cast("dict[str, object]", agents_raw).get("agents", []))) \
        if isinstance(agents_raw, dict) else 0

    benchmarks = [cast("dict[str, object]", r) for r in list_records(repo_root, "benchmarks")]
    attempts_run = sum(int(cast("int", b.get("attempts_run", 0))) for b in benchmarks)

    routing = [cast("dict[str, object]", r) for r in list_records(repo_root, "routing")]
    shadows = [cast("dict[str, object]", r) for r in list_records(repo_root, "shadows")]
    monitors = [cast("dict[str, object]", r) for r in list_records(repo_root, "monitors")]
    interventions = [cast("dict[str, object]", r) for r in list_records(repo_root, "interventions")]

    monitor_decisions = [str(m.get("decision")) for m in monitors]
    warnings = monitor_decisions.count("monitor_warn")
    pauses = monitor_decisions.count("monitor_pause")
    blocks = monitor_decisions.count("monitor_block")
    switch_recs = monitor_decisions.count("monitor_switch_agent") + sum(
        1 for i in interventions if i.get("action") == "switch_agent")
    human_handoffs = sum(1 for r in routing if r.get("decision") == "route_to_human") + sum(
        1 for i in interventions if i.get("action") == "require_human")
    matches = sum(1 for s in shadows if s.get("decision_match") is True)
    mismatches = sum(1 for s in shadows if s.get("decision_match") is False)

    return {
        "tasks_mined": _len_items(repo_root, "tasks.json"),
        "tasks_classified": _len_items(repo_root, "classified-tasks.json"),
        "agents_registered": agents,
        "benchmark_attempts_run": attempts_run,
        "routing_decisions": len(routing),
        "shadow_mode_matches": matches,
        "shadow_mode_mismatches": mismatches,
        "monitor_warnings": warnings,
        "monitor_pauses": pauses,
        "monitor_blocks": blocks,
        "agent_switch_recommendations": switch_recs,
        "human_handoffs": human_handoffs,
        "unsafe_runs_prevented_estimate": pauses + blocks,
        "by_category": _by_category(repo_root),
        "labels": {
            "estimates": sorted(_ESTIMATE_METRICS),
            "note": "Local demo/fixture data. No production, customer, or revenue metrics.",
        },
    }


def _by_category(repo_root: Path) -> dict[str, dict[str, object]]:
    from codetrials.agentops.store import load_latest

    raw = load_latest(repo_root, "benchmark-results.json")
    if not isinstance(raw, dict):
        return {}
    results = cast("list[dict[str, object]]",
                   cast("dict[str, object]", raw).get("results", []))
    by_category: dict[str, dict[str, object]] = {}
    for result in results:
        category = str(result.get("task_category", "unknown"))
        agent = str(result.get("agent_id", ""))
        by_category.setdefault(category, {})[agent] = {
            "pass_rate_bucket": result.get("pass_rate_bucket"),
            "risk_status": result.get("risk_status"),
            "cost_bucket": result.get("cost_bucket"),
            "latency_bucket": result.get("latency_bucket"),
        }
    return by_category


def metrics_report_html(metrics: dict[str, object]) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{html.escape(str(v))}</td>"
        f"<td>{'estimate' if k in _ESTIMATE_METRICS else 'measured'}</td></tr>"
        for k, v in metrics.items()
        if k not in {"by_category", "labels"}
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials AgentOps metrics</title></head><body>"
        "<h1>CodeTrials AgentOps metrics</h1>"
        "<p><em>Demo/fixture data. No production, customer, or revenue metrics.</em></p>"
        "<table border='1' cellpadding='6'>"
        "<tr><th>Metric</th><th>Value</th><th>Kind</th></tr>"
        f"{rows}</table></body></html>\n"
    )
