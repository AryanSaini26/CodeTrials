"""Buyer-ready runtime pilot reports."""

from __future__ import annotations

import html
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.pilot.health import PilotHealth, build_health
from codetrials.pilot.onboarding import onboarding_status
from codetrials.pilot.runtime_store import pilot_latest, public_safe

REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "deployment_status",
    "integration_status",
    "privacy_status",
    "telemetry_summary",
    "agent_activity_summary",
    "mcp_activity_summary",
    "ci_activity_summary",
    "gateway_feed_summary",
    "adr_feed_summary",
    "trust_feed_summary",
    "risk_findings",
    "recommended_next_steps",
    "limitations",
    "proof_verification",
)

FORBIDDEN_REPORT_TERMS: tuple[str, ...] = (
    "raw_prompt",
    "raw_log",
    "raw_diff",
    "source_code",
    "secret_value",
    "customer_identifier",
    "developer_identifier",
    "soc 2 certified",
    "iso certified",
    "guaranteed secure",
)


@dataclass(frozen=True, slots=True)
class PilotRuntimeReport:
    schema_version: str
    title: str
    state: str
    sections: dict[str, str]
    health: PilotHealth
    public_safe_summary: str

    def to_dict(self) -> dict[str, object]:
        return {
            "schema_version": self.schema_version,
            "title": self.title,
            "state": self.state,
            "sections": self.sections,
            "health": self.health.to_dict(),
            "public_safe_summary": self.public_safe_summary,
        }


def _json_payload(path: Path) -> dict[str, object] | None:
    try:
        payload: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    return cast(dict[str, object], payload)


def _count_events(path: Path, source: str | None = None) -> int:
    payload = _json_payload(path)
    if payload is None:
        return 0
    events = payload.get("events")
    if not isinstance(events, list):
        return 0
    event_items = cast(list[object], events)
    if source is None:
        return len(event_items)
    count = 0
    for event in event_items:
        if not isinstance(event, dict):
            continue
        event_map = cast(dict[str, object], event)
        if event_map.get("source_system") == source:
            count += 1
    return count


def _risk_summary(path: Path) -> str:
    payload = _json_payload(path)
    if payload is None:
        return "No normalized telemetry is available yet."
    events = payload.get("events")
    if not isinstance(events, list):
        return "Normalized telemetry exists but has no event list."
    event_items = cast(list[object], events)
    risks = Counter(
        str(cast(dict[str, object], event).get("risk_bucket", "unknown"))
        for event in event_items
        if isinstance(event, dict)
    )
    if not risks:
        return "No pilot risk events are present yet."
    return ", ".join(f"{risk}: {count}" for risk, count in sorted(risks.items()))


def _feed_status(path: Path, label: str) -> str:
    payload = _json_payload(path)
    if payload is None:
        return f"{label} feed/report is not generated yet."
    summary = payload.get("public_safe_summary")
    if isinstance(summary, str) and summary:
        return summary
    status = payload.get("status") or payload.get("state") or payload.get("kind")
    return f"{label} artifact present ({status})."


def _proof_status(latest: Path) -> str:
    proof = latest / "pilot-proof.json"
    payload = _json_payload(proof)
    if payload is None:
        return "No live pilot proof is available yet; run the pilot proof command after Phase 25."
    state = str(payload.get("state") or payload.get("status") or "unknown")
    if state == "pending":
        return "Pilot proof placeholder is present; live proof generation is still pending."
    return f"Pilot proof artifact is present with status `{state}`."


def _next_steps(health: PilotHealth) -> str:
    if health.blocking_issues:
        first = health.blocking_issues[0]
        return f"Fix blocking setup issue: {first.component}."
    if health.advisory_issues:
        names = ", ".join(issue.component for issue in health.advisory_issues[:3])
        return f"Complete advisory pilot evidence: {names}."
    return "Proceed with design-partner review and generate live proof artifacts."


def build_runtime_report(repo_root: Path) -> PilotRuntimeReport:
    """Build a source-free buyer-readable pilot report."""
    latest = pilot_latest(repo_root)
    health = build_health(repo_root)
    onboarding = onboarding_status(repo_root)
    normalized = latest / "normalized-telemetry.json"
    refresh = latest / "refresh-result.json"
    gateway = repo_root / "gateway-pilot-feed.json"
    adr = repo_root / "adr-pilot-feed.json"
    trust = repo_root / "trust-pilot-feed.json"
    sections = {
        "executive_summary": (
            f"Production Pilot Runtime is `{health.state}` with "
            f"{len(health.blocking_issues)} blocking and {len(health.advisory_issues)} advisory "
            "issue(s). The report is source-free and intended for security/platform review."
        ),
        "deployment_status": str(health.summary.get("latest", str(latest))),
        "integration_status": (
            f"Onboarding {onboarding['completed']}/{onboarding['total']} complete; "
            f"next section: {onboarding['next_section'] or 'none'}."
        ),
        "privacy_status": (
            "Source-free privacy profile: reports use buckets, counts, hashes, states, "
            "and reason summaries instead of raw prompts, logs, diffs, source, or secrets."
        ),
        "telemetry_summary": (
            f"{_count_events(normalized)} normalized event(s); risk buckets: "
            f"{_risk_summary(normalized)}"
        ),
        "agent_activity_summary": f"{_count_events(normalized, 'agent')} agent event(s).",
        "mcp_activity_summary": f"{_count_events(normalized, 'mcp')} MCP event(s).",
        "ci_activity_summary": f"{_count_events(normalized, 'ci')} CI event(s).",
        "gateway_feed_summary": _feed_status(gateway, "Gateway"),
        "adr_feed_summary": _feed_status(adr, "ADR"),
        "trust_feed_summary": _feed_status(trust, "Trust Center"),
        "risk_findings": (
            "Blocking: "
            + (", ".join(issue.component for issue in health.blocking_issues) or "none")
            + "; Advisory: "
            + (", ".join(issue.component for issue in health.advisory_issues) or "none")
        ),
        "recommended_next_steps": _next_steps(health),
        "limitations": (
            "This report is not a certification, legal opinion, penetration test, or production "
            "security guarantee. Worktrees and local files organize evidence; they are not a "
            "container sandbox for untrusted commands."
        ),
        "proof_verification": _proof_status(latest),
    }
    refresh_summary = _feed_status(refresh, "Refresh")
    sections["integration_status"] += f" Refresh: {refresh_summary}"
    report = PilotRuntimeReport(
        schema_version="2.7",
        title="CodeTrials Production Pilot Runtime report",
        state=health.state,
        sections=sections,
        health=health,
        public_safe_summary=(
            f"pilot runtime report {health.state}; {len(health.blocking_issues)} blocking "
            f"issue(s), {len(health.advisory_issues)} advisory issue(s)"
        ),
    )
    _assert_public_safe(report)
    return report


def _assert_public_safe(report: PilotRuntimeReport) -> None:
    payload = report.to_dict()
    text = json.dumps(payload, sort_keys=True, default=str).lower()
    found = [term for term in FORBIDDEN_REPORT_TERMS if term in text]
    if found:
        raise ValueError(f"pilot report contains forbidden term(s): {', '.join(found)}")
    if not public_safe(payload):  # pragma: no cover - defensive
        raise ValueError("pilot report contains forbidden private fields")


def render_runtime_report_markdown(report: PilotRuntimeReport) -> str:
    _assert_public_safe(report)
    lines = [
        f"# {report.title}",
        "",
        f"State: **{report.state}**",
        "",
    ]
    for section in REPORT_SECTIONS:
        heading = section.replace("_", " ").title()
        lines.extend([f"## {heading}", "", report.sections[section], ""])
    return "\n".join(lines)


def render_runtime_report_html(report: PilotRuntimeReport) -> str:
    _assert_public_safe(report)
    parts = [
        "<!doctype html><html><head><meta charset='utf-8'>",
        f"<title>{html.escape(report.title)}</title>",
        "</head><body>",
        f"<h1>{html.escape(report.title)}</h1>",
        f"<p><strong>State:</strong> {html.escape(report.state)}</p>",
    ]
    for section in REPORT_SECTIONS:
        heading = section.replace("_", " ").title()
        body = report.sections[section]
        parts.append(f"<h2 id='{html.escape(section)}'>{html.escape(heading)}</h2>")
        parts.append(f"<p>{html.escape(body)}</p>")
    parts.append("</body></html>\n")
    return "".join(parts)


def write_runtime_report(repo_root: Path, out: Path, *, fmt: str = "html") -> PilotRuntimeReport:
    report = build_runtime_report(repo_root)
    out.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "html":
        out.write_text(render_runtime_report_html(report), encoding="utf-8")
    elif fmt == "markdown":
        out.write_text(render_runtime_report_markdown(report), encoding="utf-8")
    else:
        raise ValueError("runtime pilot report format must be html or markdown")
    return report
