"""Bucketed Launch Kit intake qualification scoring."""

from __future__ import annotations

import html
import json
from pathlib import Path
from statistics import mean
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from codetrials.launch.intake import LaunchIntake, load_intake

QualificationBucket = Literal["unknown", "low", "medium", "high"]
QualificationConfidence = Literal["low", "medium", "high"]
QualificationOutcome = Literal["qualified", "maybe", "unqualified", "needs_discovery"]

DIMENSION_ORDER: tuple[str, ...] = (
    "agent_usage_maturity",
    "security_pain",
    "governance_pain",
    "integration_fit",
    "privacy_fit",
    "buyer_authority",
    "urgency",
    "pilot_feasibility",
)

_BUCKET_VALUE: dict[QualificationBucket, int] = {
    "unknown": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
}


class DimensionScore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bucket: QualificationBucket
    rationale: str


class QualificationScore(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["3.0"] = "3.0"
    persona_category: str
    outcome: QualificationOutcome
    confidence: QualificationConfidence
    dimensions: dict[str, DimensionScore]
    next_step: str
    source: str = "launch_intake"


def score_intake(intake: LaunchIntake) -> QualificationScore:
    dimensions = {
        "agent_usage_maturity": _agent_usage_maturity(intake),
        "security_pain": _security_pain(intake),
        "governance_pain": _governance_pain(intake),
        "integration_fit": _integration_fit(intake),
        "privacy_fit": _privacy_fit(intake),
        "buyer_authority": _buyer_authority(intake),
        "urgency": _urgency(intake),
        "pilot_feasibility": _pilot_feasibility(intake),
    }
    outcome = _outcome(dimensions)
    confidence = _confidence(dimensions)
    return QualificationScore(
        persona_category=intake.persona_category,
        outcome=outcome,
        confidence=confidence,
        dimensions=dimensions,
        next_step=_next_step(outcome),
    )


def score_intake_file(path: Path) -> QualificationScore:
    return score_intake(load_intake(path))


def _agent_usage_maturity(intake: LaunchIntake) -> DimensionScore:
    buckets = [
        intake.github_usage,
        intake.mcp_usage,
        intake.ci_usage,
        intake.agent_pr_usage,
        intake.agent_command_usage,
        intake.agent_tool_usage,
    ]
    active = sum(bucket in ("active", "advanced") for bucket in buckets)
    experimental = sum(bucket == "experimental" for bucket in buckets)
    if active >= 3:
        bucket: QualificationBucket = "high"
    elif active >= 1 or experimental >= 2:
        bucket = "medium"
    elif all(value == "unknown" for value in buckets):
        bucket = "unknown"
    else:
        bucket = "low"
    return DimensionScore(
        bucket=bucket,
        rationale="Based on bucketed agent, GitHub, MCP, and CI usage.",
    )


def _security_pain(intake: LaunchIntake) -> DimensionScore:
    risk = [intake.secrets_access, intake.production_access]
    if "broad" in risk or risk.count("limited") == 2:
        bucket: QualificationBucket = "high"
    elif "limited" in risk or intake.security_owner != "unknown":
        bucket = "medium"
    elif all(value == "unknown" for value in risk):
        bucket = "unknown"
    else:
        bucket = "low"
    return DimensionScore(
        bucket=bucket,
        rationale="Based on secrets/production access and security owner bucket.",
    )


def _governance_pain(intake: LaunchIntake) -> DimensionScore:
    if intake.governance_owner in ("ai_governance", "ciso"):
        bucket: QualificationBucket = "high"
    elif intake.governance_owner != "unknown" or intake.persona_category in (
        "ai_governance",
        "ciso",
    ):
        bucket = "medium"
    else:
        bucket = "unknown"
    return DimensionScore(bucket=bucket, rationale="Based on governance owner and persona bucket.")


def _integration_fit(intake: LaunchIntake) -> DimensionScore:
    fit_inputs = [intake.github_usage, intake.ci_usage, intake.mcp_usage]
    if intake.github_usage in ("active", "advanced") and intake.ci_usage in ("active", "advanced"):
        bucket: QualificationBucket = "high"
    elif any(value in ("experimental", "active", "advanced") for value in fit_inputs):
        bucket = "medium"
    elif all(value == "unknown" for value in fit_inputs):
        bucket = "unknown"
    else:
        bucket = "low"
    return DimensionScore(bucket=bucket, rationale="Based on GitHub, CI, and MCP fit buckets.")


def _privacy_fit(intake: LaunchIntake) -> DimensionScore:
    requirements = set(intake.privacy_requirements)
    if {"source_free", "no_source_code", "no_secrets"}.issubset(requirements):
        bucket: QualificationBucket = "high"
    elif "source_free" in requirements:
        bucket = "medium"
    elif "unknown" in requirements:
        bucket = "unknown"
    else:
        bucket = "low"
    return DimensionScore(bucket=bucket, rationale="Based on source-free privacy requirements.")


def _buyer_authority(intake: LaunchIntake) -> DimensionScore:
    known = sum(owner != "unknown" for owner in (intake.security_owner, intake.governance_owner))
    if known == 2:
        bucket: QualificationBucket = "high"
    elif known == 1:
        bucket = "medium"
    else:
        bucket = "unknown"
    return DimensionScore(
        bucket=bucket,
        rationale="Based on security and governance owner buckets.",
    )


def _urgency(intake: LaunchIntake) -> DimensionScore:
    blockers = set(intake.pilot_blockers)
    if "urgent" in blockers or "active_incident" in blockers:
        bucket: QualificationBucket = "high"
    elif blockers and blockers != {"unknown"}:
        bucket = "medium"
    else:
        bucket = "unknown"
    return DimensionScore(bucket=bucket, rationale="Based on pilot blocker and urgency buckets.")


def _pilot_feasibility(intake: LaunchIntake) -> DimensionScore:
    blockers = set(intake.pilot_blockers)
    if "no_sponsor" in blockers or "no_agent_usage" in blockers:
        bucket: QualificationBucket = "low"
    elif blockers == {"unknown"}:
        bucket = "unknown"
    elif "security_review_required" in blockers:
        bucket = "medium"
    else:
        bucket = "high"
    return DimensionScore(
        bucket=bucket,
        rationale="Based on blocker buckets for a near-term pilot.",
    )


def _outcome(dimensions: dict[str, DimensionScore]) -> QualificationOutcome:
    buckets: list[QualificationBucket] = [dimensions[name].bucket for name in DIMENSION_ORDER]
    unknown_count = buckets.count("unknown")
    high_count = buckets.count("high")
    low_count = buckets.count("low")
    average = mean(_BUCKET_VALUE[bucket] for bucket in buckets)
    if unknown_count >= 4:
        return "needs_discovery"
    if low_count >= 3 or dimensions["pilot_feasibility"].bucket == "low":
        return "unqualified"
    if high_count >= 4 and average >= 2.25:
        return "qualified"
    return "maybe"


def _confidence(dimensions: dict[str, DimensionScore]) -> QualificationConfidence:
    unknown_count = [score.bucket for score in dimensions.values()].count("unknown")
    if unknown_count <= 1:
        return "high"
    if unknown_count <= 3:
        return "medium"
    return "low"


def _next_step(outcome: QualificationOutcome) -> str:
    if outcome == "qualified":
        return "propose_design_partner_assessment"
    if outcome == "maybe":
        return "run_targeted_discovery"
    if outcome == "unqualified":
        return "defer_until_agent_usage_or_sponsor_exists"
    return "collect_missing_discovery_buckets"


def write_qualification_score(path: Path, score: QualificationScore) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(score.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return path


def load_qualification_score(path: Path) -> QualificationScore:
    if not path.is_file():
        raise ValueError(f"qualification score not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid qualification score json: {error}") from error
    try:
        return QualificationScore.model_validate(raw)
    except ValidationError as error:
        messages = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} [{issue['type']}]"
            for issue in error.errors()
        )
        raise ValueError(messages or "invalid qualification score") from error


def explain_qualification_score(score: QualificationScore) -> str:
    rows = "\n".join(
        f"- `{name}`: `{score.dimensions[name].bucket}` — {score.dimensions[name].rationale}"
        for name in DIMENSION_ORDER
    )
    return (
        "# Qualification Score Explanation\n\n"
        f"Outcome: `{score.outcome}` with `{score.confidence}` confidence.\n\n"
        f"Next step: `{score.next_step}`.\n\n"
        "Scores are bucketed; no fake precision or hidden numeric ranking is reported.\n\n"
        f"{rows}\n"
    )


def qualification_report_html(score: QualificationScore) -> str:
    rows = "\n".join(
        "<tr>"
        f"<td>{html.escape(name)}</td>"
        f"<td>{html.escape(score.dimensions[name].bucket)}</td>"
        f"<td>{html.escape(score.dimensions[name].rationale)}</td>"
        "</tr>"
        for name in DIMENSION_ORDER
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Launch Intake Report</title></head><body>"
        "<h1>CodeTrials Launch Intake Report</h1>"
        f"<p>Outcome: <strong>{html.escape(score.outcome)}</strong></p>"
        f"<p>Confidence: {html.escape(score.confidence)}</p>"
        f"<p>Next step: {html.escape(score.next_step)}</p>"
        "<table><thead><tr><th>Dimension</th><th>Bucket</th><th>Rationale</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
        "<p>Source-free report: buckets only, no source, prompts, logs, names, emails, URLs, or "
        "secrets.</p>"
        "</body></html>\n"
    )
