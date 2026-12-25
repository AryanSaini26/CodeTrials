"""Setup summary model (Phase 6).

Summarizes setup and integration health from existing artifacts. Healthy / warning / missing states
are represented per component; recommended setup actions are derived. Public-safe: statuses only.
"""

from __future__ import annotations

from typing import cast

SETUP_FIELDS: tuple[str, ...] = (
    "pilot_status",
    "sensor_status",
    "github_app_status",
    "webhook_status",
    "mcp_sensor_status",
    "ci_connector_status",
    "privacy_policy_status",
    "event_store_status",
    "gateway_feed_status",
    "adr_feed_status",
    "trust_feed_status",
    "readiness_status",
)

Artifacts = dict[str, dict[str, object]]


def _present(area_files: Artifacts, area: str, name: str) -> bool:
    return name in area_files.get(area, {})


def _status(present: bool, *, healthy_when: bool = True) -> str:
    if not present:
        return "missing"
    return "healthy" if healthy_when else "warning"


def build_setup(area_files: Artifacts) -> dict[str, object]:
    """Build the setup summary from loaded area artifacts."""
    sensor = area_files.get("sensor", {})
    privacy = sensor.get("privacy-check.json")
    privacy_ok = True
    if isinstance(privacy, dict):
        rejected = cast("dict[str, object]", privacy).get("rejected_count")
        privacy_ok = not (isinstance(rejected, int) and rejected > 0)

    event_store = sensor.get("sensor-event-store.jsonl")
    store_present = isinstance(event_store, str) and bool(event_store.strip())

    setup: dict[str, object] = {
        "pilot_status": _status(bool(area_files.get("pilot"))),
        "sensor_status": _status(bool(sensor)),
        "github_app_status": _status(
            _present(area_files, "enterprise", "github-app-manifest.json")
            or _present(area_files, "sensor", "github-events.json")),
        "webhook_status": _status(_present(area_files, "sensor", "github-events.json")),
        "mcp_sensor_status": _status(_present(area_files, "sensor", "mcp-events.json")),
        "ci_connector_status": _status(_present(area_files, "sensor", "ci-events.json")),
        "privacy_policy_status": _status(
            _present(area_files, "sensor", "sensor-privacy-policy.yaml"),
            healthy_when=privacy_ok),
        "event_store_status": _status(store_present),
        "gateway_feed_status": _status(_present(area_files, "sensor", "gateway-sensor-feed.json")),
        "adr_feed_status": _status(_present(area_files, "sensor", "adr-sensor-feed.json")),
        "trust_feed_status": _status(_present(area_files, "sensor", "trust-sensor-feed.json")),
        "readiness_status": _status(bool(area_files.get("readiness"))),
    }
    statuses = [str(setup[field]) for field in SETUP_FIELDS]
    healthy = sum(1 for s in statuses if s == "healthy")
    missing = sum(1 for s in statuses if s == "missing")
    setup["healthy_count"] = healthy
    setup["missing_count"] = missing
    setup["overall_status"] = (
        "console_setup_ready" if missing == 0 else "console_setup_incomplete")
    setup["recommended_actions"] = _setup_actions(setup)
    return setup


def _setup_actions(setup: dict[str, object]) -> list[dict[str, object]]:
    actions: list[dict[str, object]] = []
    for field in SETUP_FIELDS:
        status = str(setup.get(field))
        if status in ("missing", "warning"):
            actions.append({
                "action_category": "complete_setup",
                "component": field,
                "status": status,
                "reason_code": "CONSOLE_SETUP_INCOMPLETE",
            })
    return actions
