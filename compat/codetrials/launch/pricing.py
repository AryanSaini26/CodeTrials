"""Suggested early-stage Launch Kit pricing definitions."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

PricingTierId = Literal[
    "feedback_call",
    "design_partner",
    "early_paid_assessment",
    "serious_paid_pilot",
    "mid_market_assessment",
    "continuous_monitoring_future",
]
PricingBand = Literal[
    "free",
    "free_to_2k",
    "2k_to_5k",
    "5k_to_15k",
    "15k_to_50k",
    "25k_to_150k_annual",
]

PRICING_VERSION = "1.0"
PRICING_POSTURE = "suggested_early_stage"
PRICING_TIER_ORDER: tuple[PricingTierId, ...] = (
    "feedback_call",
    "design_partner",
    "early_paid_assessment",
    "serious_paid_pilot",
    "mid_market_assessment",
    "continuous_monitoring_future",
)

FORBIDDEN_REVENUE_CLAIMS: tuple[str, ...] = (
    "guaranteed revenue",
    "guaranteed roi",
    "guaranteed conversion",
    "will close",
    "revenue guarantee",
)


class PricingTier(BaseModel):
    """One suggested pricing/package tier."""

    model_config = ConfigDict(extra="forbid")

    id: PricingTierId
    band: PricingBand
    label: str
    summary: str
    suggested_use: str
    deliverables: list[str]
    limitations: list[str]

    @field_validator("label", "summary", "suggested_use")
    @classmethod
    def text_fields_are_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("pricing tier text fields must not be blank")
        return value

    @field_validator("deliverables", "limitations")
    @classmethod
    def lists_are_not_empty(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("pricing tier lists must not be empty")
        if any(not item.strip() for item in value):
            raise ValueError("pricing tier list items must not be blank")
        return value


class PricingGuide(BaseModel):
    """Suggested early-stage pricing guide."""

    model_config = ConfigDict(extra="forbid")

    version: Literal["1.0"]
    posture: Literal["suggested_early_stage"]
    notes: list[str]
    tiers: list[PricingTier]

    @field_validator("notes")
    @classmethod
    def notes_are_not_empty(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("pricing notes must not be empty")
        if any(not item.strip() for item in value):
            raise ValueError("pricing notes must not be blank")
        return value

    @field_validator("tiers")
    @classmethod
    def tiers_match_required_order(cls, value: list[PricingTier]) -> list[PricingTier]:
        ids = tuple(tier.id for tier in value)
        if ids != PRICING_TIER_ORDER:
            expected = ", ".join(PRICING_TIER_ORDER)
            actual = ", ".join(ids) or "none"
            raise ValueError(f"pricing tiers must be in required order: {expected}; got {actual}")
        return value


def default_pricing_guide() -> PricingGuide:
    """Return the suggested early-stage pricing guide."""

    return PricingGuide(
        version=PRICING_VERSION,
        posture=PRICING_POSTURE,
        notes=[
            "Suggested early-stage pricing only; adjust after validated buyer discovery.",
            (
                "No revenue outcome, close rate, margin, procurement speed, or buyer approval "
                "is promised."
            ),
            "Local-first and source-free boundaries remain part of every package.",
        ],
        tiers=[
            PricingTier(
                id="feedback_call",
                band="free",
                label="Feedback call",
                summary="A short discovery or feedback conversation with no paid deliverable.",
                suggested_use="Use for learning, persona validation, and qualification.",
                deliverables=[
                    "source-free discovery notes",
                    "fit and urgency buckets",
                    "recommended next step",
                ],
                limitations=[
                    "no assessment deliverable",
                    "no production review",
                    "no procurement package",
                ],
            ),
            PricingTier(
                id="design_partner",
                band="free_to_2k",
                label="Design partner",
                summary=(
                    "A lightweight scoped pilot for qualified teams willing to give product input."
                ),
                suggested_use="Use when learning value, workflow fit, and security-review needs.",
                deliverables=[
                    "source-free launch intake",
                    "pilot scope",
                    "mutual action plan",
                    "security review package",
                ],
                limitations=[
                    "early-stage terms",
                    "scope must stay narrow",
                    "not a managed service",
                ],
            ),
            PricingTier(
                id="early_paid_assessment",
                band="2k_to_5k",
                label="Early paid assessment",
                summary=(
                    "A small paid assessment with source-free findings and buyer-ready summary."
                ),
                suggested_use="Use when a team wants concrete evidence before a larger pilot.",
                deliverables=[
                    "assessment package",
                    "executive summary",
                    "remediation summary",
                    "security review package",
                ],
                limitations=[
                    "limited scope",
                    "no continuous monitoring",
                    "no legal or audit opinion",
                ],
            ),
            PricingTier(
                id="serious_paid_pilot",
                band="5k_to_15k",
                label="Serious paid pilot",
                summary=(
                    "A structured pilot with success criteria, review cadence, and package "
                    "outputs."
                ),
                suggested_use="Use when urgency, access, and stakeholder ownership are strong.",
                deliverables=[
                    "mutual action plan",
                    "success criteria",
                    "assessment package",
                    "proof and remediation summaries",
                ],
                limitations=[
                    "pilot only",
                    "no hosted service commitment",
                    "production expansion needs a separate review",
                ],
            ),
            PricingTier(
                id="mid_market_assessment",
                band="15k_to_50k",
                label="Mid-market assessment",
                summary=(
                    "A broader assessment for teams with multiple agent surfaces or governance "
                    "needs."
                ),
                suggested_use=(
                    "Use after repeatable evidence, clear buyer ownership, and procurement fit."
                ),
                deliverables=[
                    "multi-surface assessment package",
                    "security review materials",
                    "risk and remediation summary",
                    "stakeholder readout",
                ],
                limitations=[
                    "requires tighter scope control",
                    "requires validated implementation capacity",
                    "not included in the earliest default motion",
                ],
            ),
            PricingTier(
                id="continuous_monitoring_future",
                band="25k_to_150k_annual",
                label="Continuous monitoring future",
                summary="A future recurring package after live monitoring and operations mature.",
                suggested_use="Keep as roadmap pricing, not the default Launch Kit offer.",
                deliverables=[
                    "future monitoring plan",
                    "future alerting and reporting model",
                    "future governance evidence cadence",
                ],
                limitations=[
                    "future package",
                    "requires production readiness work",
                    "not sold from current Launch Kit evidence alone",
                ],
            ),
        ],
    )


def validate_pricing_guide(guide: PricingGuide) -> tuple[str, ...]:
    """Validate pricing guide content for public-safe early-stage claims."""

    text = pricing_markdown(guide).lower()
    return tuple(claim for claim in FORBIDDEN_REVENUE_CLAIMS if claim in text)


def pricing_markdown(guide: PricingGuide | None = None) -> str:
    """Render the pricing guide as Markdown."""

    model = guide or default_pricing_guide()
    lines = [
        "# CodeTrials Launch Pricing",
        "",
        "Suggested early-stage pricing and packaging definitions for design-partner discovery.",
        "These are planning bands, not revenue forecasts or buyer-approval promises.",
        "",
        f"- Version: `{model.version}`",
        f"- Posture: `{model.posture}`",
        "",
        "## Notes",
        "",
    ]
    lines.extend(f"- {note}" for note in model.notes)
    lines.extend(["", "## Suggested tiers", ""])
    for tier in model.tiers:
        lines.extend(
            [
                f"### {tier.id}",
                "",
                f"- Label: {tier.label}",
                f"- Band: `{tier.band}`",
                f"- Summary: {tier.summary}",
                f"- Suggested use: {tier.suggested_use}",
                "- Deliverables:",
                *(f"  - {item}" for item in tier.deliverables),
                "- Limitations:",
                *(f"  - {item}" for item in tier.limitations),
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def pricing_json(guide: PricingGuide | None = None) -> str:
    """Render the pricing guide as stable JSON."""

    model = guide or default_pricing_guide()
    issues = validate_pricing_guide(model)
    if issues:
        raise ValueError(f"pricing guide contains unsupported revenue claim(s): {issues}")
    return json.dumps(model.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"


def load_pricing_json(text: str) -> PricingGuide:
    """Parse and validate pricing JSON text."""

    try:
        return PricingGuide.model_validate_json(text)
    except ValidationError as error:
        messages = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} [{issue['type']}]"
            for issue in error.errors()
        )
        raise ValueError(messages or "invalid pricing guide") from error


def write_pricing_markdown(out: Path) -> Path:
    """Write suggested pricing Markdown."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(pricing_markdown(), encoding="utf-8")
    return out


def write_pricing_json(out: Path) -> Path:
    """Write suggested pricing JSON."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(pricing_json(), encoding="utf-8")
    return out
