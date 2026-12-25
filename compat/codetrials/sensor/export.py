"""Telemetry exporters (Phase 11).

Maps canonical source-free traces onto common observability/security formats: OTLP-style JSON,
JSONL, Splunk HEC, Elastic bulk, Sigma-style detection rules, and Markdown. Every exporter runs the
privacy check first and emits only source-free fields (categories, buckets, hashes, labels,
timestamps).
"""

from __future__ import annotations

import json
from typing import cast

from codetrials.sensor.common import find_forbidden_keys, sha
from codetrials.sensor.reasons import EXPORT_FORMATS

_FORMAT_ALIASES: dict[str, str] = {
    "otlp-json": "otlp_json",
    "otlp": "otlp_json",
    "splunk-hec": "splunk_hec",
    "splunk": "splunk_hec",
}


class SensorExportError(ValueError):
    pass


def _canonicalize_format(fmt: str) -> str:
    resolved = _FORMAT_ALIASES.get(fmt, fmt).replace("-", "_")
    if resolved not in EXPORT_FORMATS:
        raise SensorExportError(f"unsupported export format: {fmt}")
    return resolved


def _attributes(event: dict[str, object]) -> list[dict[str, object]]:
    keys = (
        "source_system", "event_category", "agent_category", "tool_category", "server_category",
        "permission_category", "credential_scope_category", "decision_category", "risk_bucket",
    )
    return [{"key": key, "value": {"stringValue": str(event.get(key, "unknown"))}} for key in keys]


def _span(event: dict[str, object]) -> dict[str, object]:
    trace = str(event.get("trace_id", "cttrace_unknown"))
    return {
        "traceId": sha(trace)[:32],
        "spanId": sha(str(event.get("event_id", "")))[:16],
        "name": str(event.get("event_category", "unknown")),
        "startTimeUnixNano": "0",
        "endTimeUnixNano": "0",
        "attributes": _attributes(event),
    }


def _otlp_json(events: list[dict[str, object]]) -> dict[str, object]:
    return {
        "resourceSpans": [{
            "resource": {"attributes": [
                {"key": "service.name", "value": {"stringValue": "codetrials-sensor"}}]},
            "scopeSpans": [{
                "scope": {"name": "codetrials.sensor", "version": "2.8"},
                "spans": [_span(event) for event in events],
            }],
        }],
    }


def _splunk_hec(events: list[dict[str, object]]) -> list[dict[str, object]]:
    return [{
        "time": 0,
        "sourcetype": "codetrials:sensor",
        "source": "codetrials-agent-telemetry",
        "event": event,
    } for event in events]


def _elastic(events: list[dict[str, object]]) -> str:
    lines: list[str] = []
    for event in events:
        lines.append(json.dumps({"index": {"_index": "codetrials-sensor"}}))
        lines.append(json.dumps(event, sort_keys=True))
    return "\n".join(lines) + ("\n" if lines else "")


def _sigma(events: list[dict[str, object]]) -> str:
    risky = [e for e in events if e.get("risk_bucket") in ("high", "critical")]
    categories = sorted({str(e.get("event_category")) for e in risky}) or ["unknown"]
    lines = [
        "title: CodeTrials source-free high-risk agent telemetry",
        "id: codetrials-sensor-high-risk",
        "status: experimental",
        "description: >-",
        "  Detects high/critical-risk AI-agent telemetry events captured by the CodeTrials",
        "  source-free sensor runtime. Categories only; no raw content.",
        "logsource:",
        "  product: codetrials",
        "  service: sensor",
        "detection:",
        "  selection:",
        "    risk_bucket:",
        "      - high",
        "      - critical",
        "    event_category:",
    ]
    lines.extend(f"      - {category}" for category in categories)
    lines.extend(["  condition: selection", "level: high"])
    return "\n".join(lines) + "\n"


def _markdown(events: list[dict[str, object]]) -> str:
    lines = [
        "# CodeTrials sensor telemetry export",
        "",
        f"{len(events)} source-free event(s). Categories, buckets, and hashes only.",
        "",
        "| Source | Event | Tool | Permission | Risk |",
        "| --- | --- | --- | --- | --- |",
    ]
    for event in events:
        lines.append(
            f"| {event.get('source_system')} | {event.get('event_category')} | "
            f"{event.get('tool_category')} | {event.get('permission_category')} | "
            f"{event.get('risk_bucket')} |")
    return "\n".join(lines) + "\n"


def export_events(
    events: list[dict[str, object]], fmt: str, *, policy_text: str | None = None,
) -> tuple[str, dict[str, object]]:
    """Export events in the given format. Returns ``(rendered_text, metadata)``.

    Runs the privacy check first; raises if any event carries forbidden content.
    """
    from codetrials.sensor.privacy import check_privacy

    resolved = _canonicalize_format(fmt)
    privacy = check_privacy(cast("list[object]", events), policy_text)
    if privacy["rejected_count"]:
        raise SensorExportError(
            f"refusing to export: {privacy['rejected_count']} event(s) failed the privacy check")
    for event in events:
        if find_forbidden_keys(event):
            raise SensorExportError("refusing to export: forbidden keys present")

    if resolved == "otlp_json":
        text = json.dumps(_otlp_json(events), indent=2) + "\n"
    elif resolved == "jsonl":
        text = "".join(json.dumps(e, sort_keys=True) + "\n" for e in events)
    elif resolved == "splunk_hec":
        text = json.dumps(_splunk_hec(events), indent=2) + "\n"
    elif resolved == "elastic":
        text = _elastic(events)
    elif resolved == "sigma":
        text = _sigma(events)
    else:  # markdown
        text = _markdown(events)

    metadata: dict[str, object] = {
        "format": resolved,
        "event_count": len(events),
        "state": "sensor_export_ready",
        "reason_code": "SENSOR_EXPORT_READY",
        "export_hash": sha(text),
    }
    return text, metadata


def validate_export(text: str, fmt: str) -> bool:
    """Validate an export against a minimal local schema for its format."""
    try:
        resolved = _canonicalize_format(fmt)
    except SensorExportError:
        return False
    try:
        if resolved == "otlp_json":
            data = json.loads(text)
            return isinstance(data, dict) and "resourceSpans" in data
        if resolved == "jsonl":
            return all(isinstance(json.loads(line), dict) for line in text.splitlines() if line)
        if resolved == "splunk_hec":
            data = json.loads(text)
            return isinstance(data, list) and all(
                isinstance(item, dict) and "event" in item
                for item in cast("list[object]", data))
        if resolved == "elastic":
            return all(json.loads(line) is not None for line in text.splitlines() if line)
        if resolved == "sigma":
            return "detection:" in text and "condition:" in text
        return text.startswith("# CodeTrials sensor telemetry export")
    except (json.JSONDecodeError, ValueError):
        return False
