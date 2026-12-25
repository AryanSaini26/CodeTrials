"""Aggregate Launch Kit readiness report generation."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Literal

LaunchReportFormat = Literal["html", "markdown"]

LAUNCH_REPORT_SECTIONS: tuple[str, ...] = (
    "executive_summary",
    "qualification_summary",
    "pilot_scope",
    "mutual_action_plan",
    "success_criteria",
    "assessment_summary",
    "security_review_summary",
    "proposal_summary",
    "outreach_assets",
    "pilot_summary",
    "case_study_status",
    "readiness",
    "recommended_next_steps",
    "limitations",
)

LAUNCH_REPORT_ARTIFACTS: tuple[tuple[str, str], ...] = (
    ("qualification_summary", "qualification-score.json"),
    ("pilot_scope", "pilot-scope.md"),
    ("mutual_action_plan", "mutual-action-plan.md"),
    ("success_criteria", "success-criteria.json"),
    ("assessment_summary", "assessment/executive-summary.md"),
    ("security_review_summary", "launch-security-review-package/README.md"),
    ("proposal_summary", "proposal.md"),
    ("outreach_assets", "outreach"),
    ("pilot_summary", "pilot-summary.md"),
    ("case_study_status", "case-study-draft.md"),
)

FORBIDDEN_LAUNCH_REPORT_CLAIMS: tuple[str, ...] = (
    "customer approved",
    "guaranteed roi",
    "guaranteed revenue",
    "compliance certified",
    "audit approved",
    "secret value",
)


@dataclass(frozen=True, slots=True)
class LaunchReport:
    """Source-free aggregate Launch Kit report."""

    artifact_root_exists: bool
    statuses: tuple[tuple[str, str], ...]

    @property
    def present_count(self) -> int:
        """Return number of present artifact categories."""

        return sum(1 for _, status in self.statuses if status == "present")

    @property
    def total_count(self) -> int:
        """Return number of tracked artifact categories."""

        return len(self.statuses)

    @property
    def readiness(self) -> str:
        """Return a source-free readiness bucket."""

        if self.present_count >= 9:
            return "launch_ready"
        if self.present_count >= 5:
            return "needs_follow_up"
        return "incomplete"

    def markdown(self) -> str:
        """Render the report as Markdown."""

        lines = [
            "# CodeTrials Launch Report",
            "",
            "Label: local_demo. This report summarizes Launch Kit artifact readiness using "
            "presence buckets only. It does not include source code, prompts, raw logs, diffs, "
            "repo names, URLs, emails, customer names, secrets, or private artifact contents.",
            "",
        ]
        for section in LAUNCH_REPORT_SECTIONS:
            lines.extend((f"## {section}", "", _section_text(self, section), ""))
        return "\n".join(lines).rstrip() + "\n"

    def html(self) -> str:
        """Render the report as standalone HTML."""

        sections = "\n".join(
            "<section>"
            f"<h2>{escape(section)}</h2>"
            f"<p>{escape(_section_text(self, section))}</p>"
            "</section>"
            for section in LAUNCH_REPORT_SECTIONS
        )
        return (
            "<!doctype html>\n"
            "<html lang=\"en\">\n"
            "<head><meta charset=\"utf-8\"><title>CodeTrials Launch Report</title>"
            "<style>"
            "body{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;"
            "max-width:920px;margin:40px auto;padding:0 20px;line-height:1.55;color:#172033}"
            "h1{font-size:2rem}h2{margin-top:1.6rem;color:#1d4ed8}"
            ".meta{background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:12px}"
            "</style></head>\n"
            "<body>\n"
            "<h1>CodeTrials Launch Report</h1>\n"
            f"<p class=\"meta\">Readiness: {escape(self.readiness)}; "
            f"artifact categories present: {self.present_count}/{self.total_count}.</p>\n"
            f"{sections}\n"
            "</body>\n</html>\n"
        )


def build_launch_report(root: Path = Path(".codetrials/launch/latest")) -> LaunchReport:
    """Build a source-free Launch report from the local Launch workspace."""

    statuses = tuple(
        (section, _artifact_status(root, relative))
        for section, relative in LAUNCH_REPORT_ARTIFACTS
    )
    return LaunchReport(artifact_root_exists=root.exists(), statuses=statuses)


def render_launch_report(
    root: Path = Path(".codetrials/launch/latest"),
    format_name: LaunchReportFormat | str = "html",
) -> str:
    """Render the Launch report in Markdown or HTML."""

    report = build_launch_report(root)
    if format_name == "markdown":
        text = report.markdown()
    elif format_name == "html":
        text = report.html()
    else:
        raise ValueError(
            f"unknown launch report format: {format_name}; supported formats: html, markdown"
        )
    issues = validate_launch_report_text(text)
    if issues:
        raise ValueError(f"launch report contains unsupported claim(s): {', '.join(issues)}")
    return text


def write_launch_report(
    out: Path,
    root: Path = Path(".codetrials/launch/latest"),
    format_name: LaunchReportFormat | str = "html",
) -> Path:
    """Write the Launch report."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_launch_report(root, format_name), encoding="utf-8")
    return out


def validate_launch_report_text(text: str) -> tuple[str, ...]:
    """Return unsupported claims or missing report sections."""

    lowered = text.lower()
    issues = [claim for claim in FORBIDDEN_LAUNCH_REPORT_CLAIMS if claim in lowered]
    if "<html" in lowered:
        missing = [
            f"missing section: {section}"
            for section in LAUNCH_REPORT_SECTIONS
            if f"<h2>{section}</h2>" not in lowered
        ]
    else:
        missing = [
            f"missing section: {section}"
            for section in LAUNCH_REPORT_SECTIONS
            if f"## {section}" not in text
        ]
    return tuple((*issues, *missing))


def _artifact_status(root: Path, relative: str) -> str:
    target = root / relative
    if target.is_dir():
        return "present" if any(target.iterdir()) else "missing"
    return "present" if target.is_file() else "missing"


def _status(report: LaunchReport, section: str) -> str:
    return dict(report.statuses).get(section, "missing")


def _section_text(report: LaunchReport, section: str) -> str:
    if section == "executive_summary":
        root_status = "present" if report.artifact_root_exists else "missing"
        return (
            f"Launch workspace is {root_status}; artifact readiness is "
            f"{report.present_count}/{report.total_count}; readiness bucket is {report.readiness}."
        )
    if section in dict(report.statuses):
        status = _status(report, section)
        return f"Artifact category `{section}` is {status}."
    if section == "readiness":
        return (
            f"Current readiness bucket is `{report.readiness}`. This is an operator readiness "
            "label, not a production, compliance, revenue, or customer-success claim."
        )
    if section == "recommended_next_steps":
        if report.readiness == "launch_ready":
            return (
                "Review the report with a buyer and confirm the next design-partner or "
                "assessment step."
            )
        return (
            "Generate missing Launch artifacts, re-run validation, and review privacy boundaries."
        )
    if section == "limitations":
        return (
            "This report uses presence buckets only and does not inspect or reproduce private "
            "artifact contents. Missing artifacts are stated honestly."
        )
    return "No source-free summary is available for this section yet."
