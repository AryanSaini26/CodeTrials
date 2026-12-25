"""Sensor report (Phase 18).

Builds a buyer-ready technical report of the sensor runtime state: telemetry sources, privacy
status, event summary, per-source summaries, event-store integrity, exports, replay, feeds,
reliability, limitations, and proof verification. Public-safe: categories, buckets, hashes, and
reason codes only.
"""

from __future__ import annotations

import html
from typing import cast

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "telemetry_sources",
    "privacy_status",
    "event_summary",
    "github_summary",
    "mcp_summary",
    "ci_summary",
    "local_agent_summary",
    "event_store_integrity",
    "export_summary",
    "replay_summary",
    "downstream_feed_summary",
    "reliability_summary",
    "limitations",
    "proof_verification",
    "recommended_next_steps",
)


def _count(payload: object) -> int:
    if isinstance(payload, dict):
        value = cast("dict[str, object]", payload).get("event_count")
        if isinstance(value, int):
            return value
    return 0


def build_report_data(artifacts: dict[str, object], *, proof_valid: bool | None = None,
                      ) -> dict[str, object]:
    """Assemble public-safe report data from stored artifacts."""
    privacy = artifacts.get("privacy-check.json")
    rejected = 0
    accepted = 0
    if isinstance(privacy, dict):
        privacy_dict = cast("dict[str, object]", privacy)
        rejected_value = privacy_dict.get("rejected_count", 0)
        accepted_value = privacy_dict.get("accepted", 0)
        rejected = rejected_value if isinstance(rejected_value, int) else 0
        accepted = accepted_value if isinstance(accepted_value, int) else 0
    store = artifacts.get("sensor-event-store.jsonl")
    store_entries = len([line for line in store.splitlines() if line.strip()]) if isinstance(
        store, str) else 0
    replay = artifacts.get("replay-result.json")
    replay_status = "unknown"
    if isinstance(replay, dict):
        replay_status = str(cast("dict[str, object]", replay).get("replay_status", "unknown"))
    sources = {
        name: _count(artifacts.get(f"{name}-events.json"))
        for name in ("github", "mcp", "ci")
    }
    sources["local_agent"] = _count(artifacts.get("local-agent-events.json"))
    return {
        "executive_summary": (
            "CodeTrials captured privacy-preserving telemetry from AI coding agents and their "
            "tools, normalized it into canonical source-free traces, and proved it."),
        "telemetry_sources": sources,
        "privacy_status": {"accepted": accepted, "rejected": rejected,
                           "mode": "source_free"},
        "event_summary": {"total_ingested": sum(sources.values())},
        "event_store_integrity": {"entries": store_entries},
        "export_summary": {"formats": ["otlp_json", "jsonl", "splunk_hec", "elastic", "sigma",
                                       "markdown"]},
        "replay_summary": {"status": replay_status},
        "reliability_summary": {"mode": "local_demo"},
        "limitations": [
            "Fixture/local demo data only; not production or customer telemetry.",
            "Observe-first: the sensor never auto-blocks, kills, or quarantines real actions.",
            "Source-free: no source code, prompts, diffs, logs, secrets, paths, or repo names.",
        ],
        "proof_verification": {"valid": proof_valid},
        "recommended_next_steps": [
            "Wire GitHub webhooks, MCP telemetry, and CI events to the sensor runtime.",
            "Export traces to your SIEM (Splunk/Elastic) and replay through Gateway/ADR/Trust.",
        ],
    }


def render_markdown(data: dict[str, object]) -> str:
    lines = ["# CodeTrials sensor report", ""]
    lines.append(str(data.get("executive_summary", "")))
    lines.append("")
    sources = cast("dict[str, int]", data.get("telemetry_sources", {}))
    lines.append("## Telemetry sources")
    for name, count in sorted(sources.items()):
        lines.append(f"- {name}: {count} event(s)")
    privacy = cast("dict[str, object]", data.get("privacy_status", {}))
    lines.extend((
        "", "## Privacy status",
        f"- accepted: {privacy.get('accepted', 0)}",
        f"- rejected: {privacy.get('rejected', 0)}",
        f"- mode: {privacy.get('mode', 'source_free')}",
        "",
    ))
    integrity = cast("dict[str, object]", data.get("event_store_integrity", {}))
    replay = cast("dict[str, object]", data.get("replay_summary", {}))
    lines.extend((
        "## Event store integrity",
        f"- entries: {integrity.get('entries', 0)}",
        "", "## Replay",
        f"- status: {replay.get('status', 'unknown')}",
        "", "## Limitations",
    ))
    for item in cast("list[str]", data.get("limitations", [])):
        lines.append(f"- {item}")
    proof = cast("dict[str, object]", data.get("proof_verification", {}))
    lines.extend(("", "## Proof verification", f"- valid: {proof.get('valid')}", ""))
    return "\n".join(lines) + "\n"


def render_html(data: dict[str, object]) -> str:
    sources = cast("dict[str, int]", data.get("telemetry_sources", {}))
    source_rows = "".join(
        f"<tr><td>{html.escape(name)}</td><td>{count}</td></tr>"
        for name, count in sorted(sources.items()))
    limitations = "".join(
        f"<li>{html.escape(item)}</li>" for item in cast("list[str]", data.get("limitations", [])))
    privacy = cast("dict[str, object]", data.get("privacy_status", {}))
    proof = cast("dict[str, object]", data.get("proof_verification", {}))
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials sensor report</title></head><body>"
        "<h1>CodeTrials sensor report</h1>"
        f"<p>{html.escape(str(data.get('executive_summary', '')))}</p>"
        "<h2>Telemetry sources</h2>"
        "<table border='1' cellpadding='6'><tr><th>Source</th><th>Events</th></tr>"
        f"{source_rows}</table>"
        f"<h2>Privacy status</h2><p>accepted {privacy.get('accepted', 0)}, "
        f"rejected {privacy.get('rejected', 0)} (mode {privacy.get('mode', 'source_free')})</p>"
        f"<h2>Proof verification</h2><p>valid: {proof.get('valid')}</p>"
        f"<h2>Limitations</h2><ul>{limitations}</ul>"
        "<p><em>Source-free, observe-first, local demo. Categories, buckets, and hashes only.</em>"
        "</p></body></html>\n"
    )
