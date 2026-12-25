"""Honest source-free case-study draft generation for the Launch Kit."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

CaseStudyLabel = Literal[
    "local_demo",
    "design_partner_candidate",
    "pilot_candidate",
    "paid_assessment_candidate",
    "customer_approved",
]

CASE_STUDY_LABELS: tuple[CaseStudyLabel, ...] = (
    "local_demo",
    "design_partner_candidate",
    "pilot_candidate",
    "paid_assessment_candidate",
    "customer_approved",
)

CASE_STUDY_SECTIONS: tuple[str, ...] = (
    "label",
    "context",
    "assessment narrative",
    "evidence summary",
    "outcome status",
    "limitations",
    "next steps",
)

FORBIDDEN_CASE_STUDY_PHRASES: tuple[str, ...] = (
    "guaranteed roi",
    "guaranteed revenue",
    "compliance certified",
    "audit approved",
    "soc 2 certified",
    "iso certified",
    "customer logo",
    "trusted by",
    "fortune 500",
    "saved millions",
    "production rollout succeeded",
    "all risks eliminated",
    "zero risk",
    "raw source",
    "raw prompts",
    "raw logs",
    "raw diffs",
)

_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_URL_RE = re.compile(r"\b(?:https?://|www\.)\S+", re.IGNORECASE)
_ROI_RE = re.compile(r"\b(?:roi|return on investment)\s*(?:of|was|is|:)?\s*\d+%?", re.I)
_MONEY_CLAIM_RE = re.compile(
    r"\b(?:saved|generated|closed)\s+\$?\d+(?:[,.]\d+)?\s*(?:k|m|mm)?\b",
    re.I,
)
_FAKE_NAME_RE = re.compile(
    r"\b(?:acme|globex|initech|umbrella|wayne enterprises|stark industries)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class CaseStudyDraft:
    """A source-free case-study draft."""

    label: CaseStudyLabel
    source_available: bool
    evidence_strength: str

    def markdown(self) -> str:
        """Render the draft as Markdown."""

        lines = [
            "# CodeTrials Case Study Draft",
            "",
            "## label",
            "",
            f"`{self.label}`",
            "",
            "## context",
            "",
            (
                "This draft is a Launch Kit artifact for an AI Coding Agent Security Assessment. "
                "It is source-free and should not be presented as a customer story unless the "
                "buyer explicitly approves the final wording."
            ),
            "",
            "## assessment narrative",
            "",
            _assessment_narrative(self),
            "",
            "## evidence summary",
            "",
            _evidence_summary(self),
            "",
            "## outcome status",
            "",
            _outcome_status(self),
            "",
            "## limitations",
            "",
            (
                "- This draft does not claim customer approval, ROI, revenue impact, production "
                "usage, legal opinion, audit approval, compliance certification, or risk "
                "elimination."
            ),
            "- Do not add company names, person names, emails, URLs, source, prompts, logs, diffs, "
            "secrets, private comments, or hidden test output.",
            "",
            "## next steps",
            "",
            (
                "- Review the draft with the buyer, remove anything unverified, and keep the label "
                "as a candidate status until explicit approval exists."
            ),
            "- Use the pilot summary and assessment package to decide whether to pursue a paid "
            "assessment, narrower pilot, or no-fit closeout.",
            "",
        ]
        return "\n".join(lines).rstrip() + "\n"


def generate_case_study_draft(
    source: Path,
    label: CaseStudyLabel | str = "local_demo",
) -> CaseStudyDraft:
    """Generate an honest source-free case-study draft."""

    if label not in CASE_STUDY_LABELS:
        supported = ", ".join(CASE_STUDY_LABELS)
        raise ValueError(f"unknown case-study label: {label}; supported labels: {supported}")
    source_available = source.is_file()
    text = source.read_text(encoding="utf-8") if source_available else ""
    issues = validate_case_study_text(text, require_sections=False)
    if issues:
        raise ValueError(f"source pilot summary contains unsupported claim(s): {', '.join(issues)}")
    return CaseStudyDraft(
        label=label,
        source_available=source_available,
        evidence_strength=_extract_strength(text),
    )


def write_case_study_draft(
    source: Path,
    out: Path,
    label: CaseStudyLabel | str = "local_demo",
) -> Path:
    """Write the case-study draft Markdown."""

    draft = generate_case_study_draft(source, label)
    text = draft.markdown()
    issues = validate_case_study_text(text)
    if issues:
        raise ValueError(f"case-study draft contains unsupported claim(s): {', '.join(issues)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def validate_case_study_file(path: Path) -> tuple[str, ...]:
    """Validate a generated case-study draft."""

    if not path.is_file():
        return (f"missing case-study draft: {path}",)
    return validate_case_study_text(path.read_text(encoding="utf-8"))


def validate_case_study_text(text: str, *, require_sections: bool = True) -> tuple[str, ...]:
    """Return fake-claim, private-data, or missing-section issues."""

    lowered = text.lower()
    issues: list[str] = []
    issues.extend(phrase for phrase in FORBIDDEN_CASE_STUDY_PHRASES if phrase in lowered)
    if _EMAIL_RE.search(text):
        issues.append("email")
    if _URL_RE.search(text):
        issues.append("url")
    if _ROI_RE.search(text):
        issues.append("roi_claim")
    if _MONEY_CLAIM_RE.search(text):
        issues.append("money_claim")
    if _FAKE_NAME_RE.search(text):
        issues.append("fake_customer_name")
    if require_sections:
        issues.extend(
            f"missing section: {section}"
            for section in CASE_STUDY_SECTIONS
            if f"## {section}" not in text
        )
        labels = {f"`{label}`" for label in CASE_STUDY_LABELS}
        if not any(label in text for label in labels):
            issues.append("missing allowed label")
    return tuple(dict.fromkeys(issues))


def _extract_strength(text: str) -> str:
    lowered = text.lower()
    for strength in ("strong", "partial", "weak", "missing"):
        if (
            f"evidence strength: `{strength}`" in lowered
            or f"evidence strength: {strength}" in lowered
        ):
            return strength
    return "unknown"


def _assessment_narrative(draft: CaseStudyDraft) -> str:
    if not draft.source_available:
        return (
            "- Pilot summary source was unavailable. Treat this as a placeholder draft until an "
            "assessment package and pilot summary are generated."
        )
    return (
        "- CodeTrials packaged assessment evidence into source-free Launch artifacts and produced "
        f"a pilot summary with `{draft.evidence_strength}` evidence strength."
    )


def _evidence_summary(draft: CaseStudyDraft) -> str:
    if not draft.source_available:
        return "- No evidence is summarized yet because the pilot summary was not found."
    return (
        "- Evidence should be described only through categories, counts, hashes, proof status, "
        "risk buckets, remediation categories, limitations, and buyer-reviewed summaries."
    )


def _outcome_status(draft: CaseStudyDraft) -> str:
    if draft.label == "customer_approved":
        return (
            "- Label indicates customer-approved wording is expected, but this generated draft "
            "still contains no customer name, logo, ROI, revenue, or production-success claim."
        )
    return (
        f"- Current status is `{draft.label}`. This is not a customer-approved case study and "
        "should be used only for internal review, discovery, or candidate pilot follow-up."
    )
