"""Source-free GitHub Actions CI telemetry ingestion for Production Pilot Runtime."""

from __future__ import annotations

import hashlib
import html
import json
from collections import Counter
from pathlib import Path
from typing import cast

from codetrials.risk import scan_and_redact

SUPPORTED_EVENTS = {
    "workflow_run",
    "check_run",
    "check_suite",
    "job_status",
    "artifact_event",
    "required_check_status",
}

STATUSES = {"success", "failure", "cancelled", "skipped", "neutral", "unknown"}
TRIGGERS = {"pull_request", "push", "workflow_dispatch", "schedule", "workflow_run", "unknown"}
_AGENT_HINTS = ("agent", "bot", "codex", "claude", "cursor", "copilot", "openhands")
_DEPLOY_MARKERS = ("deploy", "release", "publish", "promote", "production")
_TEST_MARKERS = ("test", "pytest", "unit", "integration", "e2e", "spec")
_SECURITY_MARKERS = ("security", "sast", "dependency", "secret", "scan")


def _hash(value: object) -> str:
    payload = json.dumps(value, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _bucket_text(value: object) -> str:
    text = str(value).lower()
    if any(hint in text for hint in _AGENT_HINTS):
        return "agent"
    if text:
        return "human"
    return "unknown"


def _workflow_bucket(value: object) -> str:
    text = str(value).lower()
    if any(marker in text for marker in _DEPLOY_MARKERS):
        return "deployment"
    if any(marker in text for marker in _SECURITY_MARKERS):
        return "security"
    if any(marker in text for marker in _TEST_MARKERS) or "ci" in text or "build" in text:
        return "ci"
    if text:
        return "other"
    return "unknown"


def _status(value: object) -> str:
    text = str(value or "unknown").lower()
    return text if text in STATUSES else "unknown"


def _trigger(value: object) -> str:
    text = str(value or "unknown").lower()
    return text if text in TRIGGERS else "unknown"


def _suspicion_reasons(raw: dict[str, object]) -> list[str]:
    reasons: list[str] = []
    if bool(raw.get("suspicious_ci_suppression")):
        reasons.append("ci_suppression")
    if bool(raw.get("required_checks_suppressed")):
        reasons.append("required_checks_suppressed")
    if bool(raw.get("tests_disabled")):
        reasons.append("tests_disabled")
    if bool(raw.get("tests_deleted")):
        reasons.append("tests_deleted")
    delta = raw.get("test_count_delta")
    if isinstance(delta, int | float) and delta < 0:
        reasons.append("test_count_reduced")
    return list(dict.fromkeys(reasons))


def _sanitize_event(raw: dict[str, object], source: Path) -> dict[str, object]:
    event_type = str(raw.get("event_type") or raw.get("type") or "workflow_run")
    if event_type not in SUPPORTED_EVENTS:
        raise ValueError("unsupported CI event_type")
    raw_text = json.dumps(raw, sort_keys=True, default=str)
    if scan_and_redact(raw_text, f"ci-fixture:{source.name}").matches:
        raise ValueError("CI fixture contains secret-like raw content")
    actor = raw.get("actor", {})
    actor_bucket = _bucket_text(actor)
    if isinstance(actor, dict):
        actor_map = cast(dict[str, object], actor)
        actor_bucket = _bucket_text(actor_map.get("login", "") or actor_map.get("type", ""))
    status = _status(raw.get("status") or raw.get("conclusion"))
    suspicion_reasons = _suspicion_reasons(raw)
    return {
        "schema_version": "2.7",
        "event_type": event_type,
        "status": status,
        "workflow_bucket": _workflow_bucket(raw.get("workflow") or raw.get("workflow_name")),
        "trigger": _trigger(raw.get("trigger") or raw.get("event")),
        "actor_bucket": actor_bucket,
        "agent_like": actor_bucket == "agent",
        "suspicious_ci_suppression": bool(suspicion_reasons),
        "suspicion_reasons": suspicion_reasons,
        "run_hash": str(raw.get("run_hash") or _hash(raw.get("run_id") or raw.get("id") or raw)),
        "source_hash": _hash(source.name),
    }


def _load_json_object(path: Path, label: str) -> dict[str, object]:
    payload_obj: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload_obj, dict):
        raise ValueError(f"{label} must be a JSON object")
    return cast(dict[str, object], payload_obj)


def connect_fixture(path: Path, out: Path) -> dict[str, object]:
    payload = _load_json_object(path, "CI fixture")
    raw_events_obj = payload.get("events", payload.get("runs"))
    if not isinstance(raw_events_obj, list):
        raise ValueError("CI fixture requires an events list")
    raw_events = cast(list[object], raw_events_obj)
    events: list[dict[str, object]] = []
    for event in raw_events:
        if not isinstance(event, dict):
            raise ValueError("CI fixture contains malformed events")
        events.append(_sanitize_event(cast(dict[str, object], event), path))
    store: dict[str, object] = {
        "schema_version": "2.7",
        "event_count": len(events),
        "events": events,
        "privacy": "source-free; raw workflow logs, paths, names, emails, and YAML omitted",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(store, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return store


def load_event_store(path: Path) -> dict[str, object]:
    payload = _load_json_object(path, "CI event store")
    if not isinstance(payload.get("events"), list):
        raise ValueError("CI event store must contain an events list")
    return payload


def normalize_events(path: Path, out: Path) -> dict[str, object]:
    store = load_event_store(path)
    events = cast(list[dict[str, object]], store["events"])
    event_counts = Counter(str(event.get("event_type", "unknown")) for event in events)
    status_counts = Counter(str(event.get("status", "unknown")) for event in events)
    suspicious_count = sum(1 for event in events if event.get("suspicious_ci_suppression") is True)
    failure_count = sum(1 for event in events if event.get("status") == "failure")
    normalized: dict[str, object] = {
        "schema_version": "2.7",
        "event_count": len(events),
        "failure_count": failure_count,
        "suspicious_ci_suppression_count": suspicious_count,
        "event_counts": dict(sorted(event_counts.items())),
        "status_counts": dict(sorted(status_counts.items())),
        "events": events,
        "privacy": "source-free; raw CI logs, paths, names, emails, and workflow YAML omitted",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(normalized, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return normalized


def render_report(normalized_path: Path, out: Path) -> str:
    document = _load_json_object(normalized_path, "normalized CI telemetry")
    counts = cast(dict[str, object], document.get("event_counts", {}))
    statuses = cast(dict[str, object], document.get("status_counts", {}))
    event_rows = "\n".join(
        f"<tr><td>{html.escape(name)}</td><td>{html.escape(str(count))}</td></tr>"
        for name, count in sorted(counts.items())
    )
    status_rows = "\n".join(
        f"<tr><td>{html.escape(name)}</td><td>{html.escape(str(count))}</td></tr>"
        for name, count in sorted(statuses.items())
    )
    body = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Pilot CI Events</title></head>
<body>
<h1>Production Pilot CI Events</h1>
<p>Source-free report. Raw CI logs, paths, names, emails, and workflow YAML are omitted.</p>
<p>Events: {html.escape(str(document.get("event_count", 0)))} · Failures:
{html.escape(str(document.get("failure_count", 0)))} · Suspicious CI/test suppression:
{html.escape(str(document.get("suspicious_ci_suppression_count", 0)))}</p>
<h2>Event counts</h2>
<table><thead><tr><th>Event</th><th>Count</th></tr></thead><tbody>{event_rows}</tbody></table>
<h2>Status counts</h2>
<table><thead><tr><th>Status</th><th>Count</th></tr></thead><tbody>{status_rows}</tbody></table>
</body></html>
"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    return body
