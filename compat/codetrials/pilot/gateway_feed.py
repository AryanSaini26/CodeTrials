"""Gateway-compatible feed adapter for source-free pilot telemetry."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import cast

from codetrials.gateway.common import hash_obj, make_id
from codetrials.gateway.reasons import DATA_LABELS, NETWORK_TOOL_CATEGORIES, PERMISSION_CATEGORIES
from codetrials.pilot.privacy import build_policy, check_telemetry
from codetrials.pilot.runtime_store import public_safe
from codetrials.pilot.telemetry_normalizer import load_normalized, validate_normalized

SCHEMA_VERSION = "2.7"
_SECRET_LABELS = frozenset({"secret_like", "credential_like"})
_SENSITIVE_LABELS = frozenset({
    "customer_sensitive",
    "production_sensitive",
    "payment_sensitive",
    "auth_sensitive",
    "incident_sensitive",
    "source_sensitive",
})


def _safe_label(value: object, *, fallback: str = "unknown_sensitive") -> str:
    label = str(value)
    return label if label in DATA_LABELS else fallback


def _input_label(event: dict[str, object]) -> str:
    labels = event.get("data_labels")
    if isinstance(labels, list):
        for raw in cast(list[object], labels):
            label = _safe_label(raw, fallback="")
            if label:
                return label
    return "unknown_sensitive"


def _permission(event: dict[str, object]) -> str:
    permission = str(event.get("permission_category", "unknown"))
    return permission if permission in PERMISSION_CATEGORIES else "unknown"


def _call_category(event: dict[str, object]) -> str:
    category = str(event.get("event_category", "unknown"))
    if category == "mcp_tool_call":
        return "mcp_tool_call"
    if category == "github_event":
        return "github_event"
    if category == "ci_event":
        return "ci_event"
    if category == "agent_session":
        return "agent_session"
    return "unknown"


def _decision(
    *,
    call_category: str,
    tool_category: str,
    permission: str,
    input_label: str,
    risk_bucket: str,
    decision_category: str,
) -> tuple[str, tuple[str, ...]]:
    reasons: list[str] = []
    if call_category == "unknown" or permission == "unknown":
        reasons.append("GATEWAY_PILOT_UNKNOWN_EVENT")
        return "gateway_insufficient_context", tuple(reasons)
    if decision_category in {"blocked", "block", "denied"}:
        reasons.append("GATEWAY_PILOT_SOURCE_BLOCKED")
        return "gateway_block", tuple(reasons)
    if tool_category in NETWORK_TOOL_CATEGORIES and input_label in _SECRET_LABELS:
        reasons.append("GATEWAY_SECRET_TO_NETWORK_BLOCKED")
        return "gateway_dataflow_blocked", tuple(reasons)
    if tool_category in NETWORK_TOOL_CATEGORIES and input_label in _SENSITIVE_LABELS:
        reasons.append("GATEWAY_SENSITIVE_DATA_TO_NETWORK_REVIEW")
        return "gateway_require_approval", tuple(reasons)
    if risk_bucket in {"critical", "high"}:
        reasons.append("GATEWAY_PILOT_HIGH_RISK")
        return "gateway_require_approval", tuple(reasons)
    reasons.append("GATEWAY_PILOT_SOURCE_FREE_ALLOW")
    return "gateway_allow", tuple(reasons)


def _record(event: dict[str, object]) -> dict[str, object]:
    event_id = str(event.get("event_id", "unknown"))
    call_category = _call_category(event)
    tool_category = str(event.get("tool_category", "unknown"))
    permission = _permission(event)
    input_label = _input_label(event)
    risk_bucket = str(event.get("risk_bucket", "unknown"))
    decision_category = str(event.get("decision_category", "unknown"))
    decision, reasons = _decision(
        call_category=call_category,
        tool_category=tool_category,
        permission=permission,
        input_label=input_label,
        risk_bucket=risk_bucket,
        decision_category=decision_category,
    )
    data_labels = event.get("data_labels")
    labels = [
        _safe_label(raw) for raw in cast(list[object], data_labels)
    ] if isinstance(data_labels, list) else []
    record: dict[str, object] = {
        "call_id": make_id("ctpilotcall", [event_id, call_category, permission]),
        "event_id": event_id,
        "source_system": str(event.get("source_system", "unknown")),
        "event_category": str(event.get("event_category", "unknown")),
        "gateway_call_category": call_category,
        "tool_category": tool_category,
        "permission_category": permission,
        "credential_scope_bucket": permission,
        "input_label": input_label,
        "output_label": "unknown_sensitive",
        "data_labels": labels,
        "decision": decision,
        "reason_codes": list(reasons),
        "risk_bucket": risk_bucket,
        "artifact_hash": str(event.get("artifact_hash", hash_obj(event))),
        "public_safe_summary": (
            f"{call_category}: {decision} for {permission} with {input_label} data"),
    }
    return record


def build_gateway_feed(source: Path, out: Path) -> dict[str, object]:
    """Build and write a Gateway-compatible feed from normalized pilot telemetry."""
    document = load_normalized(source)
    errors = validate_normalized(document)
    if errors:
        raise ValueError("; ".join(errors))
    privacy = check_telemetry(document, build_policy("source-free"))
    if not privacy["valid"]:
        raise ValueError("normalized telemetry failed source-free privacy policy")
    events = cast(list[dict[str, object]], document.get("events", []) or [])
    calls = [_record(event) for event in events]
    decision_counts = Counter(str(call["decision"]) for call in calls)
    category_counts = Counter(str(call["gateway_call_category"]) for call in calls)
    feed: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "kind": "gateway_pilot_feed",
        "source": "pilot_normalized_telemetry",
        "source_artifact_hash": hash_obj(document),
        "call_count": len(calls),
        "decision_counts": dict(sorted(decision_counts.items())),
        "gateway_call_category_counts": dict(sorted(category_counts.items())),
        "calls": calls,
        "privacy": (
            "source-free; categories, permission buckets, labels, hashes, and decisions only"),
        "public_safe_summary": (
            f"Gateway pilot feed generated for {len(calls)} source-free call record(s)"),
    }
    if not public_safe(feed):  # pragma: no cover - defensive
        raise ValueError("gateway pilot feed contains forbidden private fields")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(feed, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return feed


def explain_gateway_feed(feed: dict[str, object]) -> str:
    calls = cast(list[dict[str, object]], feed.get("calls", []) or [])
    lines = [
        "# Gateway pilot feed",
        "",
        f"Calls: {feed.get('call_count', 0)}",
        f"Decisions: {feed.get('decision_counts', {})}",
        "",
        "Mapped calls:",
    ]
    for call in calls:
        lines.append(
            f"- {call.get('gateway_call_category', 'unknown')}: "
            f"{call.get('decision', 'unknown')} "
            f"({call.get('permission_category', 'unknown')}, "
            f"{call.get('input_label', 'unknown_sensitive')})")
    return "\n".join(lines) + "\n"
