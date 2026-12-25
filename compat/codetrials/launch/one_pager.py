"""Buyer one-pager generation for the Launch Kit."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Literal

OnePagerFormat = Literal["markdown", "html"]

ONE_PAGER_SECTIONS: tuple[str, ...] = (
    "headline",
    "problem",
    "who it is for",
    "how it works",
    "what the assessment delivers",
    "privacy model",
    "sample outputs",
    "pilot offer",
    "call to action",
)

FORBIDDEN_ONE_PAGER_CLAIMS: tuple[str, ...] = (
    "trusted by",
    "customer logos",
    "customer approved",
    "guaranteed roi",
    "guaranteed revenue",
    "compliance certified",
    "audit approved",
    "soc 2 certified",
    "iso certified",
    "stores source code",
    "stores raw prompts",
    "stores raw logs",
    "stores raw diffs",
)


@dataclass(frozen=True, slots=True)
class OnePager:
    """A source-free buyer one-pager."""

    sections: tuple[tuple[str, str], ...]

    def markdown(self) -> str:
        """Render the one-pager as Markdown."""

        parts = [
            "# CodeTrials AI Coding Agent Security Assessment",
            "",
            (
                "Label: local_demo. This one-pager is a buyer-facing explanation of the "
                "assessment workflow, not a customer case study, compliance certification, or "
                "revenue claim."
            ),
            "",
        ]
        for heading, body in self.sections:
            parts.extend((f"## {heading}", "", body.strip(), ""))
        return "\n".join(parts).rstrip() + "\n"

    def html(self) -> str:
        """Render the one-pager as standalone HTML."""

        body = "\n".join(
            f"<section><h2>{escape(heading)}</h2><p>{escape(text)}</p></section>"
            for heading, text in self.sections
        )
        return (
            "<!doctype html>\n"
            "<html lang=\"en\">\n"
            "<head><meta charset=\"utf-8\"><title>CodeTrials Buyer One-Pager</title>"
            "<style>"
            "body{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;"
            "max-width:860px;margin:40px auto;padding:0 20px;line-height:1.55;color:#172033}"
            "h1{font-size:2rem}h2{margin-top:1.6rem;color:#1d4ed8}"
            ".label{background:#eef2ff;border:1px solid #c7d2fe;border-radius:8px;"
            "padding:12px}"
            "</style></head>\n"
            "<body>\n"
            "<h1>CodeTrials AI Coding Agent Security Assessment</h1>\n"
            "<p class=\"label\">Label: local_demo. Buyer-facing assessment explanation; not a "
            "customer case study, compliance certification, or revenue claim.</p>\n"
            f"{body}\n"
            "</body>\n</html>\n"
        )


def generate_one_pager() -> OnePager:
    """Generate the source-free buyer one-pager."""

    one_pager = OnePager(sections=_sections())
    issues = validate_one_pager_text(one_pager.markdown())
    if issues:
        raise ValueError(f"one-pager contains unsupported claim(s): {', '.join(issues)}")
    return one_pager


def render_one_pager(format_name: OnePagerFormat | str = "markdown") -> str:
    """Render the one-pager in Markdown or HTML."""

    one_pager = generate_one_pager()
    if format_name == "markdown":
        return one_pager.markdown()
    if format_name == "html":
        html = one_pager.html()
        issues = validate_one_pager_text(html)
        if issues:
            raise ValueError(f"one-pager contains unsupported claim(s): {', '.join(issues)}")
        return html
    raise ValueError(
        "unknown one-pager format: "
        f"{format_name}; supported formats: markdown, html"
    )


def write_one_pager(out: Path, format_name: OnePagerFormat | str = "markdown") -> Path:
    """Write the one-pager in Markdown or HTML."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_one_pager(format_name), encoding="utf-8")
    return out


def validate_one_pager_text(text: str) -> tuple[str, ...]:
    """Return unsupported buyer-facing phrases or missing section markers."""

    lowered = text.lower()
    issues = [claim for claim in FORBIDDEN_ONE_PAGER_CLAIMS if claim in lowered]
    if "<html" in lowered:
        missing = [
            f"missing section: {section}"
            for section in ONE_PAGER_SECTIONS
            if f"<h2>{section}</h2>" not in lowered
        ]
    else:
        missing = [
            f"missing section: {section}"
            for section in ONE_PAGER_SECTIONS
            if f"## {section}" not in text
        ]
    return tuple((*issues, *missing))


def _sections() -> tuple[tuple[str, str], ...]:
    return (
        (
            "headline",
            (
                "CodeTrials helps teams run a source-free AI Coding Agent Security Assessment "
                "before agent workflows become hard to govern."
            ),
        ),
        (
            "problem",
            (
                "AI coding agents can touch pull requests, MCP tools, CI, credentials, and local "
                "commands. Security and platform teams need useful evidence without collecting "
                "private engineering payloads."
            ),
        ),
        (
            "who it is for",
            (
                "Application security, platform engineering, developer productivity, AI "
                "governance, security management, startup CTO, VP Engineering, and CISO teams "
                "evaluating agent risk and governance."
            ),
        ),
        (
            "how it works",
            (
                "The Launch Kit starts with buyer intake, qualification, pilot scope, mutual "
                "action plan, success criteria, assessment package, remediation summary, "
                "security-review package, proposal, outreach, and pilot summary."
            ),
        ),
        (
            "what the assessment delivers",
            (
                "A scoped review of source-free telemetry, high-level risk signals, control "
                "coverage, proof status, governance gaps, remediation categories, limitations, "
                "and recommended next steps."
            ),
        ),
        (
            "privacy model",
            (
                "Buyer-facing artifacts use categories, buckets, hashes, reason codes, proof "
                "status, and redacted summaries. They avoid source code, prompts, logs, diffs, "
                "repository identifiers, URLs, secrets, names, emails, and private content."
            ),
        ),
        (
            "sample outputs",
            (
                "Launch intake, qualification score, pilot scope, mutual action plan, success "
                "criteria, assessment summary, security-review package, proposal, outreach "
                "assets, pilot summary, case-study draft, and launch report."
            ),
        ),
        (
            "pilot offer",
            (
                "Start with a narrow design-partner or early paid assessment focused on GitHub, "
                "MCP, CI, or a local-agent workflow. Scope and privacy boundaries are agreed "
                "before any buyer-specific review."
            ),
        ),
        (
            "call to action",
            (
                "Book a 20-minute feedback call to confirm fit, security-review needs, pilot "
                "surface, success criteria, and whether a design-partner or paid-assessment path "
                "makes sense."
            ),
        ),
    )
