"""Human-readable incident forensics reports."""

from __future__ import annotations

import html
from collections.abc import Callable
from pathlib import Path

from codetrials.risk.secrets import scan_and_redact


class IncidentReportError(ValueError):
    """Raised when an incident report cannot be generated."""


def write_incident_report(
    repo_root: Path,
    incident_id: str,
    out: Path,
    *,
    format_: str = "html",
) -> Path:
    """Write an incident report as HTML or Markdown."""
    if format_ == "html":
        text = render_incident_report_html(repo_root, incident_id)
    elif format_ == "markdown":
        text = render_incident_report_markdown(repo_root, incident_id)
    else:
        raise IncidentReportError("--format must be html or markdown")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def render_incident_report_html(repo_root: Path, incident_id: str = "latest") -> str:
    markdown = render_incident_report_markdown(repo_root, incident_id)
    return _markdown_to_html(markdown)


def render_incident_report_markdown(repo_root: Path, incident_id: str = "latest") -> str:
    """Render a public-safe incident forensics report."""
    from codetrials.incident.proof import verify_incident_proof
    from codetrials.incident.store import (
        load_attribution,
        load_causal_graph,
        load_failure_classification,
        load_followups,
        load_impact,
        load_incident_proof,
        load_incident_signal,
        load_incident_timeline,
        load_policy_update_plan,
        load_postmortem,
        load_recovery_plan,
        load_recovery_verification,
        load_release_linkage,
    )

    signal = _required(lambda: load_incident_signal(repo_root, incident_id), "incident signal")
    linkage = _optional(lambda: load_release_linkage(repo_root, incident_id))
    timeline = _optional(lambda: load_incident_timeline(repo_root, incident_id))
    graph = _optional(lambda: load_causal_graph(repo_root, incident_id))
    attribution = _optional(lambda: load_attribution(repo_root, incident_id))
    classification = _optional(lambda: load_failure_classification(repo_root, incident_id))
    impact = _optional(lambda: load_impact(repo_root, incident_id))
    recovery_plan = _optional(lambda: load_recovery_plan(repo_root, incident_id))
    recovery_verification = _optional(lambda: load_recovery_verification(repo_root, incident_id))
    postmortem = _optional(lambda: load_postmortem(repo_root, incident_id))
    followups = _optional(lambda: load_followups(repo_root, incident_id))
    policy_update = _optional(lambda: load_policy_update_plan(repo_root, incident_id))
    proof = _optional(lambda: load_incident_proof(repo_root, incident_id))
    proof_verification = verify_incident_proof(proof, repo_root=repo_root) if proof else None

    lines: list[str] = [
        "# CodeTrials Incident Forensics Report",
        "",
        "## Incident summary",
        f"- Incident: {_safe(signal.incident_id)}",
        f"- Status: {_safe(signal.status)}",
        f"- Severity: {_safe(signal.severity)}",
        f"- Started: {_safe(signal.started_at)}",
        f"- Detected: {_safe(signal.detected_at)}",
        f"- Services: {_join(signal.affected_service_categories)}",
        f"- Signals: {_join(signal.signal_categories)}",
        f"- Summary: {_safe(signal.public_safe_summary)}",
        "",
        "## Severity and impact buckets",
    ]
    if impact is None:
        lines.append("- Impact artifact unavailable.")
    else:
        lines.extend(
            [
                f"- Severity bucket: {_safe(impact.severity_bucket)}",
                f"- User-visible: {_safe(impact.user_visible)}",
                f"- Duration: {_safe(impact.duration_bucket)}",
                f"- Service category: {_safe(impact.service_category)}",
                f"- Route category: {_safe(impact.route_category)}",
                f"- Error-rate bucket: {_safe(impact.error_rate_bucket)}",
                f"- Latency bucket: {_safe(impact.latency_bucket)}",
                f"- Customer impact: {_safe(impact.customer_impact_bucket)}",
                f"- Revenue impact: {_safe(impact.revenue_impact_bucket)}",
                f"- Security impact: {_safe(impact.security_impact_bucket)}",
                f"- Compliance impact: {_safe(impact.compliance_impact_bucket)}",
            ]
        )

    lines.extend(["", "## Linked release"])
    if linkage is None:
        lines.append("- Release linkage unavailable.")
    else:
        lines.extend(
            [
                f"- Status: {_safe(linkage.status)}",
                f"- Linked release: {_safe(linkage.linked_release_id or 'none')}",
            ]
        )
        for candidate in linkage.candidates[:3]:
            lines.append(
                "- Candidate "
                f"{_safe(candidate.release_id)}: {_safe(candidate.decision)} "
                f"(score {candidate.score}; signals {_join(candidate.evidence_signals)})"
            )

    lines.extend(["", "## AI-change attribution"])
    if attribution is None:
        lines.append("- Attribution unavailable.")
    else:
        lines.extend(
            [
                f"- Classification: {_safe(attribution.classification)}",
                f"- Confidence: {_safe(attribution.confidence)}",
                f"- Release candidate: {_safe(attribution.release_candidate_id or 'none')}",
                f"- Reason codes: {_join(attribution.reason_codes)}",
            ]
        )

    lines.extend(["", "## Timeline"])
    if timeline is None:
        lines.append("- Timeline unavailable.")
    else:
        for event in timeline.events:
            lines.append(
                f"- {_safe(event.timestamp)} · {_safe(event.category)}/"
                f"{_safe(event.source)}: {_safe(event.public_safe_summary)}"
            )

    lines.extend(["", "## Causal graph summary"])
    if graph is None:
        lines.append("- Causal graph unavailable.")
    else:
        node_kinds = sorted({node.kind for node in graph.nodes})
        lines.extend(
            [
                f"- Nodes: {len(graph.nodes)}",
                f"- Edges: {len(graph.edges)}",
                f"- Node kinds: {_join(node_kinds)}",
            ]
        )

    lines.extend(["", "## Failure classification"])
    if classification is None:
        lines.append("- Failure classification unavailable.")
    else:
        lines.extend(
            [
                f"- Primary category: {_safe(classification.primary_category)}",
                f"- Categories: {_join(classification.categories)}",
                f"- Confidence: {_safe(classification.confidence)}",
                f"- Reason codes: {_join(classification.reason_codes)}",
            ]
        )

    lines.extend(["", "## Recovery plan"])
    if recovery_plan is None:
        lines.append("- Recovery plan unavailable.")
    else:
        lines.extend(
            [
                f"- Recommended option: {_safe(recovery_plan.recommended_option)}",
                f"- Requires confirmation: {recovery_plan.requires_confirmation}",
                f"- Requires approval: {recovery_plan.requires_approval}",
                f"- Alternatives: {_join(recovery_plan.alternatives)}",
            ]
        )
        lines.extend(f"- Step: {_safe(step)}" for step in recovery_plan.steps)

    lines.extend(["", "## Recovery verification"])
    if recovery_verification is None:
        lines.append("- Recovery verification unavailable.")
    else:
        lines.extend(
            [
                f"- Status: {_safe(recovery_verification.status)}",
                f"- Decision: {_safe(recovery_verification.decision)}",
                f"- Recovered: {recovery_verification.recovered}",
                f"- Blocking: {recovery_verification.blocking}",
                f"- Signals: {_join(recovery_verification.verification_signals)}",
                f"- Blocking reasons: {_join(recovery_verification.blocking_reasons)}",
            ]
        )

    lines.extend(["", "## Follow-up actions"])
    if followups is None:
        lines.append("- Follow-up artifact unavailable.")
    else:
        for task in followups.tasks:
            lines.append(
                f"- [{_safe(task.priority)}] {_safe(task.category)}: "
                f"{_safe(task.title)} ({_safe(task.owner_route)})"
            )

    lines.extend(["", "## Policy update plan"])
    if policy_update is None:
        lines.append("- Policy update plan unavailable.")
    else:
        for update in policy_update.updates:
            lines.append(
                f"- {_safe(update.target)}: {_safe(update.action)} "
                f"({_join(update.reason_codes)})"
            )

    lines.extend(["", "## Proof verification"])
    if proof is None or proof_verification is None:
        lines.append("- Incident proof unavailable.")
    else:
        lines.extend(
            [
                f"- Proof: {_safe(proof.proof_id)}",
                f"- Decision: {_safe(proof.decision)}",
                f"- Signature and hashes: {'verified' if proof_verification.valid else 'INVALID'}",
                f"- Problems: {_join(proof_verification.errors)}",
            ]
        )

    lines.extend(["", "## Postmortem excerpt"])
    if postmortem is None:
        lines.append("- Postmortem draft unavailable.")
    else:
        excerpt = [
            line
            for line in postmortem.splitlines()
            if line.startswith("## ") or line.startswith("- ")
        ][:12]
        lines.extend(_safe(line) for line in excerpt)

    lines.extend(["", "## Limitations"])
    limitations = _limitations(
        attribution=attribution.limitations if attribution else (),
        classification=classification.limitations if classification else (),
        impact=impact.limitations if impact else (),
        recovery_plan=recovery_plan.limitations if recovery_plan else (),
        recovery_verification=recovery_verification.limitations
        if recovery_verification
        else (),
        followups=followups.limitations if followups else (),
        policy_update=policy_update.limitations if policy_update else (),
    )
    lines.extend(f"- {_safe(item)}" for item in limitations)
    lines.append("")
    return "\n".join(lines)


def _required[T](loader: Callable[[], T], name: str) -> T:
    try:
        return loader()
    except (OSError, ValueError) as error:
        raise IncidentReportError(f"cannot load {name}: {error}") from error


def _optional[T](loader: Callable[[], T]) -> T | None:
    try:
        return loader()
    except (OSError, ValueError):
        return None


def _join(values: tuple[str, ...] | list[str]) -> str:
    return ", ".join(_safe(value) for value in values) or "none"


def _safe(value: object) -> str:
    return scan_and_redact(str(value), "incident.report").text


def _limitations(**groups: tuple[str, ...]) -> tuple[str, ...]:
    values: list[str] = []
    for items in groups.values():
        values.extend(items)
    if not values:
        values.append("Report generated from the currently available local incident artifacts.")
    values.append("CodeTrials reports public-safe categories and hashes, not private raw evidence.")
    return tuple(dict.fromkeys(values))


def _markdown_to_html(markdown: str) -> str:
    body: list[str] = []
    in_list = False
    for raw_line in markdown.splitlines():
        line = raw_line.strip()
        if not line:
            if in_list:
                body.append("</ul>")
                in_list = False
            continue
        if line.startswith("# "):
            if in_list:
                body.append("</ul>")
                in_list = False
            body.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            if in_list:
                body.append("</ul>")
                in_list = False
            body.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("- "):
            if not in_list:
                body.append("<ul>")
                in_list = True
            body.append(f"<li>{html.escape(line[2:])}</li>")
        else:
            if in_list:
                body.append("</ul>")
                in_list = False
            body.append(f"<p>{html.escape(line)}</p>")
    if in_list:
        body.append("</ul>")
    return (
        "<!doctype html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        "<title>CodeTrials Incident Forensics Report</title>\n"
        "<style>"
        "body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;max-width:980px;"
        "margin:2rem auto;padding:0 1rem;line-height:1.5}"
        "h1,h2{color:#172033}li{margin:.25rem 0}code{background:#f4f4f5;padding:.1rem .25rem}"
        "</style>\n"
        "</head>\n<body>\n<main>\n"
        + "\n".join(body)
        + "\n</main>\n</body>\n</html>\n"
    )
