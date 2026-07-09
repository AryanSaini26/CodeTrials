"""Pilot success criteria generation for Launch Kit workflows."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from html import escape
from pathlib import Path
from typing import Literal, cast

CriterionStatus = Literal["pending", "met", "partial", "failed", "not_applicable"]
SuccessProfile = Literal[
    "github-mcp-ci",
    "github-only",
    "mcp-security",
    "adr-only",
    "trust-center-only",
    "assessment-lite",
    "regulated-fintech",
    "startup-default",
]

SUCCESS_PROFILE_ORDER: tuple[SuccessProfile, ...] = (
    "github-mcp-ci",
    "github-only",
    "mcp-security",
    "adr-only",
    "trust-center-only",
    "assessment-lite",
    "regulated-fintech",
    "startup-default",
)

_STATUS_ORDER: tuple[CriterionStatus, ...] = (
    "pending",
    "met",
    "partial",
    "failed",
    "not_applicable",
)


@dataclass(frozen=True)
class SuccessCriterion:
    """One measurable pilot success criterion."""

    id: str
    description: str
    measurement: str
    required: bool = True
    status: CriterionStatus = "pending"
    evidence_summary: str = "Not evaluated yet."


@dataclass(frozen=True)
class SuccessCriteriaDocument:
    """A source-free success criteria document."""

    version: str
    profile: str
    privacy_boundary: str
    criteria: tuple[SuccessCriterion, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "version": self.version,
            "profile": self.profile,
            "privacy_boundary": self.privacy_boundary,
            "criteria": [asdict(criterion) for criterion in self.criteria],
        }


@dataclass(frozen=True)
class SuccessCriteriaSummary:
    """Rollup for success, partial, and failed criteria."""

    profile: str
    total: int
    met: int
    partial: int
    failed: int
    pending: int
    not_applicable: int
    required_total: int
    required_met: int
    required_failed: int
    outcome: str


def generate_success_criteria(profile: str) -> SuccessCriteriaDocument:
    """Generate measurable source-free pilot success criteria."""

    normalized = _normalize_profile(profile)
    criteria = _criteria_for_profile(normalized)
    return SuccessCriteriaDocument(
        version="1.0",
        profile=normalized,
        privacy_boundary=(
            "Source-free: no names, emails, company names, repository URLs, source code, "
            "prompts, raw logs, diffs, secrets, customer data, or private buyer data."
        ),
        criteria=criteria,
    )


def load_success_criteria(path: Path) -> SuccessCriteriaDocument:
    """Load and validate success criteria JSON."""

    try:
        raw_obj: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"invalid success criteria JSON: {error}") from error
    if not isinstance(raw_obj, dict):
        raise ValueError("success criteria document must be a JSON object")
    raw = cast("dict[str, object]", raw_obj)
    criteria_raw = raw.get("criteria")
    if not isinstance(criteria_raw, list):
        raise ValueError("success criteria document must contain criteria list")
    criteria_items = cast("list[object]", criteria_raw)
    criteria: list[SuccessCriterion] = []
    for item in criteria_items:
        if not isinstance(item, dict):
            raise ValueError("each criterion must be a JSON object")
        item_dict = cast("dict[str, object]", item)
        status_obj = item_dict.get("status", "pending")
        if not isinstance(status_obj, str) or status_obj not in _STATUS_ORDER:
            raise ValueError(f"unknown criterion status: {status_obj}")
        criteria.append(
            SuccessCriterion(
                id=str(item_dict.get("id", "")),
                description=str(item_dict.get("description", "")),
                measurement=str(item_dict.get("measurement", "")),
                required=bool(item_dict.get("required", True)),
                status=status_obj,
                evidence_summary=str(item_dict.get("evidence_summary", "Not evaluated yet.")),
            )
        )
    document = SuccessCriteriaDocument(
        version=str(raw.get("version", "1.0")),
        profile=str(raw.get("profile", "unknown")),
        privacy_boundary=str(raw.get("privacy_boundary", "")),
        criteria=tuple(criteria),
    )
    _validate_document(document)
    return document


def summarize_success_criteria(document: SuccessCriteriaDocument) -> SuccessCriteriaSummary:
    """Summarize success criteria status without inventing outcomes."""

    statuses = [criterion.status for criterion in document.criteria]
    required = [criterion for criterion in document.criteria if criterion.required]
    required_met = sum(1 for criterion in required if criterion.status == "met")
    required_failed = sum(1 for criterion in required if criterion.status == "failed")
    pending = statuses.count("pending")
    partial = statuses.count("partial")
    failed = statuses.count("failed")
    met = statuses.count("met")
    if required and required_met == len(required):
        outcome = "success"
    elif required_failed > 0:
        outcome = "failed"
    elif partial > 0 or met > 0:
        outcome = "partial"
    else:
        outcome = "pending"
    return SuccessCriteriaSummary(
        profile=document.profile,
        total=len(document.criteria),
        met=met,
        partial=partial,
        failed=failed,
        pending=pending,
        not_applicable=statuses.count("not_applicable"),
        required_total=len(required),
        required_met=required_met,
        required_failed=required_failed,
        outcome=outcome,
    )


def success_criteria_report_html(path: Path) -> str:
    """Render a standalone HTML report for success criteria."""

    document = load_success_criteria(path)
    summary = summarize_success_criteria(document)
    rows = "\n".join(
        "<tr>"
        f"<td>{escape(criterion.id)}</td>"
        f"<td>{escape(criterion.description)}</td>"
        f"<td>{escape(criterion.measurement)}</td>"
        f"<td>{'yes' if criterion.required else 'no'}</td>"
        f"<td>{escape(criterion.status)}</td>"
        f"<td>{escape(criterion.evidence_summary)}</td>"
        "</tr>"
        for criterion in document.criteria
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>CodeTrials Pilot Success Criteria</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; max-width: 1100px; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #d0d7de; padding: 0.5rem; text-align: left; }}
    code {{ background: #f6f8fa; padding: 0.1rem 0.25rem; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>CodeTrials Pilot Success Criteria</h1>
  <p>Profile: <code>{escape(summary.profile)}</code></p>
  <p>Outcome: <strong>{escape(summary.outcome)}</strong></p>
  <p>Required met: {summary.required_met}/{summary.required_total}</p>
  <p>Status counts: met={summary.met}, partial={summary.partial}, failed={summary.failed},
    pending={summary.pending}, not_applicable={summary.not_applicable}</p>
  <p>{escape(document.privacy_boundary)}</p>
  <table>
    <thead>
      <tr>
        <th>ID</th><th>Description</th><th>Measurement</th><th>Required</th>
        <th>Status</th><th>Evidence summary</th>
      </tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>
</body>
</html>
"""


def write_success_criteria(path: Path, profile: str) -> Path:
    """Write generated success criteria JSON."""

    path.parent.mkdir(parents=True, exist_ok=True)
    document = generate_success_criteria(profile)
    path.write_text(
        json.dumps(document.to_dict(), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def write_success_criteria_report(path: Path, criteria_path: Path) -> Path:
    """Write an HTML report for success criteria JSON."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(success_criteria_report_html(criteria_path), encoding="utf-8")
    return path


def _criteria_for_profile(profile: SuccessProfile) -> tuple[SuccessCriterion, ...]:
    base = [
        SuccessCriterion(
            id="privacy-policy-enforced",
            description="privacy policy enforced",
            measurement="All generated artifacts remain source-free and contain no forbidden data.",
        ),
        SuccessCriterion(
            id="console-state-generated",
            description="console state generated",
            measurement="A source-free Console or Launch report artifact exists for review.",
        ),
        SuccessCriterion(
            id="high-risk-sessions-visible",
            description="high-risk sessions visible if present",
            measurement=(
                "If high-risk fixture or telemetry categories are present, they appear in the "
                "source-free report; otherwise this may be not_applicable."
            ),
            required=False,
        ),
        SuccessCriterion(
            id="proofs-verified",
            description="proofs verified",
            measurement=(
                "Generated proof artifacts verify successfully or missing proof is explained."
            ),
        ),
        SuccessCriterion(
            id="buyer-useful-finding",
            description="buyer identifies at least one useful finding or governance gap",
            measurement=(
                "Buyer review records at least one useful finding, governance gap, next control, "
                "or explicit no-fit reason."
            ),
        ),
    ]
    profile_specific = {
        "github-mcp-ci": (
            SuccessCriterion(
                id="github-connected",
                description="GitHub App or webhook fixture connected",
                measurement="GitHub event fixture or approved local webhook category is ingested.",
            ),
            SuccessCriterion(
                id="mcp-telemetry-ingested",
                description="MCP telemetry ingested source-free",
                measurement=(
                    "MCP tool/server telemetry is represented without raw inputs or outputs."
                ),
            ),
            SuccessCriterion(
                id="ci-telemetry-ingested",
                description="CI telemetry ingested source-free",
                measurement=(
                    "CI status or failure category telemetry is represented without raw logs."
                ),
            ),
            SuccessCriterion(
                id="adr-report-generated",
                description="ADR report generated",
                measurement=(
                    "ADR-style source-free report artifact exists or is explicitly deferred."
                ),
            ),
            SuccessCriterion(
                id="trust-center-report-generated",
                description="Trust Center report generated",
                measurement=(
                    "Trust Center source-free report artifact exists or is explicitly deferred."
                ),
            ),
        ),
        "github-only": (
            SuccessCriterion(
                id="github-connected",
                description="GitHub App or webhook fixture connected",
                measurement="GitHub event fixture or approved local webhook category is ingested.",
            ),
        ),
        "mcp-security": (
            SuccessCriterion(
                id="mcp-telemetry-ingested",
                description="MCP telemetry ingested source-free",
                measurement=(
                    "MCP tool/server telemetry is represented without raw inputs or outputs."
                ),
            ),
        ),
        "adr-only": (
            SuccessCriterion(
                id="adr-report-generated",
                description="ADR report generated",
                measurement=(
                    "ADR-style source-free report artifact exists or is explicitly deferred."
                ),
            ),
        ),
        "trust-center-only": (
            SuccessCriterion(
                id="trust-center-report-generated",
                description="Trust Center report generated",
                measurement=(
                    "Trust Center source-free report artifact exists or is explicitly deferred."
                ),
            ),
        ),
        "assessment-lite": (),
        "regulated-fintech": (
            SuccessCriterion(
                id="strict-privacy-reviewed",
                description="regulated privacy boundary reviewed",
                measurement="Security/governance reviewer accepts strict source-free boundaries.",
            ),
        ),
        "startup-default": (
            SuccessCriterion(
                id="lightweight-review-completed",
                description="lightweight startup review completed",
                measurement=(
                    "Buyer reviews a source-free report within the selected lightweight scope."
                ),
            ),
        ),
    }[profile]
    return profile_specific + tuple(base)


def _normalize_profile(profile: str) -> SuccessProfile:
    normalized = profile.strip().lower().replace("_", "-")
    if normalized not in SUCCESS_PROFILE_ORDER:
        choices = ", ".join(SUCCESS_PROFILE_ORDER)
        raise ValueError(f"unknown success criteria profile {profile!r}; choose one of: {choices}")
    return normalized


def _validate_document(document: SuccessCriteriaDocument) -> None:
    if not document.criteria:
        raise ValueError("success criteria document must contain at least one criterion")
    for criterion in document.criteria:
        if not criterion.id or not criterion.description or not criterion.measurement:
            raise ValueError("each criterion requires id, description, and measurement")
