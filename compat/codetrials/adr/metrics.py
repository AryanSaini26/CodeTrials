"""ADR metrics (Phase 33).

Builds public-safe ADR metrics from the local workspace, clearly labeled ``local_demo``. No fake
production/customer/revenue metrics, no individual developer metrics.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import cast

from codetrials.adr.store import latest_dir, load_latest

METRIC_FIELDS: tuple[str, ...] = (
    "telemetry_sources_ingested",
    "sessions_built",
    "detections_run",
    "clean_sessions",
    "suspicious_sessions",
    "high_risk_sessions",
    "critical_sessions",
    "incidents_created",
    "response_plans_generated",
    "responses_dry_run",
    "responses_applied",
    "credentials_revoked",
    "tools_quarantined",
    "sessions_killed",
    "soc_alerts_exported",
    "proofs_generated",
)


def _load(repo_root: Path, name: str) -> dict[str, object]:
    raw = load_latest(repo_root, name)
    return cast("dict[str, object]", raw) if isinstance(raw, dict) else {}


def _count_actions(result: dict[str, object], action: str) -> int:
    total = 0
    for entry in cast("list[dict[str, object]]", result.get("results", []) or []):
        if str(entry.get("action")) == action and str(entry.get("status")) == "applied":
            total += 1
    return total


def build_metrics(repo_root: Path) -> dict[str, object]:
    manifest = _load(repo_root, "telemetry-manifest.json")
    sessions = _load(repo_root, "agent-sessions.json")
    detections = _load(repo_root, "detection-results.json")
    incidents = _load(repo_root, "adr-incidents.json")
    plan = _load(repo_root, "response-plan.json")
    dry_run = _load(repo_root, "response-dry-run.json")
    result = _load(repo_root, "response-result.json")
    proof_present = (latest_dir(repo_root) / "adr-proof.json").is_file()

    state_counts = cast("dict[str, int]", detections.get("session_state_counts", {}) or {})
    metrics: dict[str, object] = {
        "schema_version": "1.0",
        "kind": "adr_metrics",
        "mode": "local_demo",
        "telemetry_sources_ingested": manifest.get("sources_present", 0),
        "sessions_built": sessions.get("session_count", 0),
        "detections_run": detections.get("detection_total", 0),
        "clean_sessions": state_counts.get("session_clean", 0),
        "suspicious_sessions": state_counts.get("session_suspicious", 0),
        "high_risk_sessions": state_counts.get("session_high_risk", 0),
        "critical_sessions": state_counts.get("session_critical", 0),
        "incidents_created": incidents.get("incident_count", 0),
        "response_plans_generated": 1 if plan else 0,
        "responses_dry_run": 1 if dry_run else 0,
        "responses_applied": 1 if result.get("state") == "incident_response_applied" else 0,
        "credentials_revoked": _count_actions(result, "revoke_credential"),
        "tools_quarantined": _count_actions(result, "quarantine_tool"),
        "sessions_killed": _count_actions(result, "kill_session"),
        "soc_alerts_exported": _count_actions(result, "export_soc_alert"),
        "proofs_generated": 1 if proof_present else 0,
    }
    return metrics


def render_metrics_html(metrics: dict[str, object]) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(str(k))}</td><td>{html.escape(str(v))}</td></tr>"
        for k, v in metrics.items())
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials ADR metrics (local demo)</title></head><body>"
        "<h1>CodeTrials ADR metrics</h1>"
        "<p><strong>Mode: local demo.</strong> Fixture data only; not production or customer "
        "metrics.</p>"
        f"<table border='1' cellpadding='6'>{rows}</table>"
        "</body></html>\n")
