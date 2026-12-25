"""Source-free Launch Kit proposal generation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

ProposalTier = Literal["design-partner", "paid-assessment", "serious-paid-pilot"]

PROPOSAL_TIERS: tuple[ProposalTier, ...] = (
    "design-partner",
    "paid-assessment",
    "serious-paid-pilot",
)
PROPOSAL_SECTIONS: tuple[str, ...] = (
    "problem",
    "proposed assessment",
    "scope",
    "deliverables",
    "privacy boundaries",
    "timeline",
    "success criteria",
    "buyer responsibilities",
    "CodeTrials responsibilities",
    "pricing tier",
    "limitations",
    "next steps",
)
FORBIDDEN_PROPOSAL_CLAIMS: tuple[str, ...] = (
    "guaranteed secure",
    "compliance certified",
    "audit approved",
    "is a legal opinion",
    "production ready for all",
    "zero risk",
    "guaranteed revenue",
)


@dataclass(frozen=True, slots=True)
class ProposalProfile:
    """Tier-specific proposal content."""

    tier: ProposalTier
    title: str
    pricing_band: str
    timeline: str
    scope: tuple[str, ...]
    deliverables: tuple[str, ...]
    success_criteria: tuple[str, ...]
    buyer_responsibilities: tuple[str, ...]
    codetrials_responsibilities: tuple[str, ...]
    next_steps: tuple[str, ...]


def list_proposal_tiers() -> tuple[ProposalTier, ...]:
    """Return supported proposal tiers."""

    return PROPOSAL_TIERS


def get_proposal_profile(tier: ProposalTier | str) -> ProposalProfile:
    """Return one proposal profile."""

    profiles = {profile.tier: profile for profile in _profiles()}
    try:
        return profiles[tier]  # type: ignore[index]
    except KeyError as error:
        supported = ", ".join(PROPOSAL_TIERS)
        raise ValueError(f"unknown proposal tier: {tier}; supported tiers: {supported}") from error


def generate_proposal(tier: ProposalTier | str = "design-partner") -> str:
    """Generate a source-free proposal Markdown document."""

    profile = get_proposal_profile(tier)
    lines = [
        f"# CodeTrials Launch Proposal: {profile.title}",
        "",
        "This proposal is source-free and early-stage. It is intended to scope a local assessment "
        "or pilot, not to make legal, compliance, audit, production-readiness, revenue, or "
        "security promises.",
        "",
        "## problem",
        "",
        (
            "AI coding agents are moving into GitHub, MCP, CI, and developer workflows faster than "
            "security teams can review permissions, telemetry, risky sessions, proofs, and "
            "buyer-safe evidence. CodeTrials packages source-free evidence so teams can evaluate "
            "the risk without sharing source, prompts, logs, diffs, secrets, private paths, "
            "repository identifiers, or customer identifiers."
        ),
        "",
        "## proposed assessment",
        "",
        _paragraph(
            "Run a scoped CodeTrials Launch Kit engagement using existing local-first artifacts "
            "and source-free summaries. The engagement focuses on evidence packaging, risk "
            "review, remediation recommendations, and buyer-ready reporting for the agreed "
            "surfaces."
        ),
        "",
        "## scope",
        "",
        *_bullets(profile.scope),
        "",
        "## deliverables",
        "",
        *_bullets(profile.deliverables),
        "",
        "## privacy boundaries",
        "",
        *_bullets(
            (
                "No source code, prompts, completions, terminal output, logs, diffs, secrets, "
                "private paths, repository identifiers, names, emails, URLs, or customer "
                "identifiers in buyer-facing materials.",
                "Evidence is represented through categories, counts, statuses, hashes, freshness, "
                "reason codes, limitations, and recommendations.",
                "Any live access, write permission, or broader telemetry collection requires "
                "separate review and approval.",
            )
        ),
        "",
        "## timeline",
        "",
        profile.timeline,
        "",
        "## success criteria",
        "",
        *_bullets(profile.success_criteria),
        "",
        "## buyer responsibilities",
        "",
        *_bullets(profile.buyer_responsibilities),
        "",
        "## CodeTrials responsibilities",
        "",
        *_bullets(profile.codetrials_responsibilities),
        "",
        "## pricing tier",
        "",
        f"Suggested early-stage pricing band: `{profile.pricing_band}`.",
        "Pricing is a planning band and does not promise revenue outcome, procurement approval, "
        "security outcome, or production expansion.",
        "",
        "## limitations",
        "",
        *_bullets(
            (
                "This proposal is not a legal opinion, external audit, compliance attestation, or "
                "security certification.",
                "Configured agent, GitHub, MCP, and CI commands remain trusted inputs for this "
                "local engagement unless a later sandboxed milestone is separately approved.",
                "Hosted SaaS, billing, SSO, production mutation, and long-term monitoring are "
                "outside this proposal unless explicitly added later.",
            )
        ),
        "",
        "## next steps",
        "",
        *_bullets(profile.next_steps),
        "",
    ]
    proposal = "\n".join(lines)
    issues = validate_proposal_text(proposal)
    if issues:
        raise ValueError(f"proposal contains unsupported claim(s): {', '.join(issues)}")
    return proposal.rstrip() + "\n"


def write_proposal(out: Path, tier: ProposalTier | str = "design-partner") -> Path:
    """Write a source-free proposal Markdown document."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(generate_proposal(tier), encoding="utf-8")
    return out


def validate_proposal_text(text: str) -> tuple[str, ...]:
    """Return unsupported claim phrases found in proposal text."""

    lowered = text.lower()
    return tuple(claim for claim in FORBIDDEN_PROPOSAL_CLAIMS if claim in lowered)


def _paragraph(text: str) -> str:
    return text


def _bullets(items: tuple[str, ...]) -> list[str]:
    return [f"- {item}" for item in items]


def _profiles() -> tuple[ProposalProfile, ...]:
    return (
        ProposalProfile(
            tier="design-partner",
            title="Design Partner",
            pricing_band="free_to_2k",
            timeline="Suggested timeline: 7-14 calendar days after kickoff and artifact readiness.",
            scope=(
                "One focused agent-security workflow, usually GitHub + MCP + CI.",
                "Source-free Launch intake, pilot scope, mutual action plan, and security review.",
                "One stakeholder readout with evidence, limitations, and recommended next step.",
            ),
            deliverables=(
                "launch intake summary",
                "pilot scope",
                "mutual action plan",
                "security review package",
                "proposal-to-pilot recommendation",
            ),
            success_criteria=(
                "buyer can review evidence without sharing sensitive artifacts",
                "scope and privacy boundaries are accepted",
                "next step is either paid assessment, paid pilot, or no-fit decision",
            ),
            buyer_responsibilities=(
                "identify one owner and one reviewer",
                "confirm in-scope surfaces and privacy constraints",
                "provide source-free artifact access or generated summaries",
            ),
            codetrials_responsibilities=(
                "generate source-free Launch Kit materials",
                "call out missing evidence and limitations",
                "recommend a next step without overstating maturity",
            ),
            next_steps=(
                "confirm design-partner fit",
                "agree on the narrow workflow",
                "schedule kickoff and review dates",
            ),
        ),
        ProposalProfile(
            tier="paid-assessment",
            title="Paid Assessment",
            pricing_band="2k_to_5k",
            timeline="Suggested timeline: 5-10 business days after source-free artifact readiness.",
            scope=(
                "One to two AI coding agent surfaces with source-free evidence packaging.",
                "Assessment package, remediation summary, proof references, and executive summary.",
                "Buyer-ready readout for security, platform, or engineering leadership.",
            ),
            deliverables=(
                "assessment package",
                "executive summary",
                "remediation summary",
                "security review package",
                "proof and evidence-hash references",
            ),
            success_criteria=(
                "required assessment sections are present",
                "critical remediation items are clearly identified",
                "buyer has enough evidence to decide on pilot expansion",
            ),
            buyer_responsibilities=(
                "confirm assessment surfaces and stakeholders",
                "provide source-free generated artifacts or local command access",
                "review draft findings for sensitivity before sharing",
            ),
            codetrials_responsibilities=(
                "generate and validate assessment deliverables",
                "avoid private artifact content in buyer-facing outputs",
                "document limitations, missing evidence, and recommended follow-up",
            ),
            next_steps=(
                "confirm paid-assessment scope",
                "approve privacy boundary and timeline",
                "generate assessment package and readout",
            ),
        ),
        ProposalProfile(
            tier="serious-paid-pilot",
            title="Serious Paid Pilot",
            pricing_band="5k_to_15k",
            timeline="Suggested timeline: 14-30 calendar days with weekly review checkpoints.",
            scope=(
                (
                    "Multiple source-free Launch surfaces across GitHub, MCP, CI, Sensor, ADR, "
                    "and Trust."
                ),
                (
                    "Success criteria, mutual action plan, assessment package, and remediation "
                    "summary."
                ),
                "Pilot decision package for broader rollout or stop/no-fit decision.",
            ),
            deliverables=(
                "mutual action plan",
                "success criteria",
                "security review package",
                "assessment package",
                "remediation and proof summaries",
                "pilot decision readout",
            ),
            success_criteria=(
                "agreed criteria are measurable from source-free outputs",
                "unsafe or missing-evidence areas are visible before expansion",
                "buyer can decide whether to continue, narrow scope, or stop",
            ),
            buyer_responsibilities=(
                "assign executive sponsor, security reviewer, and workflow owner",
                "approve source-free telemetry and artifact boundaries",
                "attend kickoff, checkpoint, and final readout",
            ),
            codetrials_responsibilities=(
                "maintain source-free packaging discipline",
                "generate proposal, assessment, security, remediation, and proof materials",
                "separate recommendations from unsupported claims",
            ),
            next_steps=(
                "confirm pilot success criteria",
                "approve mutual action plan",
                "schedule weekly checkpoints and final readout",
            ),
        ),
    )
