"""Source-free outreach sequence packaging for the Public Launch Surface."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

from codetrials.launch.outreach import validate_outreach_text
from codetrials.launch.personas import get_persona
from codetrials.market.demo_request import PersonaCategory
from codetrials.market.positioning import validate_positioning_text
from codetrials.risk import scan_and_redact

OutreachSequenceStage = Literal[
    "initial",
    "followup_1",
    "followup_2",
    "post_demo",
    "pilot_proposal",
    "closed_lost_learning",
]

OUTREACH_SEQUENCE_STAGES: tuple[OutreachSequenceStage, ...] = (
    "initial",
    "followup_1",
    "followup_2",
    "post_demo",
    "pilot_proposal",
    "closed_lost_learning",
)

_PRIVATE_PATTERN = re.compile(
    r"(?i)(https?://|www\.|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|company_name|"
    r"customer_name|repo_name|repository_name|calendar\.|calendly|linkedin\.com)"
)
_AUTOMATION_PATTERN = re.compile(
    r"(?i)(automated sending|auto-send|autoresponder|mail merge|mass email|email blast|"
    r"scrape|scraping|sequence automation|bulk send)"
)


@dataclass(frozen=True, slots=True)
class OutreachSequenceMessage:
    """One public-safe message in a founder-led outreach sequence."""

    stage: OutreachSequenceStage
    subject: str
    body: str

    def markdown(self) -> str:
        return f"## Stage: {self.stage}\n\nSubject: {self.subject}\n\n{self.body}\n"


@dataclass(frozen=True, slots=True)
class OutreachSequence:
    """A complete, manually reviewed outreach sequence for one persona bucket."""

    persona_category: PersonaCategory
    messages: tuple[OutreachSequenceMessage, ...]

    def markdown(self) -> str:
        persona = get_persona(self.persona_category)
        sections = "\n".join(message.markdown().rstrip() + "\n" for message in self.messages)
        return (
            "# CodeTrials Founder-Led Outreach Sequence\n\n"
            "Label: local_demo / sample. Source-free and manually reviewed before use.\n\n"
            f"Persona: `{self.persona_category}` — {persona.title}.\n\n"
            "Use: copy/edit one message at a time after human review. Do not automate sending, "
            "collect recipient lists from public pages, invent traction, or add names, emails, "
            "companies, URLs, repositories, source code, prompts, raw logs, diffs, or secrets.\n\n"
            f"{sections}"
        ).rstrip() + "\n"


def generate_outreach_sequence(persona: str = "appsec") -> OutreachSequence:
    """Generate the complete source-free outreach sequence for one persona bucket."""

    persona_category = _normalize_persona(persona)
    messages = tuple(
        OutreachSequenceMessage(
            stage=stage,
            subject=_subject_for(stage),
            body=_body_for(stage, persona_category),
        )
        for stage in OUTREACH_SEQUENCE_STAGES
    )
    sequence = OutreachSequence(persona_category=persona_category, messages=messages)
    issues = validate_outreach_sequence_text(sequence.markdown())
    if issues:
        raise ValueError(f"invalid outreach sequence: {', '.join(issues)}")
    return sequence


def write_outreach_sequence(out: Path, *, persona: str = "appsec") -> Path:
    """Write a persona-specific outreach sequence Markdown artifact."""

    text = generate_outreach_sequence(persona).markdown()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def validate_outreach_sequence(path: Path) -> list[str]:
    """Validate a generated outreach sequence Markdown file."""

    if not path.is_file():
        return [f"outreach sequence not found: {path}"]
    return validate_outreach_sequence_text(path.read_text(encoding="utf-8"))


def validate_outreach_sequence_text(text: str) -> list[str]:
    """Return source-free, honesty, and stage-completeness issues for outreach text."""

    issues: list[str] = []
    lowered = text.lower()
    if "local_demo" not in lowered or "source-free" not in lowered:
        issues.append("missing local_demo/source-free label")
    for stage in OUTREACH_SEQUENCE_STAGES:
        if f"stage: {stage}" not in lowered:
            issues.append(f"missing stage {stage}")
    if _PRIVATE_PATTERN.search(text):
        issues.append("contains private-contact or external-link text")
    if _AUTOMATION_PATTERN.search(text):
        issues.append("contains automated-sending language")
    if scan_and_redact(text, "market-outreach-sequence").matches:
        issues.append("contains secret-like text")
    issues.extend(validate_outreach_text(text))
    issues.extend(validate_positioning_text(text))
    issues.extend(_conciseness_issues(text))
    return sorted(set(issues))


def _normalize_persona(persona: str) -> PersonaCategory:
    aliases = {
        "platform": "platform_lead",
        "platform-lead": "platform_lead",
        "dev_productivity": "developer_productivity",
        "governance": "ai_governance",
        "cto": "startup_cto",
        "startup-cto": "startup_cto",
    }
    normalized_input = persona.strip().lower().replace("-", "_")
    normalized = aliases.get(normalized_input, normalized_input)
    allowed = {"appsec", "platform_lead", "developer_productivity", "ai_governance", "startup_cto"}
    if normalized not in allowed:
        raise ValueError(f"unsupported outreach-sequence persona: {persona}")
    return cast(PersonaCategory, normalized)


def _subject_for(stage: OutreachSequenceStage) -> str:
    subjects = {
        "initial": "Source-free feedback on AI coding-agent security?",
        "followup_1": "Worth a 20-minute product feedback call?",
        "followup_2": "Should I close the loop?",
        "post_demo": "Thanks for reviewing the sample CodeTrials flow",
        "pilot_proposal": "Source-free pilot package for review",
        "closed_lost_learning": "One learning question before I close this out",
    }
    return subjects[stage]


def _body_for(stage: OutreachSequenceStage, persona_category: PersonaCategory) -> str:
    persona = get_persona(persona_category)
    angle = _first_sentence(persona.preferred_demo_angle)
    if stage == "initial":
        return (
            f"I'm building CodeTrials for {persona.title} teams evaluating AI coding agents. "
            "It packages local, source-free evidence across GitHub, MCP, CI, agent sessions, "
            "policy decisions, and reports without asking for source code, prompts, raw logs, "
            "diffs, repositories, names, emails, companies, URLs, or secrets.\n\n"
            f"Would a short feedback call be useful? I can show a local_demo sample: {angle}"
        )
    if stage == "followup_1":
        return (
            "Quick follow-up in case this is relevant. The narrow ask is candid feedback on "
            "whether source-free assessment evidence would help evaluate AI coding-agent rollout "
            f"risk for {persona.title} teams. No pitch deck is required."
        )
    if stage == "followup_2":
        return (
            "Last nudge from me. If this is not useful, no problem; I will close the loop. If it "
            "is useful, the next step is a manual review of a local_demo sample report and a few "
            "questions about what evidence would matter."
        )
    if stage == "post_demo":
        return (
            "Thanks for reviewing the CodeTrials local_demo sample. The most useful next feedback "
            "would be whether the report gallery, trust evidence, runtime gateway decisions, and "
            "security-review package answer the questions your team would actually ask."
        )
    if stage == "pilot_proposal":
        return (
            "I drafted a source-free pilot package with scope, mutual action plan, success "
            "criteria, security-review package, proposal, follow-up draft, and decision checklist. "
            "The package is meant to be trimmed, not rubber-stamped."
        )
    if stage == "closed_lost_learning":
        return (
            "I am closing this out for now. If you are willing to share one category-only reason, "
            "what made CodeTrials not a fit: timing, priority, data boundary, budget, missing "
            "feature, or unclear value?"
        )
    raise ValueError(f"unknown outreach sequence stage: {stage}")


def _conciseness_issues(text: str) -> list[str]:
    issues: list[str] = []
    current_stage = ""
    body_words = 0
    in_body = False
    for line in text.splitlines():
        lowered = line.strip().lower()
        if lowered.startswith("## stage:"):
            if current_stage and body_words > 95:
                issues.append(f"{current_stage} body is too long")
            current_stage = lowered.removeprefix("## stage:").strip()
            body_words = 0
            in_body = False
            continue
        if lowered.startswith("subject:"):
            if len(line.removeprefix("Subject:").strip()) > 80:
                issues.append(f"{current_stage} subject is too long")
            in_body = False
            continue
        if current_stage and lowered and not lowered.startswith("#"):
            in_body = True
        if in_body:
            body_words += len(line.split())
    if current_stage and body_words > 95:
        issues.append(f"{current_stage} body is too long")
    return issues


def _first_sentence(text: str) -> str:
    stripped = text.strip()
    if "." not in stripped:
        return stripped
    return stripped.split(".", 1)[0].strip() + "."
