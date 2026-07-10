"""Public landing page copy generation for CodeTrials."""

from __future__ import annotations

from html import escape
from pathlib import Path

from codetrials.market.positioning import generate_positioning, validate_positioning_text

LANDING_PAGE_SECTIONS: tuple[str, ...] = (
    "hero",
    "problem",
    "why_now",
    "how_it_works",
    "what_it_checks",
    "what_you_get",
    "privacy_model",
    "sample_outputs",
    "who_it_is_for",
    "pilot_offer",
    "faq",
    "cta",
)

PRIMARY_CTA = "Request a 20-minute source-free demo."


def _section_title(section: str) -> str:
    return section.replace("_", " ").title()


def landing_page_sections(profile: str = "security-platform") -> dict[str, str]:
    """Return deterministic source-free landing-page sections."""

    if profile not in {"security-platform", "appsec", "platform", "startup-cto"}:
        raise ValueError(f"unsupported landing page profile: {profile}")
    positioning = generate_positioning()
    return {
        "hero": (
            "# CodeTrials AI Coding Agent Security Assessment\n\n"
            f"{positioning.one_sentence_pitch}\n\n"
            f"Primary CTA: {PRIMARY_CTA}\n"
        ),
        "problem": positioning.problem_statement,
        "why_now": positioning.why_now,
        "how_it_works": (
            "CodeTrials packages existing local-first evidence from GitHub, MCP, CI, agent "
            "telemetry, Gateway decisions, ADR findings, Trust Center controls, and Launch Kit "
            "pilot workflows into buyer-readable assessment artifacts."
        ),
        "what_it_checks": (
            "The assessment checks risky agent behavior, tool and credential boundaries, CI and "
            "pull-request signals, control coverage, evidence freshness, and proof readiness."
        ),
        "what_you_get": (
            "You get a source-free report, evidence summary, proof package, limitations, "
            "recommended next steps, and optional pilot scope."
        ),
        "privacy_model": positioning.privacy_promise,
        "sample_outputs": (
            "Sample outputs include a local demo report, source-free risk highlights, trust "
            "evidence summary, gateway decision examples, and pilot-readiness checklist."
        ),
        "who_it_is_for": "\n".join(f"- {item}" for item in positioning.who_it_is_for),
        "pilot_offer": (
            "Start with a narrow assessment or design-partner candidate pilot. The pilot stays "
            "source-free unless a buyer separately approves a deeper local evaluation."
        ),
        "faq": (
            "Q: Does CodeTrials store source code, prompts, raw logs, diffs, repo names, URLs, "
            "secrets, names, or emails?\n"
            "A: No. Public artifacts use summaries, labels, buckets, hashes, and sample data.\n\n"
            "Q: Is this a compliance certification?\n"
            "A: No. It is practical assessment evidence, not formal audit approval."
        ),
        "cta": PRIMARY_CTA,
    }


def render_landing_page_markdown(profile: str = "security-platform") -> str:
    """Render the public landing page as Markdown."""

    sections = landing_page_sections(profile)
    lines: list[str] = []
    for section in LANDING_PAGE_SECTIONS:
        body = sections[section]
        if section == "hero":
            lines.append(body)
        else:
            lines.extend([f"## {_section_title(section)}", "", body, ""])
    return "\n".join(lines).strip() + "\n"


def render_landing_page_html(profile: str = "security-platform") -> str:
    """Render the public landing page as standalone HTML."""

    markdown = render_landing_page_markdown(profile)
    parts: list[str] = []
    for line in markdown.splitlines():
        if line.startswith("# "):
            parts.append(f"<h1>{escape(line[2:])}</h1>")
        elif line.startswith("## "):
            parts.append(f"<h2>{escape(line[3:])}</h2>")
        elif line.startswith("- "):
            parts.append(f"<p>• {escape(line[2:])}</p>")
        elif line.strip():
            parts.append(f"<p>{escape(line)}</p>")
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>CodeTrials AI Coding Agent Security Assessment</title></head><body>"
        f"{''.join(parts)}</body></html>\n"
    )


def validate_landing_page_text(text: str) -> list[str]:
    """Return landing-page validation issues."""

    issues: list[str] = []
    lowered = text.lower()
    for section in LANDING_PAGE_SECTIONS:
        if section == "hero":
            if "# codetrials ai coding agent security assessment" not in lowered:
                issues.append("missing hero")
        elif f"## {_section_title(section).lower()}" not in lowered:
            issues.append(f"missing {section}")
    if lowered.count(PRIMARY_CTA.lower()) != 2:
        issues.append("landing page must include one clear CTA in hero plus the CTA section")
    if "privacy model" not in lowered or "source-free" not in lowered:
        issues.append("missing source-free privacy model")
    if "sample outputs" not in lowered:
        issues.append("missing sample outputs")
    issues.extend(validate_positioning_text(text))
    return sorted(set(issues))


def validate_landing_page(path: Path) -> list[str]:
    """Validate a Markdown or HTML landing page file."""

    if not path.is_file():
        return [f"landing page not found: {path}"]
    return validate_landing_page_text(path.read_text(encoding="utf-8"))


def write_landing_page(
    out: Path,
    *,
    format_name: str = "markdown",
    profile: str = "security-platform",
) -> Path:
    """Write Markdown or HTML landing page copy."""

    source_markdown = render_landing_page_markdown(profile)
    if format_name == "markdown":
        text = source_markdown
    elif format_name == "html":
        text = render_landing_page_html(profile)
    else:
        raise ValueError(f"unsupported landing page format: {format_name}")
    issues = validate_landing_page_text(source_markdown)
    if issues:
        raise ValueError(f"invalid landing page copy: {', '.join(issues)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out
