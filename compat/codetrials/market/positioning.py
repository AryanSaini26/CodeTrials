"""Public Launch Surface positioning generation.

Positioning assets are buyer-facing and source-free. They describe the narrow AI Coding Agent
Security Assessment wedge without claiming customers, revenue, production adoption, compliance
certification, or a broad all-in-one platform promise.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

UNSUPPORTED_POSITIONING_PHRASES: tuple[str, ...] = (
    "all-in-one platform",
    "does everything",
    "solves every",
    "guaranteed secure",
    "soc 2 certified",
    "iso certified",
    "eu ai act compliant",
    "auditor approved",
    "production proven",
    "trusted by",
    "customers include",
    "revenue guaranteed",
    "millions of users",
    "stores source code",
    "stores prompts",
)


class MarketPositioning(BaseModel):
    """Buyer-facing positioning for the AI Coding Agent Security Assessment wedge."""

    model_config = ConfigDict(extra="forbid")

    one_sentence_pitch: str
    buyer_sentence: str
    problem_statement: str
    why_now: str
    who_it_is_for: list[str]
    who_it_is_not_for: list[str]
    core_differentiators: list[str]
    privacy_promise: str
    assessment_deliverables: list[str]
    primary_cta: str
    secondary_cta: str

    @field_validator(
        "one_sentence_pitch",
        "buyer_sentence",
        "problem_statement",
        "why_now",
        "privacy_promise",
        "primary_cta",
        "secondary_cta",
    )
    @classmethod
    def text_is_clear_and_safe(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("positioning text fields must not be blank")
        issues = validate_positioning_text(value)
        if issues:
            raise ValueError(f"unsupported positioning claim(s): {', '.join(issues)}")
        return value

    @field_validator("who_it_is_for", "who_it_is_not_for", "core_differentiators")
    @classmethod
    def lists_are_clear_and_safe(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("positioning lists must not be empty")
        for item in value:
            if not item.strip():
                raise ValueError("positioning list items must not be blank")
            issues = validate_positioning_text(item)
            if issues:
                raise ValueError(f"unsupported positioning claim(s): {', '.join(issues)}")
        return value

    @field_validator("assessment_deliverables")
    @classmethod
    def deliverables_are_clear_and_safe(cls, value: list[str]) -> list[str]:
        if len(value) < 3:
            raise ValueError("at least three assessment deliverables are required")
        for item in value:
            if not item.strip():
                raise ValueError("assessment deliverables must not be blank")
            issues = validate_positioning_text(item)
            if issues:
                raise ValueError(f"unsupported positioning claim(s): {', '.join(issues)}")
        return value


@dataclass(frozen=True, slots=True)
class PositioningExplanation:
    """Concise positioning quality explanation."""

    state: str
    checks: tuple[str, ...]
    summary: str

    def as_dict(self) -> dict[str, object]:
        return {"state": self.state, "checks": list(self.checks), "summary": self.summary}


def validate_positioning_text(text: str) -> list[str]:
    """Return unsupported public positioning phrases found in text."""

    lowered = text.lower()
    return [phrase for phrase in UNSUPPORTED_POSITIONING_PHRASES if phrase in lowered]


def generate_positioning(
    offer: str = "ai-coding-agent-security-assessment",
) -> MarketPositioning:
    """Generate deterministic positioning for the narrow assessment offer."""

    if offer != "ai-coding-agent-security-assessment":
        raise ValueError(f"unsupported market offer: {offer}")
    positioning = MarketPositioning(
        one_sentence_pitch=(
            "CodeTrials provides an AI Coding Agent Security Assessment that helps teams assess "
            "agent risk with source-free telemetry, control validation, and trust evidence across "
            "GitHub, MCP, CI, and agent workflows."
        ),
        buyer_sentence=(
            "For AppSec, platform, AI governance, and startup engineering leaders rolling out AI "
            "coding agents, CodeTrials turns risky agent activity into local, reviewable evidence "
            "without collecting private implementation details."
        ),
        problem_statement=(
            "AI coding agents can touch code, tools, credentials, CI, and pull requests faster "
            "than existing review workflows can explain what happened or prove controls worked."
        ),
        why_now=(
            "Agent adoption is moving from experiments to team workflows, but security teams need "
            "practical visibility before expanding access to repositories, MCP tools, and CI."
        ),
        who_it_is_for=[
            "AppSec teams reviewing AI coding-agent rollout risk.",
            "Platform teams responsible for GitHub, MCP, CI, and agent workflow guardrails.",
            "AI governance leads who need evidence without private source artifacts.",
            "Startup CTOs deciding whether a narrow assessment should precede broader rollout.",
        ],
        who_it_is_not_for=[
            "Teams looking for hosted SaaS billing or a full CRM.",
            "Teams requiring automated outbound sales campaigns.",
            "Teams asking CodeTrials to certify compliance or replace formal audit work.",
        ],
        core_differentiators=[
            "Source-free telemetry summaries instead of source, prompts, logs, diffs, names, "
            "or URLs.",
            "Local-first evidence packaging across GitHub, MCP, CI, and agent workflow surfaces.",
            "Risk findings, control validation, and proof artifacts designed for buyer review.",
            "Launch and pilot workflows that reuse existing CodeTrials assessment infrastructure.",
        ],
        privacy_promise=(
            "Public and buyer-facing artifacts use labels, buckets, hashes, and summaries; they do "
            "not store source code, prompts, raw logs, diffs, repo names, URLs, secrets, names, "
            "emails, private customer data, customer claims, revenue claims, or production claims."
        ),
        assessment_deliverables=[
            "Source-free risk and behavior summary for selected AI coding-agent workflows.",
            "Control-validation evidence across approved GitHub, MCP, CI, and agent telemetry.",
            "Buyer-ready report, proof package, limitations, and recommended next-step plan.",
            "Pilot scope and success criteria when the assessment suggests a deeper evaluation.",
        ],
        primary_cta="Request a 20-minute source-free demo.",
        secondary_cta="Review a local sample assessment report.",
    )
    issues = validate_positioning(positioning)
    if issues:
        raise ValueError(f"generated positioning is not public-safe: {', '.join(issues)}")
    return positioning


def validate_positioning(positioning: MarketPositioning) -> list[str]:
    """Return validation issues for generated or loaded positioning."""

    issues: list[str] = []
    text = json.dumps(positioning.model_dump(mode="json"), sort_keys=True)
    issues.extend(validate_positioning_text(text))
    if "source-free" not in text.lower():
        issues.append("missing source-free privacy promise")
    if "AI Coding Agent Security Assessment".lower() not in text.lower():
        issues.append("missing narrow assessment wedge")
    if len(positioning.core_differentiators) < 3:
        issues.append("at least three differentiators are required")
    return sorted(set(issues))


def positioning_to_json(positioning: MarketPositioning) -> str:
    """Render positioning as stable JSON."""

    return json.dumps(positioning.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"


def positioning_to_markdown(positioning: MarketPositioning) -> str:
    """Render positioning as buyer-facing Markdown."""

    lines = [
        "# CodeTrials Public Launch Positioning",
        "",
        f"**One-sentence pitch:** {positioning.one_sentence_pitch}",
        "",
        f"**Buyer sentence:** {positioning.buyer_sentence}",
        "",
        "## Problem statement",
        "",
        positioning.problem_statement,
        "",
        "## Why now",
        "",
        positioning.why_now,
        "",
        "## Who it is for",
        "",
    ]
    lines.extend(f"- {item}" for item in positioning.who_it_is_for)
    lines.extend(["", "## Who it is not for", ""])
    lines.extend(f"- {item}" for item in positioning.who_it_is_not_for)
    lines.extend(["", "## Core differentiators", ""])
    lines.extend(f"- {item}" for item in positioning.core_differentiators)
    lines.extend(["", "## Privacy promise", "", positioning.privacy_promise, ""])
    lines.extend(["## Assessment deliverables", ""])
    lines.extend(f"- {item}" for item in positioning.assessment_deliverables)
    lines.extend(
        [
            "",
            "## Calls to action",
            "",
            f"- Primary: {positioning.primary_cta}",
            f"- Secondary: {positioning.secondary_cta}",
            "",
        ]
    )
    return "\n".join(lines)


def positioning_to_html(positioning: MarketPositioning) -> str:
    """Render positioning as standalone source-free HTML."""

    markdown = positioning_to_markdown(positioning)
    paragraphs: list[str] = []
    for line in markdown.splitlines():
        if line.startswith("# "):
            paragraphs.append(f"<h1>{escape(line[2:])}</h1>")
        elif line.startswith("## "):
            paragraphs.append(f"<h2>{escape(line[3:])}</h2>")
        elif line.startswith("- "):
            paragraphs.append(f"<p>• {escape(line[2:])}</p>")
        elif line.strip():
            paragraphs.append(f"<p>{escape(line)}</p>")
    body = "\n".join(paragraphs)
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials Public Launch Positioning</title></head><body>"
        f"{body}</body></html>\n"
    )


def load_positioning(path: Path) -> MarketPositioning:
    """Load positioning JSON from disk."""

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid positioning json: {error}") from error
    try:
        positioning = MarketPositioning.model_validate(raw)
    except ValidationError as error:
        messages = "; ".join(
            f"{'.'.join(str(part) for part in issue['loc'])}: {issue['msg']} [{issue['type']}]"
            for issue in error.errors()
        )
        raise ValueError(messages or "invalid positioning") from error
    issues = validate_positioning(positioning)
    if issues:
        raise ValueError(f"invalid positioning: {', '.join(issues)}")
    return positioning


def explain_positioning(path: Path) -> PositioningExplanation:
    """Load and explain positioning quality."""

    positioning = load_positioning(path)
    checks = (
        "narrow assessment wedge present",
        "source-free privacy promise present",
        f"{len(positioning.core_differentiators)} differentiators",
        f"{len(positioning.assessment_deliverables)} assessment deliverables",
    )
    return PositioningExplanation(
        state="positioning_ready",
        checks=checks,
        summary="Positioning is narrow, public-safe, and centered on the assessment offer.",
    )


def write_positioning_json(path: Path, *, offer: str) -> Path:
    """Generate and write positioning JSON."""

    positioning = generate_positioning(offer)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(positioning_to_json(positioning), encoding="utf-8")
    return path


def export_positioning(path: Path, out: Path, *, format_name: str) -> Path:
    """Export positioning JSON to Markdown, HTML, or stable JSON."""

    positioning = load_positioning(path)
    if format_name == "markdown":
        text = positioning_to_markdown(positioning)
    elif format_name == "html":
        text = positioning_to_html(positioning)
    elif format_name == "json":
        text = positioning_to_json(positioning)
    else:
        raise ValueError(f"unsupported positioning export format: {format_name}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out
