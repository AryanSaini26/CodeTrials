"""Mutual action plan generation for Launch Kit workflows."""

from __future__ import annotations

import re
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Literal

from codetrials.launch.scope import validate_scope_text

MapProfile = Literal["7-day", "14-day", "30-day"]

MAP_PROFILE_ORDER: tuple[MapProfile, ...] = ("7-day", "14-day", "30-day")

MAP_SECTIONS: tuple[str, ...] = (
    "objective",
    "scope reference",
    "timeline",
    "buyer responsibilities",
    "CodeTrials responsibilities",
    "decision criteria",
    "deliverables",
    "limitations",
)

_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_URL_RE = re.compile(r"\b(?:https?://|www\.)\S+", re.IGNORECASE)


@dataclass(frozen=True)
class MapValidation:
    """Validation result for a generated mutual action plan."""

    valid: bool
    profile: str
    sections_present: tuple[str, ...]
    missing_sections: tuple[str, ...]
    buyer_responsibilities_present: bool
    codetrials_responsibilities_present: bool
    timeline_clear: bool
    source_free: bool
    issues: tuple[str, ...]


@dataclass(frozen=True)
class MapProfileDefinition:
    """A reusable MAP timeline profile."""

    profile: MapProfile
    title: str
    objective: str
    timeline: tuple[tuple[str, str, str, str], ...]
    decision_criteria: tuple[str, ...]


def _profile_definitions() -> dict[MapProfile, MapProfileDefinition]:
    return {
        "7-day": MapProfileDefinition(
            profile="7-day",
            title="7-Day Mutual Action Plan",
            objective=(
                "Reach a fast source-free pilot decision using one narrow evidence surface and a "
                "clear buyer-owned go/no-go review."
            ),
            timeline=(
                (
                    "Day 0",
                    "kickoff",
                    "Confirm scope, privacy boundaries, reviewer, and selected evidence surface.",
                    "Share source-free intake and scope constraints.",
                ),
                (
                    "Day 1-2",
                    "setup and security review",
                    "Generate local workspace, validate scope, and review data-handling limits.",
                    "Approve source-free fixture or telemetry boundaries.",
                ),
                (
                    "Day 3-4",
                    "telemetry or evidence review",
                    "Generate source-free evidence, proof, and preliminary report artifacts.",
                    "Review whether the evidence answers the selected pilot question.",
                ),
                (
                    "Day 5",
                    "first Sensor and Console review",
                    "Walk through visible risks, gaps, and limitations.",
                    "Identify missing context or blockers.",
                ),
                (
                    "Day 7",
                    "paid pilot / assessment decision",
                    "Summarize findings, limitations, and recommended next scope.",
                    "Decide continue, pause, or convert to paid assessment.",
                ),
            ),
            decision_criteria=(
                "At least one source-free artifact is useful to the buyer.",
                "Privacy boundaries are acceptable.",
                "The buyer can name a clear next control, risk gap, or reason to stop.",
            ),
        ),
        "14-day": MapProfileDefinition(
            profile="14-day",
            title="14-Day Mutual Action Plan",
            objective=(
                "Move from kickoff to paid pilot or assessment decision with GitHub, MCP, CI, "
                "Sensor, Console, ADR, Trust, remediation, and blocker review checkpoints."
            ),
            timeline=(
                (
                    "Day 0",
                    "kickoff",
                    "Confirm scope, source-free boundaries, success criteria, and reviewers.",
                    "Confirm selected workflow categories and review constraints.",
                ),
                (
                    "Day 1-2",
                    "setup and security review",
                    "Initialize artifacts, validate privacy assumptions, and review permissions.",
                    "Approve fixture or telemetry approach and identify security reviewer.",
                ),
                (
                    "Day 3-4",
                    "GitHub/MCP/CI telemetry",
                    "Generate source-free telemetry summaries and proof-ready artifacts.",
                    "Review event categories and flag missing signals.",
                ),
                (
                    "Day 5",
                    "first Sensor and Console review",
                    "Present dashboard-ready state, risk categories, and evidence paths.",
                    "Validate whether outputs are understandable and useful.",
                ),
                (
                    "Day 7",
                    "ADR and Trust review",
                    "Generate ADR/Trust-style summaries and call out unsupported claims.",
                    "Map outputs to internal governance or security-review needs.",
                ),
                (
                    "Day 10",
                    "remediation and blocker review",
                    "Summarize blockers, remediation paths, and any scope changes.",
                    "Decide whether blockers are acceptable or need a smaller scope.",
                ),
                (
                    "Day 14",
                    "paid pilot / assessment decision",
                    "Deliver final source-free report, limitations, and next-step options.",
                    "Choose paid pilot, paid assessment, nurture, or no-fit.",
                ),
            ),
            decision_criteria=(
                "GitHub/MCP/CI evidence is useful enough to justify next investment.",
                "ADR and Trust outputs fit at least one buyer review workflow.",
                "Known blockers have owners or accepted deferrals.",
            ),
        ),
        "30-day": MapProfileDefinition(
            profile="30-day",
            title="30-Day Mutual Action Plan",
            objective=(
                "Run a deeper source-free design-partner pilot with setup, telemetry, evidence, "
                "governance review, remediation planning, executive summary, and paid decision."
            ),
            timeline=(
                (
                    "Day 0",
                    "kickoff",
                    "Confirm scope, privacy boundaries, reviewers, and decision process.",
                    "Confirm sponsor, technical reviewer, and governance reviewer availability.",
                ),
                (
                    "Day 1-5",
                    "setup and security review",
                    "Validate scope, privacy, permissions, fixtures, and evidence expectations.",
                    "Review and approve source-free data handling.",
                ),
                (
                    "Day 6-10",
                    "GitHub/MCP/CI telemetry",
                    "Generate telemetry summaries, risk categories, proofs, and artifacts.",
                    "Review signal completeness and note missing integration categories.",
                ),
                (
                    "Day 11-14",
                    "Sensor and Console review",
                    "Review dashboard state, sessions, findings, and operational gaps.",
                    "Validate whether the workflow would be usable by reviewers.",
                ),
                (
                    "Day 15-20",
                    "ADR and Trust review",
                    "Generate governance, evidence, and trust-posture summaries.",
                    "Map outputs to security review and governance workflows.",
                ),
                (
                    "Day 21-25",
                    "remediation and blocker review",
                    "Prioritize blockers, remediation paths, and paid-pilot requirements.",
                    "Assign owners or explicitly defer unresolved gaps.",
                ),
                (
                    "Day 26-30",
                    "paid pilot / assessment decision",
                    "Deliver final report, executive summary, and conversion options.",
                    "Choose paid pilot, paid assessment, expanded evaluation, or no-fit.",
                ),
            ),
            decision_criteria=(
                "Evidence is useful to both technical and governance reviewers.",
                "Privacy and operational constraints are acceptable for a paid next step.",
                "The buyer can justify budget, ownership, and timeline for the next phase.",
            ),
        ),
    }


def list_map_profiles() -> tuple[MapProfile, ...]:
    """Return supported MAP profiles in deterministic order."""

    return MAP_PROFILE_ORDER


def generate_map(profile: str = "14-day", scope_path: Path | None = None) -> str:
    """Generate a source-free mutual action plan."""

    definition = _get_map_profile(profile)
    scope_reference = _scope_reference(scope_path)
    lines = [
        f"# Mutual Action Plan: {definition.title}",
        "",
        f"Profile: `{definition.profile}`",
        "",
        "This MAP is source-free. It does not request names, emails, company names, repository "
        "URLs, source code, prompts, raw logs, diffs, secrets, or private buyer data.",
        "",
        "## objective",
        "",
        definition.objective,
        "",
        "## scope reference",
        "",
        scope_reference,
        "",
        "## timeline",
        "",
        "| Window | Milestone | CodeTrials action | Buyer action |",
        "| --- | --- | --- | --- |",
    ]
    lines.extend(
        f"| {window} | {milestone} | {codetrials_action} | {buyer_action} |"
        for window, milestone, codetrials_action, buyer_action in definition.timeline
    )
    lines.extend(["", "## buyer responsibilities", ""])
    lines.extend(
        _bullet_lines(
            (
                "Review source-free scope, privacy boundaries, and success criteria.",
                "Provide approved fixture categories or confirm local telemetry boundaries.",
                "Identify blockers, missing signals, and decision criteria without sharing raw "
                "private material.",
                "Make a continue, pause, paid pilot, paid assessment, or no-fit decision.",
            )
        )
    )
    lines.extend(["", "## CodeTrials responsibilities", ""])
    lines.extend(
        _bullet_lines(
            (
                "Generate and validate source-free Launch Kit artifacts.",
                "Explain limitations, unsupported claims, and trust boundaries plainly.",
                "Produce local Markdown/HTML reports and proof-ready evidence references.",
                "Summarize next-step options without storing private source, prompts, logs, or "
                "secrets.",
            )
        )
    )
    lines.extend(["", "## decision criteria", ""])
    lines.extend(_bullet_lines(definition.decision_criteria))
    lines.extend(["", "## deliverables", ""])
    lines.extend(
        _bullet_lines(
            (
                "Mutual action plan",
                "Source-free pilot report",
                "Evidence/proof summary",
                "Decision recommendation and limitations",
            )
        )
    )
    lines.extend(["", "## limitations", ""])
    lines.extend(
        _bullet_lines(
            (
                "The MAP is a planning artifact, not legal, compliance, or procurement advice.",
                "The pilot remains local-first and source-free unless the buyer separately "
                "authorizes another data flow.",
                "CodeTrials does not claim production enforcement, hosted SaaS, or compliance "
                "certification from this MAP.",
            )
        )
    )
    return "\n".join(lines).rstrip() + "\n"


def validate_map_text(text: str) -> MapValidation:
    """Validate a generated MAP document."""

    sections_present = tuple(
        _normalize_heading(match.group(1)) for match in _HEADING_RE.finditer(text)
    )
    missing = tuple(
        section for section in MAP_SECTIONS if _normalize_heading(section) not in sections_present
    )
    profile = _extract_profile(text)
    timeline_clear = "| Window | Milestone | CodeTrials action | Buyer action |" in text
    buyer_present = "buyer responsibilities" in sections_present
    codetrials_present = "codetrials responsibilities" in sections_present
    issues: list[str] = []
    if not profile:
        issues.append("missing profile")
    for section in missing:
        issues.append(f"missing section: {section}")
    if not timeline_clear:
        issues.append("timeline table missing")
    if _EMAIL_RE.search(text):
        issues.append("contains email-like value")
    if _URL_RE.search(text):
        issues.append("contains URL-like value")
    source_free = not any(issue.startswith("contains ") for issue in issues)
    return MapValidation(
        valid=not issues,
        profile=profile or "unknown",
        sections_present=sections_present,
        missing_sections=missing,
        buyer_responsibilities_present=buyer_present,
        codetrials_responsibilities_present=codetrials_present,
        timeline_clear=timeline_clear,
        source_free=source_free,
        issues=tuple(issues),
    )


def map_report_html(map_path: Path) -> str:
    """Render a standalone HTML validation report for a MAP document."""

    text = map_path.read_text(encoding="utf-8")
    result = validate_map_text(text)
    status = "valid" if result.valid else "invalid"
    section_rows = "\n".join(
        "<tr>"
        f"<td>{escape(section)}</td>"
        f"<td>{'yes' if _normalize_heading(section) in result.sections_present else 'no'}</td>"
        "</tr>"
        for section in MAP_SECTIONS
    )
    issues = result.issues or ("none",)
    issue_items = "\n".join(f"<li>{escape(issue)}</li>" for issue in issues)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>CodeTrials Mutual Action Plan Report</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; max-width: 960px; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #d0d7de; padding: 0.5rem; text-align: left; }}
    .valid {{ color: #116329; }}
    .invalid {{ color: #b42318; }}
    code {{ background: #f6f8fa; padding: 0.1rem 0.25rem; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>CodeTrials Mutual Action Plan Report</h1>
  <p>Status: <strong class="{status}">{status}</strong></p>
  <p>Profile: <code>{escape(result.profile)}</code></p>
  <p>Timeline clear: {'yes' if result.timeline_clear else 'no'}</p>
  <p>Buyer responsibilities separated:
    {'yes' if result.buyer_responsibilities_present else 'no'}</p>
  <p>CodeTrials responsibilities separated:
    {'yes' if result.codetrials_responsibilities_present else 'no'}</p>
  <p>Source-free validation: {'yes' if result.source_free else 'no'}</p>
  <h2>Required sections</h2>
  <table>
    <thead><tr><th>Section</th><th>Present</th></tr></thead>
    <tbody>{section_rows}</tbody>
  </table>
  <h2>Issues</h2>
  <ul>{issue_items}</ul>
</body>
</html>
"""


def write_map(path: Path, profile: str = "14-day", scope_path: Path | None = None) -> Path:
    """Write a generated mutual action plan."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(generate_map(profile=profile, scope_path=scope_path), encoding="utf-8")
    return path


def write_map_report(path: Path, map_path: Path) -> Path:
    """Write an HTML validation report for a MAP document."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(map_report_html(map_path), encoding="utf-8")
    return path


def _scope_reference(scope_path: Path | None) -> str:
    if scope_path is None:
        return (
            "No pilot scope file supplied; use the selected MAP profile as the planning "
            "baseline."
        )
    text = scope_path.read_text(encoding="utf-8")
    validation = validate_scope_text(text)
    if not validation.valid:
        issues = ", ".join(validation.issues)
        raise ValueError(f"scope file is invalid: {issues}")
    return (
        f"Use pilot scope `{scope_path.name}` with profile `{validation.profile}` as the "
        "source-free boundary for this MAP."
    )


def _bullet_lines(items: tuple[str, ...]) -> list[str]:
    return [f"- {item}" for item in items]


def _extract_profile(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("Profile:"):
            return line.removeprefix("Profile:").strip().strip("`")
    return ""


def _get_map_profile(profile: str) -> MapProfileDefinition:
    normalized = profile.strip().lower().replace("_", "-")
    profiles = _profile_definitions()
    if normalized not in profiles:
        choices = ", ".join(MAP_PROFILE_ORDER)
        raise ValueError(f"unknown MAP profile {profile!r}; choose one of: {choices}")
    return profiles[normalized]


def _normalize_heading(value: str) -> str:
    return value.strip().lower()
