"""Blameless, privacy-safe incident postmortem drafts."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from codetrials.incident.attribution import IncidentAttribution
from codetrials.incident.failure import IncidentFailureClassification
from codetrials.incident.impact import IncidentImpact
from codetrials.incident.model import IncidentSignal
from codetrials.incident.recovery import IncidentRecoveryPlan
from codetrials.incident.recovery_verification import IncidentRecoveryVerification
from codetrials.incident.timeline import IncidentTimeline
from codetrials.risk.secrets import scan_and_redact

POSTMORTEM_SECTIONS: tuple[str, ...] = (
    "summary",
    "impact",
    "timeline",
    "detection",
    "root cause hypothesis",
    "contributing factors",
    "what went well",
    "what went wrong",
    "where we got lucky",
    "recovery actions",
    "follow-up actions",
    "policy updates",
    "validation updates",
    "monitoring updates",
    "owner routes",
    "evidence links",
    "limitations",
)

_FORBIDDEN_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\braw\s+logs?\b", re.IGNORECASE),
    re.compile(r"\bstack\s+trace\b", re.IGNORECASE),
    re.compile(r"\bcustomer\s+(?:data|email|emails|name|names|id|ids|record|records)\b", re.I),
    re.compile(r"\bpayment\s+(?:data|card|cards|token|tokens|pan)\b", re.IGNORECASE),
    re.compile(r"\b(?:session|auth|access)\s+token\b", re.IGNORECASE),
    re.compile(r"https?://", re.IGNORECASE),
    re.compile(r"/users?/", re.IGNORECASE),
    re.compile(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}"),
)

_BLAMEFUL_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bblame(?:d|s)?\b", re.IGNORECASE),
    re.compile(r"\bat fault\b", re.IGNORECASE),
    re.compile(r"\bnegligent\b", re.IGNORECASE),
    re.compile(r"\bcareless\b", re.IGNORECASE),
    re.compile(r"\bincompetent\b", re.IGNORECASE),
    re.compile(r"\bwho broke\b", re.IGNORECASE),
)


class IncidentPostmortemError(ValueError):
    """Raised when a postmortem cannot be generated or validated."""


@dataclass(frozen=True, slots=True)
class PostmortemValidation:
    valid: bool
    problems: tuple[str, ...]


def generate_postmortem(
    signal: IncidentSignal,
    *,
    timeline: IncidentTimeline | None = None,
    attribution: IncidentAttribution | None = None,
    classification: IncidentFailureClassification | None = None,
    impact: IncidentImpact | None = None,
    recovery_plan: IncidentRecoveryPlan | None = None,
    recovery_verification: IncidentRecoveryVerification | None = None,
) -> str:
    confidence = attribution.confidence if attribution is not None else "none"
    attribution_text = attribution.classification if attribution is not None else "not assessed"
    failure = classification.primary_category if classification is not None else "unknown"
    severity = impact.severity_bucket if impact is not None else signal.severity
    recovered = (
        recovery_verification.status
        if recovery_verification is not None
        else "not yet verified"
    )
    lines = [
        "# CodeTrials incident postmortem draft",
        "",
        "## Summary",
        f"- Incident ID: `{signal.incident_id}`",
        f"- Status: `{signal.status}`",
        f"- Failure mode: `{failure}`",
        f"- AI-change attribution: `{attribution_text}` with `{confidence}` confidence.",
        "- Causal language in this draft is hypothesis-based unless fixture evidence confirms it.",
        "",
        "## Impact",
        f"- Severity bucket: `{severity}`",
        f"- Service category: `{impact.service_category if impact else _first_category(signal)}`",
        f"- Route category: `{impact.route_category if impact else 'unknown'}`",
        f"- Customer impact bucket: `{impact.customer_impact_bucket if impact else 'unknown'}`",
        "",
        "## Timeline",
    ]
    if timeline is not None and timeline.events:
        lines.extend(
            f"- `{event.timestamp}` `{event.category}`: {event.public_safe_summary}"
            for event in timeline.events
        )
    else:
        lines.append("- Timeline evidence was not available in the local incident record.")
    lines.extend(
        [
            "",
            "## Detection",
            f"- Signal categories: `{', '.join(signal.signal_categories)}`",
            f"- Telemetry buckets: `{', '.join(signal.telemetry_buckets) or 'none'}`",
            "",
            "## Root Cause Hypothesis",
            f"- Current hypothesis: `{failure}` contributed to the incident category.",
            f"- Confidence level: `{confidence}`.",
            "- This remains a hypothesis until independently verified by the owning team.",
            "",
            "## Contributing Factors",
            f"- Failure categories: `{_categories(classification)}`",
            f"- Impact buckets: `{_impact_buckets(impact)}`",
            "",
            "## What Went Well",
            "- The incident was represented using public-safe categories and evidence hashes.",
            "- Recovery planning preserved explicit approval and confirmation boundaries.",
            "",
            "## What Went Wrong",
            "- The current evidence indicates a control, validation, monitor, "
            "or release gap may exist.",
            "- Follow-up work should target the gap category instead of individuals.",
            "",
            "## Where We Got Lucky",
            "- Local fixture evidence kept the analysis reproducible without private "
            "production data.",
            "",
            "## Recovery Actions",
            "- Recommended option: "
            f"`{recovery_plan.recommended_option if recovery_plan else 'unknown'}`",
            f"- Recovery verification: `{recovered}`",
            "",
            "## Follow-up Actions",
            "- Generate incident follow-ups to add validation, monitoring, and routing updates.",
            "",
            "## Policy Updates",
            "- Generate a policy update plan before the next release in this category.",
            "",
            "## Validation Updates",
            "- Add or tighten validation scenarios for the observed failure category.",
            "",
            "## Monitoring Updates",
            "- Add or tighten monitor coverage for the observed signal category.",
            "",
            "## Owner Routes",
            f"- Owner route category: `{_first_category(signal)}`",
            "",
            "## Evidence Links",
        ]
    )
    lines.extend(_evidence_lines(attribution, classification, impact, recovery_plan))
    lines.extend(
        [
            "",
            "## Limitations",
            "- This draft is generated from local public-safe artifacts only.",
            "- It excludes raw provider payloads, private communications, source content, "
            "and logs.",
            "- Final operational conclusions require review by the owning team.",
            "",
        ]
    )
    text = "\n".join(lines)
    problems = privacy_check_postmortem(text)
    if problems:
        raise IncidentPostmortemError("; ".join(problems))
    return text


def validate_postmortem_text(text: str) -> PostmortemValidation:
    problems: list[str] = []
    lowered = text.lower()
    for section in POSTMORTEM_SECTIONS:
        if f"## {section}" not in lowered:
            problems.append(f"missing section: {section}")
    problems.extend(privacy_check_postmortem(text))
    problems.extend(blameful_language_check(text))
    if "confidence" not in lowered:
        problems.append("causal claims must include confidence language")
    return PostmortemValidation(valid=not problems, problems=tuple(dict.fromkeys(problems)))


def privacy_check_postmortem(text: str) -> list[str]:
    problems: list[str] = []
    redacted = scan_and_redact(text, "incident.postmortem")
    if redacted.matches:
        problems.append("postmortem contains secret-like content")
    for pattern in _FORBIDDEN_PATTERNS:
        if pattern.search(text):
            problems.append(f"postmortem contains forbidden private pattern: {pattern.pattern}")
    return problems


def blameful_language_check(text: str) -> list[str]:
    return [
        f"postmortem contains blameful language: {pattern.pattern}"
        for pattern in _BLAMEFUL_PATTERNS
        if pattern.search(text)
    ]


def load_postmortem_file(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError as error:
        raise IncidentPostmortemError(f"postmortem not found: {path}") from error


def _first_category(signal: IncidentSignal) -> str:
    return next(iter(signal.affected_service_categories), "unknown")


def _categories(classification: IncidentFailureClassification | None) -> str:
    if classification is None:
        return "unknown"
    return ", ".join(classification.categories) or classification.primary_category


def _impact_buckets(impact: IncidentImpact | None) -> str:
    if impact is None:
        return "unknown"
    return (
        f"severity={impact.severity_bucket}, duration={impact.duration_bucket}, "
        f"customer={impact.customer_impact_bucket}"
    )


def _evidence_lines(
    attribution: IncidentAttribution | None,
    classification: IncidentFailureClassification | None,
    impact: IncidentImpact | None,
    recovery_plan: IncidentRecoveryPlan | None,
) -> list[str]:
    lines: list[str] = []
    if attribution is not None:
        lines.extend(
            f"- Attribution evidence: `{value}`"
            for value in attribution.supporting_evidence_hashes
        )
    if classification is not None:
        lines.extend(f"- Failure evidence: `{value}`" for value in classification.evidence_hashes)
    if impact is not None:
        lines.extend(f"- Impact evidence: `{value}`" for value in impact.evidence_hashes)
    if recovery_plan is not None:
        lines.extend(
            f"- Recovery evidence `{key}`: `{value}`"
            for key, value in recovery_plan.evidence_hashes.items()
        )
    if not lines:
        lines.append("- No evidence hashes were available.")
    return lines
