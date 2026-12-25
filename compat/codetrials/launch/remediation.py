"""Launch Kit remediation summary generation."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from hashlib import sha256
from html import escape
from pathlib import Path

REMEDIATION_CATEGORIES: tuple[str, ...] = (
    "tighten_github_permissions",
    "enable_mcp_auth",
    "require_mcp_attestation",
    "tighten_credential_scope",
    "enforce_privacy_policy",
    "review_high_risk_sessions",
    "investigate_incident",
    "run_redteam_validation",
    "refresh_trust_evidence",
    "verify_proofs",
)

_TEXT_SUFFIXES = {".json", ".jsonl", ".md", ".html", ".txt", ".yaml", ".yml"}
_PRIVATE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    re.compile(r"\b(?:https?://|www\.)\S+", re.IGNORECASE),
    re.compile(r"\b(?:api[_-]?key|token|secret)\s*[:=]\s*\S+", re.I),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)
_CRITICAL_TERMS = ("critical", "blocked", "block", "secret", "exfiltration", "incident")


@dataclass(frozen=True)
class RemediationEvidence:
    """Source-free evidence metadata for a recommendation."""

    path: str
    sha256: str
    size_bytes: int


@dataclass(frozen=True)
class RemediationRecommendation:
    """One source-free remediation recommendation."""

    category: str
    priority: str
    recommendation: str
    evidence: tuple[RemediationEvidence, ...]
    evidence_hashes: tuple[str, ...]
    status: str
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class RemediationSummary:
    """Launch remediation summary."""

    source_root: str
    recommendations: tuple[RemediationRecommendation, ...]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class _CategoryDefinition:
    category: str
    keywords: tuple[str, ...]
    recommendation: str
    default_priority: str


def summarize_remediation(source_root: Path) -> RemediationSummary:
    """Summarize remediation recommendations from source-free artifacts."""

    source = source_root.resolve()
    files = _collect_files(source) if source.exists() else ()
    recommendations = tuple(
        _recommendation_for(source, definition, files) for definition in _category_definitions()
    )
    warnings = tuple(warning for item in recommendations for warning in item.warnings)
    if not source.exists():
        warnings = (f"artifact source does not exist: {source_root}", *warnings)
    return RemediationSummary(
        source_root=str(source_root),
        recommendations=recommendations,
        warnings=warnings,
    )


def remediation_summary_markdown(summary: RemediationSummary) -> str:
    """Render a source-free remediation summary as Markdown."""

    lines = [
        "# CodeTrials Launch Remediation Summary",
        "",
        "This source-free summary links recommendations to artifact hashes where evidence is "
        "available. It does not copy private source, prompts, logs, diffs, secrets, names, emails, "
        "URLs, or customer data.",
        "",
        f"Source root: `{summary.source_root}`",
        f"Warnings: {len(summary.warnings)}",
        "",
        "## Recommendations",
        "",
    ]
    for item in summary.recommendations:
        hashes = ", ".join(item.evidence_hashes) if item.evidence_hashes else "unavailable"
        lines.extend(
            [
                f"### {item.category}",
                "",
                f"- Priority: `{item.priority}`",
                f"- Status: `{item.status}`",
                f"- Recommendation: {item.recommendation}",
                f"- Evidence hashes: {hashes}",
                "",
            ]
        )
        if item.evidence:
            lines.append("Evidence:")
            lines.append("")
            for evidence in item.evidence:
                lines.append(
                    f"- `{evidence.path}` sha256 `{evidence.sha256}` size {evidence.size_bytes}"
                )
            lines.append("")
        if item.warnings:
            lines.append("Warnings:")
            lines.append("")
            lines.extend(f"- {warning}" for warning in item.warnings)
            lines.append("")
    lines.extend(["## Summary warnings", ""])
    lines.extend(f"- {warning}" for warning in summary.warnings)
    if not summary.warnings:
        lines.append("- none")
    return "\n".join(lines).rstrip() + "\n"


def write_remediation_summary(source_root: Path, out: Path) -> Path:
    """Write the remediation summary Markdown."""

    out.parent.mkdir(parents=True, exist_ok=True)
    markdown = remediation_summary_markdown(summarize_remediation(source_root))
    out.write_text(markdown, encoding="utf-8")
    return out


def remediation_report_html(summary_path: Path) -> str:
    """Render a standalone HTML report from a remediation Markdown summary."""

    markdown = summary_path.read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>CodeTrials Launch Remediation Summary</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; max-width: 1000px; }}
    pre {{ white-space: pre-wrap; background: #f6f8fa; padding: 1rem; border-radius: 8px; }}
  </style>
</head>
<body>
  <h1>CodeTrials Launch Remediation Summary</h1>
  <p>Source-free remediation report generated from local summary metadata.</p>
  <pre>{escape(markdown)}</pre>
</body>
</html>
"""


def write_remediation_report(out: Path, summary_path: Path) -> Path:
    """Write the remediation HTML report."""

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(remediation_report_html(summary_path), encoding="utf-8")
    return out


def _category_definitions() -> tuple[_CategoryDefinition, ...]:
    return (
        _CategoryDefinition(
            "tighten_github_permissions",
            ("github", "permission", "app"),
            "Review GitHub App permissions and remove scopes not needed for the pilot.",
            "medium",
        ),
        _CategoryDefinition(
            "enable_mcp_auth",
            ("mcp", "auth"),
            "Require authentication for MCP servers before expanding pilot telemetry.",
            "high",
        ),
        _CategoryDefinition(
            "require_mcp_attestation",
            ("mcp", "attestation", "tool"),
            "Require MCP tool/server attestation for trusted pilot workflows.",
            "high",
        ),
        _CategoryDefinition(
            "tighten_credential_scope",
            ("credential", "token", "secret", "scope"),
            "Reduce credential scope and document the remaining approved access boundary.",
            "critical",
        ),
        _CategoryDefinition(
            "enforce_privacy_policy",
            ("privacy", "redaction", "source-free"),
            "Enforce the selected source-free privacy policy before sharing pilot artifacts.",
            "critical",
        ),
        _CategoryDefinition(
            "review_high_risk_sessions",
            ("high-risk", "high_risk", "session", "risk"),
            "Review high-risk agent sessions and assign owners for unresolved findings.",
            "high",
        ),
        _CategoryDefinition(
            "investigate_incident",
            ("incident", "adr", "forensic"),
            "Investigate incident-like evidence and capture an ADR or decision record.",
            "high",
        ),
        _CategoryDefinition(
            "run_redteam_validation",
            ("redteam", "red-team", "attack", "scenario"),
            "Run Red Team validation for high-risk tools, workflows, or policy gaps.",
            "medium",
        ),
        _CategoryDefinition(
            "refresh_trust_evidence",
            ("trust", "evidence", "freshness"),
            "Refresh Trust Center evidence and mark stale or missing artifacts.",
            "medium",
        ),
        _CategoryDefinition(
            "verify_proofs",
            ("proof", "verify", "signature"),
            "Verify proof artifacts and investigate any missing or failed verification.",
            "high",
        ),
    )


def _recommendation_for(
    source: Path,
    definition: _CategoryDefinition,
    files: tuple[Path, ...],
) -> RemediationRecommendation:
    matched = tuple(
        file_path
        for file_path in files
        if any(keyword in file_path.as_posix().lower() for keyword in definition.keywords)
    )
    evidence = tuple(_evidence_metadata(source, file_path) for file_path in matched[:10])
    warnings: list[str] = []
    if not evidence:
        warnings.append(f"missing evidence for remediation category: {definition.category}")
    private_pattern_found = any(_file_has_private_pattern(file_path) for file_path in matched)
    if private_pattern_found:
        warnings.append(f"private data pattern detected in evidence for: {definition.category}")
    priority = (
        "critical"
        if any(_file_has_critical_terms(file_path) for file_path in matched)
        else definition.default_priority
    )
    return RemediationRecommendation(
        category=definition.category,
        priority=priority,
        recommendation=definition.recommendation,
        evidence=evidence,
        evidence_hashes=tuple(item.sha256 for item in evidence),
        status="evidence_available" if evidence else "needs_evidence",
        warnings=tuple(warnings),
    )


def _collect_files(source: Path) -> tuple[Path, ...]:
    return tuple(
        file_path
        for file_path in source.rglob("*")
        if file_path.is_file()
        and ".git" not in file_path.parts
        and "worktrees" not in file_path.parts
    )


def _evidence_metadata(source: Path, file_path: Path) -> RemediationEvidence:
    data = file_path.read_bytes()
    return RemediationEvidence(
        path=file_path.relative_to(source).as_posix(),
        sha256=sha256(data).hexdigest(),
        size_bytes=len(data),
    )


def _file_text(file_path: Path) -> str:
    if file_path.suffix.lower() not in _TEXT_SUFFIXES:
        return ""
    return file_path.read_text(encoding="utf-8", errors="replace")


def _file_has_private_pattern(file_path: Path) -> bool:
    text = _file_text(file_path)
    return bool(text and any(pattern.search(text) for pattern in _PRIVATE_PATTERNS))


def _file_has_critical_terms(file_path: Path) -> bool:
    text = _file_text(file_path).lower()
    return bool(text and any(term in text for term in _CRITICAL_TERMS))
