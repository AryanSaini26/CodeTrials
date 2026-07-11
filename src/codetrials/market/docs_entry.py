"""Public Launch Surface start-here docs entrypoint generation."""

from __future__ import annotations

import re
from pathlib import Path

from codetrials.market.positioning import validate_positioning_text
from codetrials.risk import scan_and_redact

DOCS_ENTRY_SECTIONS: tuple[str, ...] = (
    "what_is_codetrials",
    "who_should_use_it",
    "quick_demo",
    "assessment_workflow",
    "security_and_privacy_model",
    "sample_reports",
    "pilot_path",
    "developer_setup",
)

_SECTION_TITLES: dict[str, str] = {
    "what_is_codetrials": "What Is CodeTrials",
    "who_should_use_it": "Who Should Use It",
    "quick_demo": "Quick Demo",
    "assessment_workflow": "Assessment Workflow",
    "security_and_privacy_model": "Security And Privacy Model",
    "sample_reports": "Sample Reports",
    "pilot_path": "Pilot Path",
    "developer_setup": "Developer Setup",
}

_REQUIRED_LINK_HINTS: tuple[str, ...] = (
    "../README.md",
    "architecture/ai-coding-agent-security-assessment.md",
    "engineering/v3.1-public-launch-surface-integration-map.md",
    "security/launch-privacy-boundaries.md",
    "../site/demo/index.html",
    "../site/reports/index.html",
)

_LINK_PATTERN = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
_EMAIL = re.compile(r"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b")
_ABSOLUTE_URL = re.compile(r"(?i)\bhttps?://[^\s\"'<>]+")


def _section_marker(section: str) -> str:
    return f"<!-- section: {section} -->"


def _section_body(section: str) -> str:
    bodies = {
        "what_is_codetrials": (
            "CodeTrials is a local-first AI Coding Agent Security Assessment toolkit. Start with "
            "the [README](../README.md) and the "
            "[assessment architecture](architecture/ai-coding-agent-security-assessment.md) for "
            "the technical overview."
        ),
        "who_should_use_it": (
            "Use this flow if you are an AppSec, platform, AI governance, developer-productivity, "
            "or startup engineering leader evaluating coding-agent risk without sharing source "
            "code, prompts, raw logs, diffs, names, emails, repositories, URLs, or secrets."
        ),
        "quick_demo": (
            "Generate the [demo microsite](../site/demo/index.html) and "
            "[sample report gallery](../site/reports/index.html) from local sample data. The "
            "public demo stays source-free and labels all outputs as local_demo/sample."
        ),
        "assessment_workflow": (
            "Read the [Public Launch Surface integration map]"
            "(engineering/v3.1-public-launch-surface-integration-map.md) to understand how "
            "Console, Sensor, Gateway, ADR, Trust, Red Team, proof, and Launch Kit evidence are "
            "packaged into an assessment workflow."
        ),
        "security_and_privacy_model": (
            "Review [Launch privacy boundaries](security/launch-privacy-boundaries.md), "
            "[redaction behavior](security/redaction.md), and "
            "[source-free data handling](security/data-handling.md). Public artifacts use labels, "
            "buckets, counts, hashes, summaries, and local_demo/sample fixtures."
        ),
        "sample_reports": (
            "Open the generated [sample report gallery](../site/reports/index.html) to review "
            "console, sensor, ADR, trust, security-review, proof, and assessment-summary samples. "
            "Missing reports are warnings, not invented evidence."
        ),
        "pilot_path": (
            "For a buyer or design-partner path, start with the "
            "[pilot scope](sales/pilot-scope.md), "
            "[paid pilot offer](sales/paid-pilot-offer.md), and "
            "[pilot success criteria](sales/pilot-success-criteria.md)."
        ),
        "developer_setup": (
            "For local setup, use the [README](../README.md), then inspect "
            "[architecture](architecture.md), generated market assets, and focused pytest suites "
            "before running a complete verification pass."
        ),
    }
    return bodies[section]


def render_docs_entry() -> str:
    """Render the start-here docs entrypoint."""

    lines = [
        "# Start Here: CodeTrials AI Coding Agent Security Assessment",
        "",
        "Label: local_demo / sample. This guide is source-free and public-safe.",
        "",
    ]
    for section in DOCS_ENTRY_SECTIONS:
        lines.extend(
            [
                _section_marker(section),
                f"## {_SECTION_TITLES[section]}",
                "",
                _section_body(section),
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def write_docs_entry(out: Path) -> Path:
    """Write the docs entrypoint."""

    text = render_docs_entry()
    issues = validate_docs_entry_text(text, base_dir=out.parent)
    if issues:
        raise ValueError(f"invalid docs entrypoint: {', '.join(issues)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def _links(text: str) -> tuple[str, ...]:
    return tuple(match.strip() for match in _LINK_PATTERN.findall(text))


def _link_target_exists(base_dir: Path, link: str) -> bool:
    target = link.split("#", 1)[0]
    if not target or target.startswith("../site/"):
        return True
    if target.startswith("http://") or target.startswith("https://"):
        return False
    return (base_dir / target).resolve().exists()


def validate_docs_entry_text(text: str, *, base_dir: Path = Path("docs")) -> list[str]:
    """Return validation issues for start-here docs text."""

    issues: list[str] = []
    lowered = text.lower()
    if "local_demo" not in lowered or "sample" not in lowered:
        issues.append("missing local_demo/sample label")
    if "source-free" not in lowered:
        issues.append("missing source-free privacy language")
    for section in DOCS_ENTRY_SECTIONS:
        if _section_marker(section) not in text:
            issues.append(f"missing section marker {section}")
        if f"## {_SECTION_TITLES[section]}" not in text:
            issues.append(f"missing section {section}")
    links = _links(text)
    for hint in _REQUIRED_LINK_HINTS:
        if hint not in links:
            issues.append(f"missing required link {hint}")
    if not links:
        issues.append("missing links")
    for link in links:
        if not _link_target_exists(base_dir, link):
            issues.append(f"broken or unsafe link {link}")
    if scan_and_redact(text, "market-docs-entry").matches:
        issues.append("contains secret-like text")
    if _EMAIL.search(text):
        issues.append("contains email-like text")
    if _ABSOLUTE_URL.search(text):
        issues.append("contains absolute URL")
    issues.extend(validate_positioning_text(text))
    return sorted(set(issues))


def validate_docs_entry(path: Path) -> list[str]:
    """Validate a generated docs entrypoint."""

    if not path.is_file():
        return [f"docs entrypoint not found: {path}"]
    return validate_docs_entry_text(path.read_text(encoding="utf-8"), base_dir=path.parent)
