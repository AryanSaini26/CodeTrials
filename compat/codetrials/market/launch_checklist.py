"""Public launch checklist generation for the Public Launch Surface."""

from __future__ import annotations

import re
from pathlib import Path

from codetrials.market.positioning import validate_positioning_text
from codetrials.risk import scan_and_redact

PUBLIC_LAUNCH_CHECKLIST_SECTIONS: tuple[str, ...] = (
    "landing_page_ready",
    "demo_site_ready",
    "sample_reports_ready",
    "docs_entry_ready",
    "demo_request_ready",
    "pipeline_ready",
    "sales_call_ready",
    "pilot_conversion_ready",
    "public_assets_valid",
    "demo_video_pending_manual",
    "outreach_list_pending_manual",
)

MANUAL_CHECKLIST_SECTIONS: tuple[str, ...] = (
    "demo_video_pending_manual",
    "outreach_list_pending_manual",
)

_PRIVATE_PATTERN = re.compile(
    r"(?i)(https?://|www\.|[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}|company_name|"
    r"customer_name|repo_name|repository_name|user_name|username|full_name|first_name|last_name)"
)


def render_public_launch_checklist() -> str:
    """Render the public launch checklist Markdown."""

    lines = [
        "# CodeTrials Public Launch Checklist",
        "",
        "Label: local_demo / sample. Source-free operator checklist.",
        "",
        "Use this before public outreach or demo-request collection. Keep every linked artifact "
        "free of source code, prompts, raw logs, diffs, repositories, names, emails, companies, "
        "URLs, IPs, secrets, fake customers, fake revenue, testimonials, production-success "
        "claims, or compliance-certification claims.",
        "",
        "## Checklist",
        "",
    ]
    for section in PUBLIC_LAUNCH_CHECKLIST_SECTIONS:
        label = section.replace("_", " ")
        marker = " (manual)" if section in MANUAL_CHECKLIST_SECTIONS else ""
        lines.append(f"- [ ] `{section}`{marker}: {label}.")
    lines.extend(
        [
            "",
            "## Manual gates",
            "",
            "- `demo_video_pending_manual`: record or review manually; do not invent demos, logos, "
            "or production outcomes.",
            "- `outreach_list_pending_manual`: keep recipient handling outside CodeTrials; do not "
            "store names, emails, companies, URLs, or private lead data in this artifact.",
            "",
            "## Required proof before launch",
            "",
            "- Landing page, demo microsite, sample reports, docs entrypoint, demo request schema, "
            "pipeline, sales-call assets, pilot conversion package, analytics schema, and public "
            "asset validation have been generated or intentionally deferred with a reason code.",
            "- Public asset validation state is `public_assets_valid` before sharing public "
            "assets.",
            "- All claims remain source-free, local_demo/sample labeled, and limitation-aware.",
            "",
        ]
    )
    return "\n".join(lines)


def write_public_launch_checklist(out: Path) -> Path:
    """Write the public launch checklist."""

    text = render_public_launch_checklist()
    issues = validate_public_launch_checklist_text(text)
    if issues:
        raise ValueError(f"invalid public launch checklist: {', '.join(issues)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def validate_public_launch_checklist(path: Path) -> list[str]:
    """Validate a generated public launch checklist file."""

    if not path.is_file():
        return [f"public launch checklist not found: {path}"]
    return validate_public_launch_checklist_text(path.read_text(encoding="utf-8"))


def validate_public_launch_checklist_text(text: str) -> list[str]:
    """Return checklist completeness, manual-label, privacy, and honesty issues."""

    issues: list[str] = []
    lowered = text.lower()
    if "local_demo" not in lowered or "source-free" not in lowered:
        issues.append("missing local_demo/source-free label")
    for section in PUBLIC_LAUNCH_CHECKLIST_SECTIONS:
        if f"`{section}`" not in text:
            issues.append(f"missing checklist section {section}")
    for section in MANUAL_CHECKLIST_SECTIONS:
        line = _section_line(text, section)
        if "(manual)" not in line.lower():
            issues.append(f"manual item missing manual label: {section}")
    if _PRIVATE_PATTERN.search(text):
        issues.append("contains private-contact text")
    if scan_and_redact(text, "market-launch-checklist").matches:
        issues.append("contains secret-like text")
    issues.extend(validate_positioning_text(text))
    return sorted(set(issues))


def _section_line(text: str, section: str) -> str:
    for line in text.splitlines():
        if f"`{section}`" in line:
            return line
    return ""
