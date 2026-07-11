"""Source-free sales-call workflow assets for the Public Launch Surface."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from codetrials.market.demo_request import (
    InterestBucket,
    NeedBucket,
    NextStep,
    PersonaCategory,
    UsageBucket,
)
from codetrials.market.positioning import validate_positioning_text
from codetrials.risk import scan_and_redact

SALES_CALL_PLAN_SECTIONS: tuple[str, ...] = (
    "goal",
    "opening",
    "discovery_questions",
    "demo_path",
    "qualification_signals",
    "red_flags",
    "next_step_options",
)

NotesSummaryBucket = Literal["unknown", "curious", "urgent", "blocked", "not_fit"]
QualificationBucket = Literal["low", "medium", "high", "disqualified"]

_PRIVATE_PATTERN = re.compile(
    r"(?i)(https?://|www\.|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|company_name|"
    r"customer_name|repo_name|repository_name)"
)
_JSON_BLOCK = re.compile(r"```json\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


class SalesCallNotes(BaseModel):
    """Structured source-free discovery/demo call notes."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    persona_category: PersonaCategory
    agent_usage: UsageBucket = "unknown"
    github_agent_pr_usage: UsageBucket = "unknown"
    mcp_usage: UsageBucket = "unknown"
    ci_usage: UsageBucket = "unknown"
    security_review_need: NeedBucket = "unknown"
    pilot_interest: InterestBucket = "unknown"
    privacy_requirements: list[str]
    red_flags: list[str] = []
    notes_summary_bucket: NotesSummaryBucket = "unknown"
    next_step_preference: NextStep = "review_sample_report"

    @field_validator("privacy_requirements", "red_flags")
    @classmethod
    def list_values_are_public_safe(cls, value: list[str]) -> list[str]:
        deduped: list[str] = []
        for item in value:
            if not item.strip():
                raise ValueError("list values must not be blank")
            _reject_private_text(item)
            if item not in deduped:
                deduped.append(item)
        return deduped


class SalesCallScore(BaseModel):
    """Source-free scored call outcome."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    persona_category: PersonaCategory
    qualification_bucket: QualificationBucket
    recommended_next_step: NextStep
    score: int
    reasons: list[str]
    red_flag_count: int
    source_free: bool


def _reject_private_text(value: str) -> None:
    if _PRIVATE_PATTERN.search(value) or scan_and_redact(value, "market-sales-call").matches:
        raise ValueError(
            "sales-call assets must remain source-free; remove names, emails, companies, URLs, "
            "repositories, raw notes, or secrets"
        )


def _normalize_persona(persona: str) -> PersonaCategory:
    aliases = {
        "platform": "platform_lead",
        "dev_productivity": "developer_productivity",
        "governance": "ai_governance",
        "cto": "startup_cto",
    }
    normalized_input = persona.strip().lower().replace("-", "_")
    normalized = aliases.get(normalized_input, normalized_input)
    allowed = {"appsec", "platform_lead", "developer_productivity", "ai_governance", "startup_cto"}
    if normalized not in allowed:
        raise ValueError(f"unsupported sales-call persona: {persona}")
    return cast(PersonaCategory, normalized)


def _title(section: str) -> str:
    return section.replace("_", " ").title()


def _persona_goal(persona: PersonaCategory) -> str:
    goals = {
        "appsec": "Understand coding-agent security-review pain and map it to assessment evidence.",
        "platform_lead": (
            "Understand rollout guardrails across GitHub, MCP, CI, and agent workflows."
        ),
        "developer_productivity": (
            "Connect productivity rollout goals to trustworthy agent controls."
        ),
        "ai_governance": "Map governance evidence needs to source-free assessment deliverables.",
        "startup_cto": "Decide whether a narrow assessment should precede broader agent rollout.",
    }
    return goals[persona]


def call_plan_sections(persona: str = "appsec") -> dict[str, str]:
    """Return persona-specific source-free sales-call plan sections."""

    persona_category = _normalize_persona(persona)
    return {
        "goal": _persona_goal(persona_category),
        "opening": (
            "Frame CodeTrials as a source-free AI Coding Agent Security Assessment. Confirm that "
            "the call will not request source code, prompts, raw logs, diffs, repo names, URLs, "
            "secrets, names, emails, or company identifiers."
        ),
        "discovery_questions": "\n".join(
            [
                "- Which coding-agent workflows are moving from experiment to team usage?",
                "- Where do GitHub, MCP, CI, credentials, or review controls feel least visible?",
                "- What evidence would make expansion safer for security and engineering leaders?",
                "- What privacy constraints should the assessment preserve?",
            ]
        ),
        "demo_path": (
            "Show the local_demo microsite, sample report gallery, source-free telemetry summary, "
            "risk findings, proof references, Trust Center view, and assessment deliverables."
        ),
        "qualification_signals": (
            "High fit: active or near-term agent rollout, security-review pressure, concrete "
            "control questions, and willingness to review source-free sample evidence."
        ),
        "red_flags": (
            "Low fit: asks for broad all-in-one automation, wants formal certification, requires "
            "public customer claims, or needs hosted SaaS features before a local assessment."
        ),
        "next_step_options": (
            "Offer a sample-report review, discovery follow-up, assessment scoping, or pilot "
            "conversion path depending on urgency and privacy requirements."
        ),
    }


def render_call_plan(persona: str = "appsec") -> str:
    """Render a persona-specific call plan."""

    sections = call_plan_sections(persona)
    lines = [
        "# CodeTrials Source-Free Discovery Call Plan",
        "",
        "Label: local_demo / sample. Public-safe and source-free.",
        "",
    ]
    for section in SALES_CALL_PLAN_SECTIONS:
        lines.extend([f"## {_title(section)}", "", sections[section], ""])
    return "\n".join(lines).rstrip() + "\n"


def write_call_plan(out: Path, *, persona: str = "appsec") -> Path:
    """Write a persona-specific call plan."""

    text = render_call_plan(persona)
    issues = validate_sales_call_text(text)
    if issues:
        raise ValueError(f"invalid call plan: {', '.join(issues)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def sample_notes(persona: str = "appsec") -> SalesCallNotes:
    """Create source-free structured sample call notes."""

    return SalesCallNotes(
        persona_category=_normalize_persona(persona),
        agent_usage="active",
        github_agent_pr_usage="experimental",
        mcp_usage="unknown",
        ci_usage="experimental",
        security_review_need="high",
        pilot_interest="assessment",
        privacy_requirements=["source_free", "no_source_code", "no_prompts", "no_raw_logs"],
        red_flags=[],
        notes_summary_bucket="curious",
        next_step_preference="discovery_call",
    )


def render_notes_template(persona: str = "appsec") -> str:
    """Render an editable structured notes template."""

    payload = json.dumps(sample_notes(persona).model_dump(mode="json"), indent=2, sort_keys=True)
    return (
        "# CodeTrials Source-Free Call Notes Template\n\n"
        "Label: local_demo / sample. Keep notes category-only and source-free.\n\n"
        "Do not add names, emails, companies, URLs, repositories, source code, prompts, raw logs, "
        "diffs, or secrets. Edit only the JSON bucket values below.\n\n"
        "```json\n"
        f"{payload}\n"
        "```\n"
    )


def write_notes_template(out: Path, *, persona: str = "appsec") -> Path:
    """Write the editable call-notes template."""

    text = render_notes_template(persona)
    issues = validate_sales_call_text(text)
    if issues:
        raise ValueError(f"invalid notes template: {', '.join(issues)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def load_call_notes(path: Path) -> SalesCallNotes:
    """Load structured source-free notes from a Markdown JSON block or raw JSON."""

    if not path.is_file():
        raise ValueError(f"call notes not found: {path}")
    text = path.read_text(encoding="utf-8")
    _reject_private_text(text)
    match = _JSON_BLOCK.search(text)
    raw_text = match.group(1) if match else text
    try:
        raw = json.loads(raw_text)
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid call notes json: {error}") from error
    try:
        return SalesCallNotes.model_validate(raw)
    except ValidationError as error:
        messages = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} [{issue['type']}]"
            for issue in error.errors()
        )
        raise ValueError(messages or "invalid call notes") from error


def score_call_notes(notes: SalesCallNotes) -> SalesCallScore:
    """Score structured call notes into a source-free qualification result."""

    score = 40
    reasons: list[str] = []
    if notes.security_review_need in {"high", "urgent"}:
        score += 25
        reasons.append("security_review_need_high")
    elif notes.security_review_need == "medium":
        score += 15
        reasons.append("security_review_need_medium")
    if notes.agent_usage in {"active", "advanced"} or notes.github_agent_pr_usage in {
        "active",
        "advanced",
    }:
        score += 15
        reasons.append("agent_usage_present")
    if notes.pilot_interest in {"assessment", "pilot_candidate"}:
        score += 15
        reasons.append("pilot_interest_present")
    if notes.notes_summary_bucket == "urgent":
        score += 10
        reasons.append("urgent_timing")
    red_flag_count = len(notes.red_flags)
    if red_flag_count:
        score -= min(40, red_flag_count * 15)
        reasons.append("red_flags_present")
    score = max(0, min(100, score))
    if red_flag_count >= 2 or notes.notes_summary_bucket == "not_fit":
        qualification: QualificationBucket = "disqualified"
        recommended_next_step: NextStep = "review_sample_report"
    elif score >= 80:
        qualification = "high"
        recommended_next_step = notes.next_step_preference
    elif score >= 60:
        qualification = "medium"
        recommended_next_step = "discovery_call"
    else:
        qualification = "low"
        recommended_next_step = "review_sample_report"
    return SalesCallScore(
        persona_category=notes.persona_category,
        qualification_bucket=qualification,
        recommended_next_step=recommended_next_step,
        score=score,
        reasons=reasons or ["insufficient_signal"],
        red_flag_count=red_flag_count,
        source_free=True,
    )


def score_notes_file(source: Path, out: Path) -> SalesCallScore:
    """Score a notes file and write JSON output."""

    score = score_call_notes(load_call_notes(source))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(score.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return score


def validate_sales_call_text(text: str) -> list[str]:
    """Validate public-safe sales-call text."""

    issues: list[str] = []
    lowered = text.lower()
    if "local_demo" not in lowered or "sample" not in lowered:
        issues.append("missing local_demo/sample label")
    if "source-free" not in lowered:
        issues.append("missing source-free privacy language")
    if _PRIVATE_PATTERN.search(text):
        issues.append("contains private-contact text")
    if scan_and_redact(text, "market-sales-call-text").matches:
        issues.append("contains secret-like text")
    issues.extend(validate_positioning_text(text))
    return sorted(set(issues))
