"""WorkGraph metrics (Phase 30).

Tracks engineering and orchestration metrics from local records only. Demo/estimate data is clearly
labeled; no fabricated production/customer/revenue metrics.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

METRICS: tuple[str, ...] = (
    "graphs_created",
    "graphs_verified",
    "graphs_integrated",
    "graphs_release_blocked",
    "nodes_created",
    "nodes_verified",
    "nodes_failed",
    "nodes_retried",
    "monitor_pauses",
    "human_handoffs",
    "fallbacks_used",
    "playbooks_compiled",
    "playbooks_reused",
    "integration_conflicts",
    "cost_budget_exceeded",
)


def compute_metrics(repo_root: Path) -> dict[str, object]:
    from codetrials.workgraph.store import list_records, load_latest

    graphs = list_records(repo_root, "graphs")
    playbooks = list_records(repo_root, "playbooks")
    verification = load_latest(repo_root, "node-verification.json")
    integration = load_latest(repo_root, "integration-verification.json")
    release_gate = load_latest(repo_root, "release-gate.json")
    monitor = load_latest(repo_root, "monitor-summary.json")

    nodes_verified = nodes_failed = 0
    if isinstance(verification, dict):
        for node in cast("list[dict[str, object]]",
                         cast("dict[str, object]", verification).get("node_verifications", [])):
            status = str(node.get("status"))
            if status == "node_verified":
                nodes_verified += 1
            elif status == "node_retry_required":
                nodes_failed += 1

    conflicts = 0
    if isinstance(integration, dict) and str(cast("dict[str, object]", integration).get(
            "integration_status")) == "integration_failed":
        conflicts = 1

    release_blocked = 0
    if isinstance(release_gate, dict) and str(
            cast("dict[str, object]", release_gate).get("decision")) == "release_blocked":
        release_blocked = 1

    monitor_pauses = 0
    if isinstance(monitor, dict):
        monitor_pauses = len(cast("list[object]",
                                  cast("dict[str, object]", monitor).get("paused_nodes", [])))

    return {
        "source": "local records (demo/estimate)",
        "graphs_created": len(graphs),
        "graphs_verified": nodes_verified > 0,
        "graphs_release_blocked": release_blocked,
        "nodes_verified": nodes_verified,
        "nodes_failed": nodes_failed,
        "monitor_pauses": monitor_pauses,
        "playbooks_compiled": len(playbooks),
        "integration_conflicts": conflicts,
        "note": "Metrics come from local records only. No production or customer data.",
    }


def metrics_report_html(metrics: dict[str, object]) -> str:
    import html

    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in metrics.items()
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>WorkGraph metrics</title>"
        "</head><body><h1>WorkGraph metrics</h1>"
        "<p><em>Local, demo/estimate data. No production metrics.</em></p>"
        f"<table border='1' cellpadding='6'><tr><th>Metric</th><th>Value</th></tr>{rows}</table>"
        "</body></html>\n"
    )
