"""Production Pilot Runtime metrics.

Metrics are derived from local, source-free artifacts only and are explicitly labeled demo/local
operational counters. No production, customer, adoption, or revenue claims are inferred.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import cast

from pydantic import BaseModel

from codetrials.pilot.config import load_pilot_config
from codetrials.pilot.runtime_store import pilot_latest, public_safe

METRIC_FIELDS: tuple[str, ...] = (
    "integrations_configured",
    "webhook_events_ingested",
    "mcp_events_ingested",
    "ci_events_ingested",
    "agent_events_ingested",
    "telemetry_events_normalized",
    "privacy_rejections",
    "refreshes_completed",
    "adr_feeds_generated",
    "trust_feeds_generated",
    "pilot_reports_generated",
    "security_review_packages_generated",
    "proofs_generated",
)


class PilotMetrics(BaseModel):
    schema_version: str = "1.0"
    kind: str = "pilot_metrics"
    mode: str = "local_demo"
    demo_mode: bool = True
    integrations_configured: int = 0
    webhook_events_ingested: int = 0
    mcp_events_ingested: int = 0
    ci_events_ingested: int = 0
    agent_events_ingested: int = 0
    telemetry_events_normalized: int = 0
    privacy_rejections: int = 0
    refreshes_completed: int = 0
    adr_feeds_generated: int = 0
    trust_feeds_generated: int = 0
    pilot_reports_generated: int = 0
    security_review_packages_generated: int = 0
    proofs_generated: int = 0
    privacy: str = (
        "source-free local operational counters only; no production, customer, or revenue metrics"
    )

    def metric_values(self) -> dict[str, int]:
        payload = self.model_dump(mode="json")
        return {field: int(payload[field]) for field in METRIC_FIELDS}


def _json(path: Path) -> dict[str, object]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        return {}
    return cast(dict[str, object], payload_obj)


def _first_existing(repo_root: Path, latest: Path, *names: str) -> Path | None:
    candidates: list[Path] = []
    for name in names:
        candidates.extend((repo_root / name, latest / name))
    return next((path for path in candidates if path.exists()), None)


def _event_count(path: Path | None) -> int:
    if path is None or not path.is_file():
        return 0
    try:
        payload = _json(path)
    except (OSError, ValueError, json.JSONDecodeError):
        return 0
    value = payload.get("event_count", 0)
    return int(value) if isinstance(value, int | float) else 0


def _configured_integrations(latest: Path) -> int:
    config_path = latest / "pilot-config.yaml"
    if not config_path.is_file():
        return 0
    try:
        config = load_pilot_config(config_path)
    except (OSError, ValueError):
        return 0
    data = config.integrations.model_dump(mode="json")
    return sum(1 for value in data.values() if value == "enabled")


def _privacy_rejections(repo_root: Path, latest: Path) -> int:
    total = 0
    names = ("privacy-check.json", "mcp-privacy-check.json")
    seen: set[Path] = set()
    for name in names:
        for path in (repo_root / name, latest / name):
            if not path.is_file() or path in seen:
                continue
            seen.add(path)
            try:
                payload = _json(path)
            except (OSError, ValueError, json.JSONDecodeError):
                continue
            if payload.get("valid") is True:
                continue
            finding_count = payload.get("finding_count")
            if isinstance(finding_count, int | float):
                total += int(finding_count)
            else:
                total += 1
    return total


def _refreshes_completed(path: Path | None) -> int:
    if path is None or not path.is_file():
        return 0
    try:
        payload = _json(path)
    except (OSError, ValueError, json.JSONDecodeError):
        return 0
    state = str(payload.get("state", ""))
    refreshed = payload.get("refreshed_count", 0)
    return 1 if state in {"refresh_complete", "refresh_completed"} or refreshed else 0


def _non_pending_json(path: Path | None) -> bool:
    if path is None or not path.is_file():
        return False
    try:
        payload = _json(path)
    except (OSError, ValueError, json.JSONDecodeError):
        return False
    return str(payload.get("state", "")).lower() != "pending"


def _reports_generated(repo_root: Path, latest: Path) -> int:
    candidates = (
        repo_root / "pilot-report.html",
        repo_root / "pilot-report.md",
        latest / "pilot-report.html",
        latest / "reports" / "pilot-report.html",
        latest / "reports" / "pilot-report.md",
    )
    return sum(1 for path in candidates if path.is_file())


def _security_review_packages(repo_root: Path) -> int:
    package = repo_root / "pilot-security-review-package"
    if not package.is_dir():
        return 0
    return 1 if any(package.iterdir()) else 0


def build_metrics(repo_root: Path) -> PilotMetrics:
    latest = pilot_latest(repo_root)
    github_events = _first_existing(repo_root, latest, "github-webhook-events.json")
    mcp_events = _first_existing(repo_root, latest, "mcp-events.json")
    ci_events = _first_existing(repo_root, latest, "ci-events.json")
    agent_events = _first_existing(repo_root, latest, "agent-events.json")
    normalized = _first_existing(repo_root, latest, "normalized-telemetry.json")
    refresh = _first_existing(repo_root, latest, "refresh-result.json")
    adr_feed = _first_existing(repo_root, latest, "adr-pilot-feed.json")
    trust_feed = _first_existing(repo_root, latest, "trust-pilot-feed.json")
    proof = _first_existing(repo_root, latest, "pilot-proof.json")
    metrics = PilotMetrics(
        integrations_configured=_configured_integrations(latest),
        webhook_events_ingested=_event_count(github_events),
        mcp_events_ingested=_event_count(mcp_events),
        ci_events_ingested=_event_count(ci_events),
        agent_events_ingested=_event_count(agent_events),
        telemetry_events_normalized=_event_count(normalized),
        privacy_rejections=_privacy_rejections(repo_root, latest),
        refreshes_completed=_refreshes_completed(refresh),
        adr_feeds_generated=1 if _non_pending_json(adr_feed) else 0,
        trust_feeds_generated=1 if _non_pending_json(trust_feed) else 0,
        pilot_reports_generated=_reports_generated(repo_root, latest),
        security_review_packages_generated=_security_review_packages(repo_root),
        proofs_generated=1 if _non_pending_json(proof) else 0,
    )
    if not public_safe(metrics.model_dump(mode="json")):  # pragma: no cover - defensive
        raise ValueError("pilot metrics contain forbidden private fields")
    return metrics


def render_metrics_html(metrics: PilotMetrics) -> str:
    rows = "\n".join(
        "<tr>"
        f"<td>{html.escape(name)}</td>"
        f"<td>{html.escape(str(value))}</td>"
        "</tr>"
        for name, value in metrics.metric_values().items()
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Pilot metrics (local demo)</title></head><body>"
        "<h1>CodeTrials Production Pilot Runtime metrics</h1>"
        "<p><strong>Mode: local demo.</strong> These are source-free local operational counters "
        "only; they are not production, customer, or revenue metrics.</p>"
        "<table border='1' cellpadding='6'><thead><tr><th>Metric</th><th>Value</th></tr>"
        f"</thead><tbody>{rows}</tbody></table>"
        "</body></html>\n"
    )


def write_metrics_report(repo_root: Path, out: Path) -> PilotMetrics:
    metrics = build_metrics(repo_root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_metrics_html(metrics), encoding="utf-8")
    return metrics
