"""Incident summary model (Phase 8).

Summarizes ADR incidents for console display. Critical incidents sort first. Public-safe: incident
categories, severity buckets, statuses, hashes, and counts only — never private incident notes.
"""

from __future__ import annotations

from typing import cast

from codetrials.console.reasons import risk_rank

INCIDENT_FIELDS: tuple[str, ...] = (
    "incident_id",
    "incident_category",
    "severity_bucket",
    "status",
    "session_hashes",
    "detection_categories",
    "timeline_event_count",
    "response_plan_status",
    "response_result_status",
    "proof_links",
    "public_safe_summary",
)

Artifacts = dict[str, dict[str, object]]


def _incident_list(adr: dict[str, object]) -> list[dict[str, object]]:
    raw = adr.get("adr-incidents.json")
    if isinstance(raw, dict):
        incidents = cast("dict[str, object]", raw).get("incidents")
        if isinstance(incidents, list):
            return [cast("dict[str, object]", i)
                    for i in cast("list[object]", incidents) if isinstance(i, dict)]
    if isinstance(raw, list):
        return [cast("dict[str, object]", i)
                for i in cast("list[object]", raw) if isinstance(i, dict)]
    return []


def _severity(incident: dict[str, object]) -> str:
    for key in ("severity_bucket", "severity", "risk_bucket"):
        value = incident.get(key)
        if isinstance(value, str) and value in ("low", "medium", "high", "critical"):
            return value
    return "unknown"


def build_incidents(area_files: Artifacts, *, limit: int = 25) -> list[dict[str, object]]:
    """Build source-free incident summaries from ADR artifacts."""
    adr = area_files.get("adr", {})
    plan_status = _status_of(adr.get("response-plan.json"))
    result_status = _status_of(adr.get("response-result.json"))

    summaries: list[dict[str, object]] = []
    for incident in _incident_list(adr):
        detections = incident.get("detection_categories")
        detection_categories = (
            [str(d) for d in cast("list[object]", detections)]
            if isinstance(detections, list) else [])
        sessions = incident.get("session_hashes")
        session_hashes = (
            [str(s) for s in cast("list[object]", sessions)]
            if isinstance(sessions, list) else [])
        timeline = incident.get("timeline")
        if isinstance(timeline, list):
            timeline_count = len(cast("list[object]", timeline))
        else:
            raw_count = incident.get("timeline_event_count", 0)
            timeline_count = raw_count if isinstance(raw_count, int) else 0
        severity = _severity(incident)
        summaries.append({
            "incident_id": str(incident.get("incident_id", incident.get("id", "unknown"))),
            "incident_category": str(incident.get("incident_category",
                                                  incident.get("category", "unknown"))),
            "severity_bucket": severity,
            "status": str(incident.get("status", "open")),
            "session_hashes": session_hashes,
            "detection_categories": detection_categories,
            "timeline_event_count": timeline_count,
            "response_plan_status": plan_status,
            "response_result_status": result_status,
            "proof_links": _proof_links(adr),
            "public_safe_summary": (
                f"{incident.get('incident_category', incident.get('category', 'unknown'))} "
                f"incident, severity {severity}"),
        })

    summaries.sort(key=lambda i: risk_rank(str(i["severity_bucket"])), reverse=True)
    return summaries[:limit]


def _status_of(payload: object) -> str:
    if payload is None:
        return "missing"
    if isinstance(payload, dict):
        status = cast("dict[str, object]", payload).get("status")
        return str(status) if status else "available"
    return "available"


def _proof_links(adr: dict[str, object]) -> list[str]:
    proof = adr.get("adr-proof.json")
    if isinstance(proof, dict):
        proof_id = cast("dict[str, object]", proof).get("proof_id")
        if proof_id:
            return [str(proof_id)]
    return []
