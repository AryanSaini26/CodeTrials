"""Replay lab (Phase 12).

Replays sanitized canonical traces through the existing CodeTrials downstream systems' feed
adapters. Replay is deterministic and never performs real external actions — it routes event
categories to Gateway / ADR / Trust / Red Team and records skipped or unsupported events honestly.
"""

from __future__ import annotations

from typing import cast

from codetrials.sensor.common import hash_obj
from codetrials.sensor.reasons import REPLAY_TARGETS

# Which event categories each downstream target can consume.
_ROUTING: dict[str, frozenset[str]] = {
    "gateway": frozenset({
        "agent_tool_call", "agent_command_run", "mcp_tool_call", "credential_decision",
        "dataflow_decision", "gateway_decision", "github_pr_event"}),
    "adr": frozenset({
        "agent_tool_call", "agent_command_run", "mcp_tool_call", "mcp_server_event",
        "adr_detection", "github_pr_event", "privacy_rejection"}),
    "trust": frozenset({
        "trust_evidence", "github_check_event", "github_workflow_event", "ci_workflow_run",
        "ci_check_event", "gateway_decision", "adr_detection"}),
    "redteam": frozenset({
        "agent_tool_call", "mcp_tool_call", "mcp_server_event", "mcp_auth_event"}),
}


def _targets_for(event: dict[str, object], only: str | None) -> list[str]:
    category = str(event.get("event_category"))
    risk = str(event.get("risk_bucket"))
    targets: list[str] = []
    for target in REPLAY_TARGETS:
        if only is not None and target != only:
            continue
        routes = _ROUTING[target]
        if category in routes or (target == "redteam" and risk in ("high", "critical")):
            targets.append(target)
    return targets


def replay(events: list[dict[str, object]], *, target: str | None = None) -> dict[str, object]:
    """Replay canonical events through downstream feed routing (deterministic, no real actions)."""
    if target is not None and target not in REPLAY_TARGETS:
        return {
            "state": "sensor_replay_failed",
            "replay_status": "failed",
            "error": "unknown_target",
            "routed": {}, "skipped": len(events), "event_count": len(events),
        }
    routed: dict[str, int] = {t: 0 for t in REPLAY_TARGETS if target is None or t == target}
    routed_events: list[dict[str, object]] = []
    skipped = 0
    for event in events:
        targets = _targets_for(event, target)
        if not targets:
            skipped += 1
        for name in targets:
            routed[name] += 1
        routed_events.append({
            "event_id": str(event.get("event_id", "")),
            "event_category": str(event.get("event_category")),
            "targets": targets,
        })
    total_routed = sum(routed.values())
    status = "complete" if skipped == 0 else ("partial" if total_routed else "failed")
    return {
        "state": "sensor_replay_complete" if status != "failed" else "sensor_replay_failed",
        "reason_code": "SENSOR_REPLAY_COMPLETE",
        "replay_status": status,
        "target": target or "all",
        "event_count": len(events),
        "routed": routed,
        "skipped": skipped,
        "routed_events": routed_events,
        "replay_hash": hash_obj(routed_events),
    }


def explain(result: object) -> str:
    if not isinstance(result, dict):
        return "Replay: unknown."
    data = cast("dict[str, object]", result)
    routed = cast("dict[str, int]", data.get("routed", {}))
    breakdown = ", ".join(f"{name}:{count}" for name, count in sorted(routed.items()))
    return (
        f"Replay {data.get('replay_status', 'unknown')} for target "
        f"{data.get('target', 'all')}: {data.get('event_count', 0)} event(s), "
        f"{data.get('skipped', 0)} skipped. Routed: {breakdown or 'none'}. "
        "Deterministic and read-only: no real external actions were performed."
    )
