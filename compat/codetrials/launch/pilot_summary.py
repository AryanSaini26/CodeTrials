"""Source-free pilot summary generation for Launch Kit assessments."""

from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Literal, cast

PilotStrength = Literal["strong", "partial", "weak", "missing"]

PILOT_SUMMARY_SECTIONS: tuple[str, ...] = (
    "what_was_connected",
    "what_was_observed",
    "what_was_detected",
    "what_was_validated",
    "what_evidence_was_generated",
    "what_gaps_remain",
    "recommended_next_steps",
    "paid_pilot_recommendation",
    "limitations",
)

FORBIDDEN_PILOT_SUMMARY_CLAIMS: tuple[str, ...] = (
    "customer approved",
    "guaranteed roi",
    "guaranteed revenue",
    "compliance certified",
    "audit approved",
    "production deployment succeeded",
    "all risks eliminated",
    "zero risk",
    "raw source",
    "raw prompts",
    "raw logs",
    "raw diffs",
)


@dataclass(frozen=True, slots=True)
class PilotSectionEvidence:
    """Source-free evidence coverage for one assessment section."""

    name: str
    status: str
    artifact_count: int
    warning_count: int


@dataclass(frozen=True, slots=True)
class PilotSummary:
    """A source-free summary of a Launch pilot or assessment."""

    strength: PilotStrength
    sections: tuple[PilotSectionEvidence, ...]
    warning_count: int
    missing_manifest: bool

    @property
    def present_count(self) -> int:
        """Return the number of assessment sections with evidence."""

        return sum(1 for section in self.sections if section.status == "present")

    @property
    def total_sections(self) -> int:
        """Return the number of expected assessment sections."""

        return len(self.sections)

    def markdown(self) -> str:
        """Render the summary as Markdown."""

        lines = [
            "# CodeTrials Launch Pilot Summary",
            "",
            (
                "Label: local_demo. This summary is source-free and does not claim customer "
                "approval, revenue impact, production usage, legal opinion, audit approval, or "
                "compliance certification."
            ),
            "",
            f"- Evidence strength: `{self.strength}`",
            f"- Evidence categories with artifacts: {self.present_count}/{self.total_sections}",
            f"- Package warnings: {self.warning_count}",
            "",
            "## what_was_connected",
            "",
            _what_was_connected(self),
            "",
            "## what_was_observed",
            "",
            _what_was_observed(self),
            "",
            "## what_was_detected",
            "",
            _what_was_detected(self),
            "",
            "## what_was_validated",
            "",
            _what_was_validated(self),
            "",
            "## what_evidence_was_generated",
            "",
            _what_evidence_was_generated(self),
            "",
            "## what_gaps_remain",
            "",
            _what_gaps_remain(self),
            "",
            "## recommended_next_steps",
            "",
            _recommended_next_steps(self),
            "",
            "## paid_pilot_recommendation",
            "",
            _paid_pilot_recommendation(self),
            "",
            "## limitations",
            "",
            _limitations(self),
            "",
        ]
        return "\n".join(lines).rstrip() + "\n"

    def html(self) -> str:
        """Render the summary as standalone HTML."""

        markdown = self.markdown()
        blocks: list[str] = []
        current_heading = ""
        current_lines: list[str] = []
        for line in markdown.splitlines():
            if line.startswith("# "):
                continue
            if line.startswith("## "):
                if current_heading:
                    blocks.append(_html_section(current_heading, "\n".join(current_lines)))
                current_heading = line[3:]
                current_lines = []
            else:
                current_lines.append(line)
        if current_heading:
            blocks.append(_html_section(current_heading, "\n".join(current_lines)))
        return (
            "<!doctype html>\n"
            "<html lang=\"en\">\n"
            "<head><meta charset=\"utf-8\"><title>CodeTrials Pilot Summary</title>"
            "<style>"
            "body{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;"
            "max-width:900px;margin:40px auto;padding:0 20px;line-height:1.55;color:#172033}"
            "h1{font-size:2rem}h2{margin-top:1.6rem;color:#1d4ed8}"
            ".meta{background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:12px}"
            "</style></head>\n"
            "<body>\n"
            "<h1>CodeTrials Launch Pilot Summary</h1>\n"
            f"<p class=\"meta\">Evidence strength: {escape(self.strength)}; "
            f"categories with artifacts: {self.present_count}/{self.total_sections}; "
            f"package warnings: {self.warning_count}.</p>\n"
            f"{''.join(blocks)}\n"
            "</body>\n</html>\n"
        )


def generate_pilot_summary(source: Path) -> PilotSummary:
    """Generate a source-free pilot summary from an assessment package."""

    manifest_path = source / "manifest.json"
    if not manifest_path.is_file():
        return PilotSummary(
            strength="missing",
            sections=_empty_sections(),
            warning_count=1,
            missing_manifest=True,
        )
    raw_obj: object = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(raw_obj, dict):
        raise ValueError("assessment manifest must be a JSON object")
    raw = cast("dict[str, object]", raw_obj)
    sections = _parse_sections(raw.get("sections", []))
    warnings_obj = raw.get("warnings", [])
    warning_count = len(cast("list[object]", warnings_obj)) if isinstance(warnings_obj, list) else 0
    return PilotSummary(
        strength=_strength(sections, warning_count),
        sections=sections or _empty_sections(),
        warning_count=warning_count,
        missing_manifest=False,
    )


def write_pilot_summary(source: Path, out: Path) -> Path:
    """Write a source-free pilot summary Markdown document."""

    summary = generate_pilot_summary(source)
    text = summary.markdown()
    issues = validate_pilot_summary_text(text)
    if issues:
        raise ValueError(f"pilot summary contains unsupported claim(s): {', '.join(issues)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out


def write_pilot_summary_report(out: Path, summary_path: Path) -> Path:
    """Write a source-free pilot summary HTML report."""

    text = summary_path.read_text(encoding="utf-8") if summary_path.is_file() else ""
    issues = validate_pilot_summary_text(text)
    if issues:
        raise ValueError(f"pilot summary contains unsupported claim(s): {', '.join(issues)}")
    sections = _sections_from_markdown(text)
    body = "\n".join(
        f"<section><h2>{escape(heading)}</h2><p>{escape(content.strip())}</p></section>"
        for heading, content in sections
    )
    html = (
        "<!doctype html>\n"
        "<html lang=\"en\">\n"
        "<head><meta charset=\"utf-8\"><title>CodeTrials Pilot Summary</title>"
        "<style>"
        "body{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;"
        "max-width:900px;margin:40px auto;padding:0 20px;line-height:1.55;color:#172033}"
        "h1{font-size:2rem}h2{margin-top:1.6rem;color:#1d4ed8}"
        "</style></head>\n"
        "<body>\n"
        "<h1>CodeTrials Launch Pilot Summary</h1>\n"
        f"{body}\n"
        "</body>\n</html>\n"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out


def validate_pilot_summary_text(text: str) -> tuple[str, ...]:
    """Return unsupported claims or missing required sections."""

    lowered = text.lower()
    issues = [claim for claim in FORBIDDEN_PILOT_SUMMARY_CLAIMS if claim in lowered]
    missing = [
        f"missing section: {section}"
        for section in PILOT_SUMMARY_SECTIONS
        if f"## {section}" not in text
    ]
    return tuple((*issues, *missing))


def _parse_sections(raw_sections: object) -> tuple[PilotSectionEvidence, ...]:
    if not isinstance(raw_sections, list):
        return ()
    parsed: list[PilotSectionEvidence] = []
    for raw_section in cast("list[object]", raw_sections):
        if not isinstance(raw_section, dict):
            continue
        section = cast("dict[str, object]", raw_section)
        artifacts_obj = section.get("artifacts", [])
        warnings_obj = section.get("warnings", [])
        parsed.append(
            PilotSectionEvidence(
                name=str(section.get("name", "unknown")),
                status=str(section.get("status", "warning")),
                artifact_count=(
                    len(cast("list[object]", artifacts_obj))
                    if isinstance(artifacts_obj, list)
                    else 0
                ),
                warning_count=(
                    len(cast("list[object]", warnings_obj))
                    if isinstance(warnings_obj, list)
                    else 0
                ),
            )
        )
    return tuple(parsed)


def _empty_sections() -> tuple[PilotSectionEvidence, ...]:
    names = (
        "console report",
        "sensor report",
        "ADR report",
        "Trust Center report",
        "proof verification summary",
        "privacy summary",
        "risk findings summary",
        "governance gaps summary",
        "remediation summary",
    )
    return tuple(
        PilotSectionEvidence(name=name, status="missing", artifact_count=0, warning_count=1)
        for name in names
    )


def _strength(sections: tuple[PilotSectionEvidence, ...], warning_count: int) -> PilotStrength:
    present = sum(1 for section in sections if section.status == "present")
    if present >= 8 and warning_count == 0:
        return "strong"
    if present >= 4:
        return "partial"
    if present > 0:
        return "weak"
    return "missing"


def _what_was_connected(summary: PilotSummary) -> str:
    if summary.missing_manifest:
        return "- No assessment manifest was found, so connected systems are unknown."
    present_names = [section.name for section in summary.sections if section.status == "present"]
    if not present_names:
        return "- No evidence categories were connected in the assessment package."
    return "- Source-free evidence categories connected: " + ", ".join(present_names) + "."


def _what_was_observed(summary: PilotSummary) -> str:
    return (
        "- CodeTrials observed category-level assessment coverage, warning counts, artifact "
        "counts, and evidence status. It did not copy private artifact contents into this summary."
    )


def _what_was_detected(summary: PilotSummary) -> str:
    if summary.warning_count:
        return (
            f"- {summary.warning_count} package warning(s) remain. Treat those as evidence gaps "
            "or privacy-review items before expanding scope."
        )
    return "- No package warnings were recorded in the assessment manifest."


def _what_was_validated(summary: PilotSummary) -> str:
    if summary.strength == "missing":
        return "- No validation conclusion is claimed because the assessment manifest is missing."
    return (
        "- The assessment package generated source-free section coverage and can support a buyer "
        "review of proof status, privacy posture, risk categories, gaps, and remediation themes."
    )


def _what_evidence_was_generated(summary: PilotSummary) -> str:
    rows = [
        (
            f"- {section.name}: {section.status}, {section.artifact_count} artifact(s), "
            f"{section.warning_count} warning(s)"
        )
        for section in summary.sections
    ]
    return "\n".join(rows)


def _what_gaps_remain(summary: PilotSummary) -> str:
    gaps = [
        section.name
        for section in summary.sections
        if section.status != "present" or section.warning_count
    ]
    if not gaps:
        return "- No category-level gaps were recorded, but buyer review is still required."
    return "- Evidence gaps or warnings remain for: " + ", ".join(gaps) + "."


def _recommended_next_steps(summary: PilotSummary) -> str:
    if summary.strength == "strong":
        return (
            "- Review the security package with the buyer, confirm success criteria, and decide "
            "whether to move to a paid assessment or narrow paid pilot."
        )
    if summary.strength == "partial":
        return (
            "- Close the missing evidence categories, review warnings, and run a focused follow-up "
            "before asking for a paid decision."
        )
    if summary.strength == "weak":
        return (
            "- Treat this as discovery output. Agree on a narrower pilot surface and regenerate "
            "the "
            "assessment package with more evidence."
        )
    return (
        "- Build or locate an assessment package first, then regenerate this summary from its "
        "manifest."
    )


def _paid_pilot_recommendation(summary: PilotSummary) -> str:
    if summary.strength == "strong":
        return "- Recommend a paid-assessment or paid-pilot conversation if buyer urgency exists."
    if summary.strength == "partial":
        return "- Defer paid conversion until evidence gaps and warnings are reviewed."
    if summary.strength == "weak":
        return "- Do not recommend a paid pilot yet; use this as qualification input."
    return "- No paid pilot recommendation can be made without assessment evidence."


def _limitations(summary: PilotSummary) -> str:
    return (
        "- This summary does not prove production usage, customer approval, compliance status, "
        "legal sufficiency, or risk elimination. It summarizes local source-free assessment "
        f"metadata with a `{summary.strength}` evidence-strength label."
    )


def _sections_from_markdown(text: str) -> tuple[tuple[str, str], ...]:
    sections: list[tuple[str, str]] = []
    current_heading = ""
    current_lines: list[str] = []
    for line in text.splitlines():
        if line.startswith("## "):
            if current_heading:
                sections.append((current_heading, "\n".join(current_lines)))
            current_heading = line[3:]
            current_lines = []
        elif current_heading:
            current_lines.append(line)
    if current_heading:
        sections.append((current_heading, "\n".join(current_lines)))
    return tuple(sections)


def _html_section(heading: str, content: str) -> str:
    return f"<section><h2>{escape(heading)}</h2><p>{escape(content.strip())}</p></section>\n"
