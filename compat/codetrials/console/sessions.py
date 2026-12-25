"""Sessions summary model (Phase 7).

Summarizes source-free agent sessions from Sensor event-store traces and ADR sessions. Sessions are
grouped by session hash; risk buckets sort highest-first. No raw prompts, logs, diffs, paths, repo
names, or secrets — only categories, buckets, and hashes.
"""

from __future__ import annotations

from typing import cast

from codetrials.console.reasons import risk_rank

SESSION_FIELDS: tuple[str, ...] = (
    "session_hash",
    "trace_hashes",
    "agent_category",
    "source_systems",
    "tool_categories",
    "permission_categories",
    "data_labels",
    "risk_bucket",
    "privacy_decision",
    "gateway_decision",
    "adr_detection_count",
    "incident_links",
    "proof_links",
    "public_safe_summary",
)

Artifacts = dict[str, dict[str, object]]


def _events_from_store(store_text: object) -> list[dict[str, object]]:
    if not isinstance(store_text, str):
        return []
    import json

    events: list[dict[str, object]] = []
    for line in store_text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict):
            event = cast("dict[str, object]", record).get("event")
            if isinstance(event, dict):
                events.append(cast("dict[str, object]", event))
    return events


def _worst(buckets: list[str]) -> str:
    known = [b for b in buckets if b != "unknown"]
    if not known:
        return "unknown"
    return max(known, key=risk_rank)


def build_sessions(area_files: Artifacts, *, limit: int = 25) -> list[dict[str, object]]:
    """Build source-free session summaries from Sensor traces and ADR sessions."""
    sensor = area_files.get("sensor", {})
    events = _events_from_store(sensor.get("sensor-event-store.jsonl"))

    grouped: dict[str, dict[str, object]] = {}
    for event in events:
        session_hash = str(event.get("session_hash", "unknown"))
        entry = grouped.setdefault(session_hash, {
            "session_hash": session_hash,
            "trace_hashes": set(),
            "agent_category": str(event.get("agent_category", "unknown")),
            "source_systems": set(),
            "tool_categories": set(),
            "permission_categories": set(),
            "data_labels": set(),
            "risk_buckets": [],
            "gateway_decisions": set(),
        })
        cast("set[str]", entry["trace_hashes"]).add(str(event.get("trace_id", "")))
        cast("set[str]", entry["source_systems"]).add(str(event.get("source_system", "unknown")))
        cast("set[str]", entry["tool_categories"]).add(str(event.get("tool_category", "unknown")))
        cast("set[str]", entry["permission_categories"]).add(
            str(event.get("permission_category", "unknown")))
        labels = event.get("data_labels")
        if isinstance(labels, list):
            for label in cast("list[object]", labels):
                cast("set[str]", entry["data_labels"]).add(str(label))
        cast("list[str]", entry["risk_buckets"]).append(str(event.get("risk_bucket", "unknown")))
        cast("set[str]", entry["gateway_decisions"]).add(
            str(event.get("decision_category", "unknown")))

    privacy = sensor.get("privacy-check.json")
    privacy_decision = "accepted"
    if isinstance(privacy, dict):
        rejected = cast("dict[str, object]", privacy).get("rejected_count")
        if isinstance(rejected, int) and rejected > 0:
            privacy_decision = "rejected"

    sessions: list[dict[str, object]] = []
    for session_hash, entry in grouped.items():
        risk = _worst(cast("list[str]", entry["risk_buckets"]))
        sessions.append({
            "session_hash": session_hash,
            "trace_hashes": sorted(cast("set[str]", entry["trace_hashes"])),
            "agent_category": entry["agent_category"],
            "source_systems": sorted(cast("set[str]", entry["source_systems"])),
            "tool_categories": sorted(cast("set[str]", entry["tool_categories"])),
            "permission_categories": sorted(cast("set[str]", entry["permission_categories"])),
            "data_labels": sorted(cast("set[str]", entry["data_labels"])),
            "risk_bucket": risk,
            "privacy_decision": privacy_decision,
            "gateway_decision": _worst_decision(cast("set[str]", entry["gateway_decisions"])),
            "adr_detection_count": 0,
            "incident_links": [],
            "proof_links": _proof_links(area_files),
            "public_safe_summary": (
                f"{entry['agent_category']} session, risk {risk}, "
                f"{len(cast('set[str]', entry['tool_categories']))} tool categor(ies)"),
        })

    sessions.sort(key=lambda s: risk_rank(str(s["risk_bucket"])), reverse=True)
    return sessions[:limit]


def _worst_decision(decisions: set[str]) -> str:
    order = ["kill_session", "quarantine", "block", "approval_required", "warn", "allow", "unknown"]
    for decision in order:
        if decision in decisions:
            return decision
    return "unknown"


def _proof_links(area_files: Artifacts) -> list[str]:
    links: list[str] = []
    sensor_proof = area_files.get("sensor", {}).get("sensor-proof.json")
    if isinstance(sensor_proof, dict):
        proof_id = cast("dict[str, object]", sensor_proof).get("proof_id")
        if proof_id:
            links.append(str(proof_id))
    return links
