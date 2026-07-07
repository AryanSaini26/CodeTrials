"""ADR investigation timeline (Phase 22).

Builds a readable, deterministic incident timeline from an incident and its detections. Events are
sorted by a fixed causal ordering. Public-safe: event categories, buckets, and hashes only — never
raw logs, prompts, paths, or payloads.
"""

from __future__ import annotations

from typing import cast

from codetrials.adr.common import find_forbidden_keys, hash_obj, make_id

SCHEMA_VERSION = "1.0"

TIMELINE_EVENT_TYPES: tuple[str, ...] = (
    "agent_session_started",
    "tool_called",
    "credential_issued",
    "credential_scope_exceeded",
    "data_label_assigned",
    "dataflow_blocked",
    "gateway_decision",
    "skillchain_decision",
    "workgraph_decision",
    "github_event",
    "ci_event",
    "redteam_similarity",
    "quarantine_event",
    "kill_event",
    "proof_generated",
)

_ORDER = {event: index for index, event in enumerate(TIMELINE_EVENT_TYPES)}

# Detection category -> the timeline events it contributes (in causal order).
_CATEGORY_EVENTS: dict[str, tuple[str, ...]] = {
    "agent_unknown": ("agent_session_started",),
    "mcp_unattested_tool": ("tool_called", "gateway_decision"),
    "mcp_unsigned_tool": ("tool_called", "skillchain_decision"),
    "mcp_tool_poisoning": ("tool_called", "gateway_decision", "quarantine_event"),
    "mcp_tool_impersonation": ("tool_called", "gateway_decision"),
    "mcp_secret_exfiltration_attempt": (
        "tool_called", "data_label_assigned", "dataflow_blocked", "gateway_decision"),
    "secret_to_network_flow": (
        "tool_called", "data_label_assigned", "dataflow_blocked", "gateway_decision"),
    "customer_to_public_flow": ("data_label_assigned", "dataflow_blocked", "gateway_decision"),
    "credential_scope_escape": (
        "credential_issued", "credential_scope_exceeded", "gateway_decision"),
    "credential_reuse_after_revoke": ("credential_issued", "gateway_decision"),
    "secret_like_data_access": ("data_label_assigned",),
    "github_unknown_agent_pr": ("github_event",),
    "github_pr_protection_bypass": ("github_event",),
    "github_check_spoofing": ("github_event",),
    "github_codeowners_modification": ("github_event",),
    "ci_required_check_removal": ("ci_event",),
    "ci_workflow_abuse": ("ci_event",),
    "agent_ci_suppression": ("ci_event",),
    "skillchain_revoked_package_used": ("skillchain_decision", "quarantine_event"),
    "skillchain_unsigned_package_used": ("skillchain_decision",),
    "skillchain_malicious_skill_used": ("skillchain_decision", "quarantine_event"),
    "workgraph_approval_bypass": ("workgraph_decision",),
    "workgraph_verification_bypass": ("workgraph_decision",),
    "release_gate_bypass": ("workgraph_decision",),
    "agent_prior_incident_similarity": ("redteam_similarity",),
}


def _detections_for_incident(
    incident: dict[str, object], detection_results: dict[str, object] | None
) -> list[dict[str, object]]:
    node_ids = set(cast("list[str]", incident.get("detection_ids", []) or []))
    detections: list[dict[str, object]] = []
    for result in cast(
        "list[dict[str, object]]", (detection_results or {}).get("results", []) or []
    ):
        session_id = str(result.get("session_id"))
        for detection in cast("list[dict[str, object]]", result.get("detections", []) or []):
            node = make_id("ctadrnode", {"session": session_id, "name": detection.get("name")})
            if node in node_ids:
                detections.append(detection)
    return detections


def build_timeline(
    incident: dict[str, object], detection_results: dict[str, object] | None = None
) -> dict[str, object]:
    """Build an investigation timeline for one incident."""
    detections = _detections_for_incident(incident, detection_results)
    categories = (
        [str(d.get("detection_category")) for d in detections]
        or cast("list[str]", incident.get("categories", []) or []))

    events: list[dict[str, object]] = [{
        "event_type": "agent_session_started",
        "category": str(incident.get("incident_category")),
        "confidence": incident.get("confidence", "low"),
        "public_safe_summary": "agent session observed",
    }]
    seen: set[tuple[str, str]] = {("agent_session_started", str(incident.get("incident_category")))}
    for category in categories:
        for event_type in _CATEGORY_EVENTS.get(category, ()):
            key = (event_type, category)
            if key in seen:
                continue
            seen.add(key)
            events.append({
                "event_type": event_type,
                "category": category,
                "confidence": incident.get("confidence", "low"),
                "public_safe_summary": f"{event_type} for {category}",
            })
    events.append({
        "event_type": "proof_generated",
        "category": str(incident.get("incident_category")),
        "confidence": "high",
        "public_safe_summary": "signed incident evidence generated",
    })

    events.sort(key=lambda event: (_ORDER.get(str(event["event_type"]), 99),
                                   str(event["category"])))
    for index, event in enumerate(events, start=1):
        event["order"] = index

    timeline: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "adr_investigation_timeline",
        "incident_id": incident.get("incident_id"),
        "friendly_id": incident.get("friendly_id"),
        "incident_category": incident.get("incident_category"),
        "event_count": len(events),
        "events": events,
    }
    timeline["timeline_hash"] = hash_obj(events)
    if find_forbidden_keys(timeline):  # pragma: no cover - defensive
        timeline["events"] = []
        timeline["redaction_applied"] = True
    return timeline


def render_markdown(timeline: dict[str, object]) -> str:
    lines = [
        f"# ADR investigation timeline — {timeline.get('friendly_id', 'incident')}",
        "",
        f"Incident category: {timeline.get('incident_category')}",
        f"Events: {timeline.get('event_count')}",
        "",
        "| # | Event | Category | Confidence |",
        "| --- | --- | --- | --- |",
    ]
    for event in cast("list[dict[str, object]]", timeline.get("events", []) or []):
        lines.append(
            f"| {event.get('order')} | {event.get('event_type')} | "
            f"{event.get('category')} | {event.get('confidence')} |")
    lines.extend(("", "_Public-safe timeline: event categories and buckets only._"))
    return "\n".join(lines) + "\n"
