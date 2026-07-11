"""Founder-facing Public Launch Surface readiness report."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.market.positioning import validate_positioning_text
from codetrials.market.public_assets import load_public_asset_validation
from codetrials.risk import scan_and_redact

MarketReportFormat = Literal["html", "markdown"]

MARKET_REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "positioning_summary",
    "landing_page_summary",
    "demo_site_summary",
    "report_gallery_summary",
    "pipeline_summary",
    "sales_call_summary",
    "pilot_conversion_summary",
    "analytics_summary",
    "public_asset_validation",
    "launch_checklist",
    "recommended_next_steps",
    "limitations",
)

MARKET_REPORT_ARTIFACTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("positioning_summary", ("positioning.json",)),
    ("landing_page_summary", ("landing-page.md", "landing-page.html")),
    ("demo_site_summary", ("demo-request-schema.json",)),
    ("report_gallery_summary", ("reports",)),
    ("pipeline_summary", ("pipeline.json",)),
    ("sales_call_summary", ("discovery-call-plan.md", "call-notes-template.md")),
    ("pilot_conversion_summary", ("pilot-conversion-plan.md",)),
    ("analytics_summary", ("market-analytics-schema.json", "market-analytics-sample.jsonl")),
    ("public_asset_validation", ("public-asset-validation.json",)),
    ("launch_checklist", ("public-launch-checklist.md",)),
)

FORBIDDEN_MARKET_REPORT_TERMS: tuple[str, ...] = (
    "trusted by",
    "customers include",
    "customer logos",
    "guaranteed roi",
    "guaranteed revenue",
    "production proven",
    "soc 2 certified",
    "iso certified",
    "auditor approved",
    "compliance certified",
)


class MarketReportSection(BaseModel):
    """One source-free market readiness section."""

    model_config = ConfigDict(extra="forbid")

    key: str
    status: Literal["present", "partial", "missing", "valid", "invalid", "not_checked"]
    summary: str
    artifact_count: int = 0
    expected_artifacts: int = 0


class MarketReport(BaseModel):
    """Source-free market readiness report schema."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    report_type: Literal["market_readiness"] = "market_readiness"
    label: Literal["local_demo / sample"] = "local_demo / sample"
    source_root: str
    artifact_root_exists: bool
    readiness: Literal["launch_ready", "needs_follow_up", "incomplete"]
    sections: list[MarketReportSection]

    @property
    def present_sections(self) -> int:
        """Return the count of sections with usable artifacts or valid validation."""

        return sum(
            1 for section in self.sections if section.status in {"present", "valid", "partial"}
        )

    @property
    def total_sections(self) -> int:
        """Return the number of report sections."""

        return len(self.sections)


def build_market_report(root: Path = Path(".codetrials/market/latest")) -> MarketReport:
    """Build a source-free founder/operator market readiness report."""

    artifact_sections = {
        key: _artifact_section(root, key, relatives)
        for key, relatives in MARKET_REPORT_ARTIFACTS
    }
    sections = [
        _executive_summary(root, artifact_sections),
        *[artifact_sections[key] for key, _ in MARKET_REPORT_ARTIFACTS],
        _recommended_next_steps(artifact_sections),
        _limitations(),
    ]
    readiness = _readiness(artifact_sections)
    return MarketReport(
        source_root=str(root),
        artifact_root_exists=root.exists(),
        readiness=readiness,
        sections=sections,
    )


def render_market_report_markdown(report: MarketReport) -> str:
    """Render the market report as Markdown."""

    lines = [
        "# CodeTrials Market Readiness Report",
        "",
        f"Label: {report.label}.",
        "",
        "This source-free founder/operator report summarizes Public Launch Surface readiness. "
        "It uses presence buckets and validation summaries only; it does not include source code, "
        "prompts, raw logs, diffs, repo names, URLs, emails, private names, secrets, or "
        "unsupported customer, revenue, production, or compliance claims.",
        "",
        f"Readiness: `{report.readiness}`.",
        "",
    ]
    for section in report.sections:
        lines.extend(
            (
                f"## {section.key}",
                "",
                f"Status: `{section.status}`.",
                "",
                section.summary,
                "",
            )
        )
    return "\n".join(lines).rstrip() + "\n"


def render_market_report_html(report: MarketReport) -> str:
    """Render the market report as self-contained HTML."""

    sections = "\n".join(
        "<section>"
        f"<h2>{escape(section.key)}</h2>"
        f"<p><strong>Status:</strong> {escape(section.status)}</p>"
        f"<p>{escape(section.summary)}</p>"
        "</section>"
        for section in report.sections
    )
    return (
        "<!doctype html>\n"
        "<html lang=\"en\">\n"
        "<head><meta charset=\"utf-8\"><title>CodeTrials Market Readiness Report</title>"
        "<style>"
        "body{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;"
        "max-width:960px;margin:40px auto;padding:0 20px;line-height:1.55;color:#172033}"
        "h1{font-size:2rem}h2{margin-top:1.6rem;color:#1d4ed8}"
        ".meta{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:14px}"
        "section{border-bottom:1px solid #e2e8f0;padding:8px 0 14px}"
        "</style></head>\n"
        "<body>\n"
        "<h1>CodeTrials Market Readiness Report</h1>\n"
        f"<p class=\"meta\">Label: {escape(report.label)}. Readiness: "
        f"{escape(report.readiness)}. Sections ready: "
        f"{report.present_sections}/{report.total_sections}.</p>\n"
        "<p>This source-free founder/operator report summarizes Public Launch Surface readiness "
        "using presence buckets and validation summaries only. It excludes source code, prompts, "
        "raw logs, diffs, repo names, URLs, emails, private names, secrets, and unsupported "
        "customer, revenue, production, or compliance claims.</p>\n"
        f"{sections}\n"
        "</body>\n</html>\n"
    )


def render_market_report(
    root: Path = Path(".codetrials/market/latest"),
    format_name: MarketReportFormat | str = "html",
) -> str:
    """Render the market report as HTML or Markdown."""

    report = build_market_report(root)
    if format_name == "html":
        text = render_market_report_html(report)
    elif format_name == "markdown":
        text = render_market_report_markdown(report)
    else:
        raise ValueError(
            f"unknown market report format: {format_name}; supported formats: html, markdown"
        )
    issues = validate_market_report_text(text)
    if issues:
        raise ValueError(f"market report contains unsafe content: {', '.join(issues)}")
    return text


def write_market_report(
    out: Path,
    root: Path = Path(".codetrials/market/latest"),
    format_name: MarketReportFormat | str = "html",
) -> Path:
    """Write the market report to disk."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_market_report(root, format_name), encoding="utf-8")
    return out


def validate_market_report_text(text: str) -> tuple[str, ...]:
    """Return privacy, honesty, or section issues in generated report text."""

    lowered = text.lower()
    issues: list[str] = []
    if "local_demo" not in lowered and "sample" not in lowered:
        issues.append("missing local_demo or sample label")
    if scan_and_redact(text, "market-readiness-report").matches:
        issues.append("contains secret-like text")
    if "@" in text:
        issues.append("contains private-contact text")
    if "http://" in lowered or "https://" in lowered or "www." in lowered:
        issues.append("contains external URL text")
    issues.extend(term for term in FORBIDDEN_MARKET_REPORT_TERMS if term in lowered)
    issues.extend(
        f"unsupported positioning claim: {claim}"
        for claim in validate_positioning_text(text)
        if not _safe_negated_claim(lowered, claim)
    )
    if "<html" in lowered:
        issues.extend(
            f"missing section: {section}"
            for section in MARKET_REPORT_SECTIONS
            if f"<h2>{section}</h2>" not in lowered
        )
    else:
        issues.extend(
            f"missing section: {section}"
            for section in MARKET_REPORT_SECTIONS
            if f"## {section}" not in text
        )
    return tuple(dict.fromkeys(issues))


def _artifact_section(
    root: Path,
    key: str,
    relatives: tuple[str, ...],
) -> MarketReportSection:
    present = [_artifact_present(root / relative) for relative in relatives]
    present_count = sum(1 for item in present if item)
    status: Literal["present", "partial", "missing", "valid", "invalid", "not_checked"]
    if key == "public_asset_validation" and present_count:
        return _public_asset_validation_section(root / relatives[0])
    if present_count == len(relatives):
        status = "present"
    elif present_count:
        status = "partial"
    else:
        status = "missing"
    return MarketReportSection(
        key=key,
        status=status,
        artifact_count=present_count,
        expected_artifacts=len(relatives),
        summary=_artifact_summary(key, status, present_count, len(relatives)),
    )


def _public_asset_validation_section(path: Path) -> MarketReportSection:
    try:
        validation = load_public_asset_validation(path)
    except ValueError:
        return MarketReportSection(
            key="public_asset_validation",
            status="invalid",
            artifact_count=1,
            expected_artifacts=1,
            summary="Public asset validation artifact is present but could not be loaded.",
        )
    status: Literal["valid", "invalid"] = (
        "valid" if validation.state == "public_assets_valid" else "invalid"
    )
    return MarketReportSection(
        key="public_asset_validation",
        status=status,
        artifact_count=1,
        expected_artifacts=1,
        summary=(
            f"Public asset validation is {status}; checked "
            f"{len(validation.checked_files)} source-free text asset(s) with "
            f"{len(validation.issues)} issue(s)."
        ),
    )


def _executive_summary(
    root: Path,
    artifact_sections: dict[str, MarketReportSection],
) -> MarketReportSection:
    present = sum(
        1 for section in artifact_sections.values() if section.status in {"present", "valid"}
    )
    partial = sum(1 for section in artifact_sections.values() if section.status == "partial")
    readiness = _readiness(artifact_sections)
    root_status = "present" if root.exists() else "missing"
    return MarketReportSection(
        key="executive_summary",
        status="present" if root.exists() else "missing",
        artifact_count=present,
        expected_artifacts=len(artifact_sections),
        summary=(
            f"Market workspace is {root_status}; {present}/{len(artifact_sections)} readiness "
            f"categories are complete and {partial} are partial. Overall readiness is {readiness}."
        ),
    )


def _recommended_next_steps(
    artifact_sections: dict[str, MarketReportSection],
) -> MarketReportSection:
    missing = [key for key, section in artifact_sections.items() if section.status == "missing"]
    invalid = [
        key
        for key, section in artifact_sections.items()
        if section.status in {"invalid", "not_checked"}
    ]
    if not missing and not invalid:
        summary = (
            "Review the launch checklist manually, run one dry-run buyer workflow, and pick the "
            "next founder-led outreach or pilot conversion action."
        )
    else:
        next_items = ", ".join((*invalid, *missing)[:4])
        summary = (
            "Generate or fix the missing/invalid readiness artifacts, then re-run this report. "
            f"Highest-priority categories: {next_items or 'none'}."
        )
    return MarketReportSection(key="recommended_next_steps", status="present", summary=summary)


def _limitations() -> MarketReportSection:
    return MarketReportSection(
        key="limitations",
        status="present",
        summary=(
            "This report is a source-free local readiness summary. It does not prove customer "
            "adoption, revenue, production rollout, compliance certification, or security "
            "certification; manual review remains required before public launch."
        ),
    )


def _artifact_summary(
    key: str,
    status: str,
    present_count: int,
    expected_count: int,
) -> str:
    name = key.replace("_", " ")
    if status == "present":
        return f"{name.title()} artifacts are present ({present_count}/{expected_count})."
    if status == "partial":
        return f"{name.title()} artifacts are partially present ({present_count}/{expected_count})."
    return f"{name.title()} artifacts are missing (0/{expected_count})."


def _artifact_present(path: Path) -> bool:
    if path.is_dir():
        return any(path.iterdir())
    return path.is_file()


def _readiness(
    artifact_sections: dict[str, MarketReportSection],
) -> Literal["launch_ready", "needs_follow_up", "incomplete"]:
    blocking_statuses = {"invalid", "not_checked"}
    if any(section.status in blocking_statuses for section in artifact_sections.values()):
        return "needs_follow_up"
    complete = sum(
        1 for section in artifact_sections.values() if section.status in {"present", "valid"}
    )
    if complete >= 9:
        return "launch_ready"
    if complete >= 5:
        return "needs_follow_up"
    return "incomplete"


def _safe_negated_claim(lowered: str, claim: str) -> bool:
    safe_prefixes = (
        f"does not include {claim}",
        f"does not prove {claim}",
        f"does not claim {claim}",
        f"do not claim {claim}",
        f"not {claim}",
        f"no {claim}",
    )
    return any(prefix in lowered for prefix in safe_prefixes)


def market_report_schema() -> dict[str, object]:
    """Return the JSON Schema for market readiness reports."""

    return json.loads(json.dumps(MarketReport.model_json_schema()))
