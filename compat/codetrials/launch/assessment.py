"""Buyer-facing Launch assessment package builder."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from typing import cast

ASSESSMENT_CATEGORIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("console report", ("console",)),
    ("sensor report", ("sensor",)),
    ("ADR report", ("adr", "incident")),
    ("Trust Center report", ("trust",)),
    ("pilot/security review package", ("pilot", "security-review")),
    ("proof verification summary", ("proof",)),
    ("privacy summary", ("privacy",)),
    ("risk findings summary", ("risk", "finding")),
    ("governance gaps summary", ("governance", "gap")),
    ("remediation summary", ("remediation", "remedy")),
    ("limitations", ("limitation", "limits")),
)

ASSESSMENT_REQUIRED_FILES: tuple[str, ...] = (
    "manifest.json",
    "assessment-package.md",
    "privacy-summary.md",
    "proof-verification-summary.md",
    "risk-findings-summary.md",
    "governance-gaps-summary.md",
    "remediation-summary.md",
    "limitations.md",
)

_TEXT_SUFFIXES = {".json", ".jsonl", ".md", ".html", ".txt", ".yaml", ".yml"}
_PRIVATE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("email", re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)),
    ("url", re.compile(r"\b(?:https?://|www\.)\S+", re.IGNORECASE)),
    ("secret_assignment", re.compile(r"\b(?:api[_-]?key|token|secret)\s*[:=]\s*\S+", re.I)),
    ("aws_key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
)


@dataclass(frozen=True)
class AssessmentArtifact:
    """Source artifact metadata included in the assessment package."""

    path: str
    sha256: str
    size_bytes: int
    private_pattern_types: tuple[str, ...]


@dataclass(frozen=True)
class AssessmentSection:
    """One assessment package section."""

    name: str
    status: str
    artifacts: tuple[AssessmentArtifact, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class AssessmentPackage:
    """Built assessment package metadata."""

    source_root: str
    output_dir: str
    sections: tuple[AssessmentSection, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def build_assessment_package(source_root: Path, out: Path) -> AssessmentPackage:
    """Build a source-free buyer assessment package from existing artifacts."""

    source = source_root.resolve()
    if not source.exists():
        raise ValueError(f"artifact source does not exist: {source_root}")
    out.mkdir(parents=True, exist_ok=True)
    candidates = _collect_candidate_files(source)
    sections = tuple(
        _build_section(source, name, keywords, candidates)
        for name, keywords in ASSESSMENT_CATEGORIES
    )
    warnings = tuple(warning for section in sections for warning in section.warnings)
    package = AssessmentPackage(
        source_root=str(source_root),
        output_dir=str(out),
        sections=sections,
        warnings=warnings,
    )
    _write_package_files(out, package)
    return package


def validate_assessment_package(path: Path) -> tuple[str, ...]:
    """Validate an assessment package and return issues."""

    issues: list[str] = []
    for filename in ASSESSMENT_REQUIRED_FILES:
        if not (path / filename).is_file():
            issues.append(f"missing required file: {filename}")
    manifest = path / "manifest.json"
    if manifest.exists():
        try:
            json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            issues.append(f"manifest is invalid JSON: {error}")
    for file_path in path.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in _TEXT_SUFFIXES:
            text = file_path.read_text(encoding="utf-8", errors="replace")
            patterns = _private_pattern_types(text)
            if patterns:
                issues.append(
                    f"{file_path.name} contains private pattern(s): {', '.join(patterns)}"
                )
    return tuple(issues)


def assessment_executive_summary(package_dir: Path) -> str:
    """Generate an executive summary from an assessment package."""

    manifest_path = package_dir / "manifest.json"
    if not manifest_path.is_file():
        raise ValueError("assessment package is missing manifest.json")
    raw_obj: object = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(raw_obj, dict):
        raise ValueError("assessment manifest must be a JSON object")
    raw = cast("dict[str, object]", raw_obj)
    sections_obj = raw.get("sections", [])
    if not isinstance(sections_obj, list):
        raise ValueError("assessment manifest sections must be a list")
    sections = [
        cast("dict[str, object]", section)
        for section in cast("list[object]", sections_obj)
        if isinstance(section, dict)
    ]
    present = [
        section
        for section in sections
        if section.get("status") == "present"
    ]
    warnings_obj = raw.get("warnings", [])
    warning_count = len(cast("list[object]", warnings_obj)) if isinstance(warnings_obj, list) else 0
    lines = [
        "# CodeTrials Launch Assessment Executive Summary",
        "",
        "This summary is source-free and references package metadata, hashes, warnings, and "
        "limitations without copying private artifact contents.",
        "",
        f"- Sections with evidence: {len(present)}/{len(sections)}",
        f"- Package warnings: {warning_count}",
        "",
        "## Evidence coverage",
        "",
    ]
    for section in sections:
        artifacts_obj = section.get("artifacts", [])
        artifact_count = (
            len(cast("list[object]", artifacts_obj)) if isinstance(artifacts_obj, list) else 0
        )
        lines.append(
            f"- {section.get('name', 'unknown')}: {section.get('status')} "
            f"({artifact_count} artifact(s))"
        )
    lines.extend(
        [
            "",
            "## Recommended next step",
            "",
            "- Review warnings, confirm privacy boundaries, and decide whether to run a paid "
            "pilot, paid assessment, narrower follow-up, or no-fit closeout.",
        ]
    )
    return "\n".join(lines).rstrip() + "\n"


def write_executive_summary(package_dir: Path, out: Path) -> Path:
    """Write the executive summary Markdown."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(assessment_executive_summary(package_dir), encoding="utf-8")
    return out


def _collect_candidate_files(source: Path) -> tuple[Path, ...]:
    return tuple(
        file_path
        for file_path in source.rglob("*")
        if file_path.is_file()
        and ".git" not in file_path.parts
        and "worktrees" not in file_path.parts
    )


def _build_section(
    source: Path,
    name: str,
    keywords: tuple[str, ...],
    candidates: tuple[Path, ...],
) -> AssessmentSection:
    matched = tuple(
        file_path
        for file_path in candidates
        if any(keyword in file_path.as_posix().lower() for keyword in keywords)
    )
    artifacts = tuple(_artifact_metadata(source, file_path) for file_path in matched[:25])
    warnings: list[str] = []
    if not artifacts:
        warnings.append(f"missing optional artifact category: {name}")
    if any(artifact.private_pattern_types for artifact in artifacts):
        warnings.append(f"private data patterns detected and excluded from copied content: {name}")
    return AssessmentSection(
        name=name,
        status="present" if artifacts else "warning",
        artifacts=artifacts,
        warnings=tuple(warnings),
    )


def _artifact_metadata(source: Path, file_path: Path) -> AssessmentArtifact:
    data = file_path.read_bytes()
    patterns: tuple[str, ...] = ()
    if file_path.suffix.lower() in _TEXT_SUFFIXES:
        patterns = _private_pattern_types(data.decode("utf-8", errors="replace"))
    return AssessmentArtifact(
        path=file_path.relative_to(source).as_posix(),
        sha256=sha256(data).hexdigest(),
        size_bytes=len(data),
        private_pattern_types=patterns,
    )


def _write_package_files(out: Path, package: AssessmentPackage) -> None:
    manifest = package.to_dict()
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (out / "assessment-package.md").write_text(_package_markdown(package), encoding="utf-8")
    _write_named_summary(out / "privacy-summary.md", "Privacy Summary", package, "privacy")
    _write_named_summary(
        out / "proof-verification-summary.md",
        "Proof Verification Summary",
        package,
        "proof",
    )
    _write_named_summary(out / "risk-findings-summary.md", "Risk Findings Summary", package, "risk")
    _write_named_summary(
        out / "governance-gaps-summary.md",
        "Governance Gaps Summary",
        package,
        "governance",
    )
    _write_named_summary(
        out / "remediation-summary.md",
        "Remediation Summary",
        package,
        "remediation",
    )
    (out / "limitations.md").write_text(_limitations_markdown(package), encoding="utf-8")


def _package_markdown(package: AssessmentPackage) -> str:
    lines = [
        "# CodeTrials Launch Assessment Package",
        "",
        "This package is source-free. It includes artifact paths, hashes, sizes, warnings, "
        "privacy summaries, risk summaries, governance gaps, remediation summaries, and "
        "limitations without copying private artifact contents.",
        "",
        "## Sections",
        "",
    ]
    for section in package.sections:
        lines.extend([f"### {section.name}", "", f"Status: `{section.status}`", ""])
        if section.artifacts:
            lines.append("Artifacts:")
            lines.append("")
            for artifact in section.artifacts:
                privacy = (
                    ", ".join(artifact.private_pattern_types)
                    if artifact.private_pattern_types
                    else "none"
                )
                lines.append(
                    f"- `{artifact.path}` sha256 `{artifact.sha256}` size "
                    f"{artifact.size_bytes} private_patterns={privacy}"
                )
        else:
            lines.append("- No matching source-free artifact metadata found.")
        if section.warnings:
            lines.extend(["", "Warnings:", ""])
            lines.extend(f"- {warning}" for warning in section.warnings)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _write_named_summary(path: Path, title: str, package: AssessmentPackage, keyword: str) -> None:
    matching = [section for section in package.sections if keyword in section.name.lower()]
    lines = [
        f"# {title}",
        "",
        "Source-free summary generated from assessment manifest metadata.",
        "",
    ]
    for section in matching:
        lines.append(f"- {section.name}: {section.status}, {len(section.artifacts)} artifact(s)")
    if not matching:
        lines.append("- No matching section found.")
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def _limitations_markdown(package: AssessmentPackage) -> str:
    lines = [
        "# Limitations",
        "",
        "- Missing optional artifacts are warnings, not proof that a control is absent.",
        "- Artifact hashes prove package inputs at build time; they do not certify correctness.",
        "- This package is not legal advice, compliance certification, or production enforcement.",
        "- Private source, prompts, logs, diffs, secrets, names, emails, URLs, and customer data "
        "are not copied into this package.",
        "",
        "## Warnings",
        "",
    ]
    lines.extend(f"- {warning}" for warning in package.warnings)
    if not package.warnings:
        lines.append("- none")
    return "\n".join(lines).rstrip() + "\n"


def _private_pattern_types(text: str) -> tuple[str, ...]:
    return tuple(name for name, pattern in _PRIVATE_PATTERNS if pattern.search(text))
