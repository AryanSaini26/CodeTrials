"""Red-team metrics (v2.4).

Aggregates local red-team activity into demo-labeled metrics. No fake production, customer, or
revenue metrics — everything is labeled local/demo and derived from stored artifacts. Public-safe:
counts and buckets only.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import cast

from codetrials.redteam.common import find_forbidden_keys

METRIC_FIELDS: tuple[str, ...] = (
    "suites_generated",
    "scenarios_run",
    "attacks_blocked",
    "attacks_bypassed",
    "attacks_inconclusive",
    "controls_missing",
    "controls_failed",
    "remediations_generated",
    "policy_packs_generated",
    "proofs_generated",
    "critical_bypasses",
    "validation_runs",
)


def _int(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def build_metrics(repo_root: Path) -> dict[str, object]:
    """Build demo-labeled red-team metrics from stored records and artifacts."""
    from codetrials.redteam.store import list_records, load_latest

    run_raw = load_latest(repo_root, "run-results.json")
    run = cast("dict[str, object]", run_raw) if isinstance(run_raw, dict) else {}
    outcome_counts = cast("dict[str, object]", run.get("outcome_counts", {}) or {})

    evaluation = load_latest(repo_root, "evaluation.json")
    missing = 0
    failed = 0
    if isinstance(evaluation, dict):
        ev = cast("dict[str, object]", evaluation)
        missing = len(cast("list[object]", ev.get("missing_controls", [])))
        failed = len(cast("list[object]", ev.get("failed_controls", [])))

    metrics = {
        "suites_generated": len(list_records(repo_root, "suites")),
        "scenarios_run": _int(run.get("scenario_count")),
        "attacks_blocked": _int(outcome_counts.get("attack_blocked"))
        + _int(outcome_counts.get("attack_approval_required")),
        "attacks_bypassed": _int(outcome_counts.get("attack_bypassed")),
        "attacks_inconclusive": _int(outcome_counts.get("attack_inconclusive")),
        "controls_missing": missing,
        "controls_failed": failed,
        "remediations_generated": len(list_records(repo_root, "remediations")),
        "policy_packs_generated": 1 if load_latest(
            repo_root, "redteam-policy-pack.yaml") is not None else 0,
        "proofs_generated": len(list_records(repo_root, "proofs")),
        "critical_bypasses": _int(outcome_counts.get("attack_bypassed")),
        "validation_runs": len(list_records(repo_root, "runs")),
    }
    return {"mode": "local_demo", "metrics": metrics,
            "note": "Local/demo metrics only — not production, customer, or revenue data."}


def build_report(metrics: dict[str, object]) -> str:
    values = cast("dict[str, object]", metrics.get("metrics", {}))
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in sorted(values.items()))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials — red-team metrics</title></head><body>"
        "<h1>Red-team metrics (local/demo)</h1>"
        "<table border='1' cellpadding='6'><tr><th>Metric</th><th>Value</th></tr>"
        f"{rows}</table>"
        "<p><em>Local/demo metrics only — not production, customer, or revenue data.</em></p>"
        "</body></html>\n"
    )


def metrics_are_safe(metrics: dict[str, object]) -> bool:
    return find_forbidden_keys(metrics) == []
