"""Pilot scope generation for Launch Kit workflows."""

from __future__ import annotations

import re
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Literal

ScopeProfile = Literal[
    "github-mcp-ci",
    "github-only",
    "mcp-security",
    "adr-only",
    "trust-center-only",
    "assessment-lite",
    "regulated-fintech",
    "startup-default",
]

SCOPE_PROFILE_ORDER: tuple[ScopeProfile, ...] = (
    "github-mcp-ci",
    "github-only",
    "mcp-security",
    "adr-only",
    "trust-center-only",
    "assessment-lite",
    "regulated-fintech",
    "startup-default",
)

SCOPE_SECTIONS: tuple[str, ...] = (
    "objective",
    "included systems",
    "excluded systems",
    "privacy boundaries",
    "data handling",
    "success criteria",
    "timeline",
    "buyer responsibilities",
    "CodeTrials responsibilities",
    "deliverables",
    "limitations",
)

_SOURCE_FREE_FORBIDDEN = (
    "source code",
    "raw source",
    "raw prompts",
    "raw logs",
    "raw diffs",
    "secrets",
    "private buyer data",
)
_EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
_URL_RE = re.compile(r"\b(?:https?://|www\.)\S+", re.IGNORECASE)
_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


@dataclass(frozen=True)
class ScopeValidation:
    """Validation result for a generated pilot scope."""

    valid: bool
    profile: str
    sections_present: tuple[str, ...]
    missing_sections: tuple[str, ...]
    privacy_boundaries_present: bool
    source_free: bool
    issues: tuple[str, ...]


@dataclass(frozen=True)
class ScopeProfileDefinition:
    """A reusable source-free pilot scope template."""

    profile: ScopeProfile
    title: str
    objective: str
    included_systems: tuple[str, ...]
    excluded_systems: tuple[str, ...]
    success_criteria: tuple[str, ...]
    timeline: tuple[str, ...]
    buyer_responsibilities: tuple[str, ...]
    codetrials_responsibilities: tuple[str, ...]
    deliverables: tuple[str, ...]
    limitations: tuple[str, ...]


_COMMON_PRIVACY_BOUNDARIES: tuple[str, ...] = (
    "Do not collect names, emails, company names, repository URLs, source code, prompts, raw logs, "
    "diffs, secrets, customer data, or private buyer data.",
    "Use source-free summaries, hashes, bucketed labels, fixture data, and buyer-reviewed exports.",
    "Keep all generated artifacts local unless the buyer explicitly exports them.",
)

_COMMON_DATA_HANDLING: tuple[str, ...] = (
    "Persist only source-free assessment artifacts under the local CodeTrials workspace.",
    "Use redaction and bucketed telemetry before reports, proofs, dashboards, or handoff "
    "materials.",
    "Treat configured buyer tools and commands as trusted inputs for this release; this pilot is "
    "not a security sandbox.",
)


def _profile_definitions() -> dict[ScopeProfile, ScopeProfileDefinition]:
    return {
        "github-mcp-ci": ScopeProfileDefinition(
            profile="github-mcp-ci",
            title="GitHub, MCP, and CI Pilot",
            objective=(
                "Evaluate whether CodeTrials can produce useful, source-free governance evidence "
                "across GitHub activity, MCP tool access, and CI telemetry."
            ),
            included_systems=(
                "GitHub webhook or fixture telemetry",
                "MCP server/tool-call telemetry",
                "CI status and failure-category telemetry",
                "Launch Kit reports, proofs, and local dashboard artifacts",
            ),
            excluded_systems=(
                "Production credential brokering or enforcement rollout",
                "Hosted SaaS, authentication, billing, or cloud runners",
                "Raw repository contents, prompts, terminal logs, diffs, and secrets",
            ),
            success_criteria=(
                "GitHub, MCP, and CI telemetry can be represented source-free.",
                "High-risk sessions are visible when present in fixtures or approved telemetry.",
                "Proofs and reports can be generated and reviewed locally.",
                "The buyer identifies at least one useful governance gap, control need, or next "
                "step.",
            ),
            timeline=(
                "Day 0 kickoff",
                "Days 1-4 setup and telemetry review",
                "Day 5 pilot review",
            ),
            buyer_responsibilities=(
                "Provide source-free fixture exports or approve local telemetry capture "
                "boundaries.",
                "Nominate a technical reviewer for GitHub, MCP, and CI workflow questions.",
                "Review generated reports for usefulness and missing decision criteria.",
            ),
            codetrials_responsibilities=(
                "Generate source-free scope, success criteria, reports, and proof artifacts.",
                "Explain limitations and privacy boundaries before any pilot data handling.",
                "Summarize findings without storing raw private material.",
            ),
            deliverables=(
                "Pilot scope and mutual action plan",
                "Source-free telemetry and risk summary",
                "Local HTML/Markdown report and proof bundle",
            ),
            limitations=(
                "No live enforcement or automated blocking is promised for this pilot.",
                "Results depend on the completeness of source-free fixtures or approved telemetry.",
            ),
        ),
        "github-only": ScopeProfileDefinition(
            profile="github-only",
            title="GitHub-Only Pilot",
            objective=(
                "Assess whether CodeTrials can summarize agent-related GitHub workflow risk "
                "without collecting source code, repository identifiers, or private PR content."
            ),
            included_systems=(
                "GitHub webhook or fixture event categories",
                "PR and check-run status buckets",
                "Source-free review, policy, and evidence summaries",
            ),
            excluded_systems=(
                "MCP tool telemetry",
                "CI raw logs and runner internals",
                "Production GitHub App installation outside approved pilot boundaries",
            ),
            success_criteria=(
                "GitHub events produce a useful source-free agent workflow summary.",
                "Risk categories and proof artifacts are understandable to security and "
                "engineering.",
                "The buyer can decide whether a broader MCP/CI pilot is warranted.",
            ),
            timeline=("Day 0 kickoff", "Days 1-2 GitHub fixture review", "Day 3 report review"),
            buyer_responsibilities=(
                "Provide GitHub event fixtures or approve local fixture-mode testing.",
                "Confirm which GitHub risk categories matter for the pilot.",
            ),
            codetrials_responsibilities=(
                "Generate source-free GitHub summary artifacts.",
                "Document what GitHub-only evidence cannot prove.",
            ),
            deliverables=(
                "GitHub-only pilot report",
                "Evidence summary",
                "Next-scope recommendation",
            ),
            limitations=("GitHub-only evidence cannot evaluate MCP or CI controls.",),
        ),
        "mcp-security": ScopeProfileDefinition(
            profile="mcp-security",
            title="MCP Security Pilot",
            objective=(
                "Evaluate source-free visibility into MCP tool access, permission categories, and "
                "risky data-flow patterns."
            ),
            included_systems=(
                "MCP server/tool metadata",
                "Source-free tool-call categories",
                "Gateway-compatible risk summaries and proof artifacts",
            ),
            excluded_systems=(
                "Raw MCP inputs or outputs",
                "Credential issuance beyond fixture or approved local pilot boundaries",
                "Production kill-switch automation",
            ),
            success_criteria=(
                "MCP tool-call telemetry can be classified without raw payload storage.",
                "Risky permission or data-flow categories are visible in reports.",
                "The buyer understands what policy controls would be needed next.",
            ),
            timeline=("Day 0 kickoff", "Days 1-3 MCP telemetry review", "Day 4 security review"),
            buyer_responsibilities=(
                "Share source-free MCP tool categories or fixture examples.",
                "Identify sensitive data labels and approval expectations.",
            ),
            codetrials_responsibilities=(
                "Generate MCP security summaries and limitations.",
                "Avoid storing raw tool inputs, outputs, prompts, or secrets.",
            ),
            deliverables=("MCP security report", "Gateway-style risk summary", "Proof explanation"),
            limitations=(
                "This pilot demonstrates visibility; production enforcement remains separate.",
            ),
        ),
        "adr-only": ScopeProfileDefinition(
            profile="adr-only",
            title="ADR-Only Assessment",
            objective=(
                "Use source-free incident and decision records to assess whether AI agent change "
                "risk can be reviewed through ADR-style governance."
            ),
            included_systems=(
                "ADR reports",
                "Incident categories",
                "Decision and evidence summaries",
            ),
            excluded_systems=(
                "Live telemetry capture",
                "Production incident automation",
                "Raw logs",
            ),
            success_criteria=(
                "ADR artifacts identify useful policy or ownership gaps.",
                "Decision records are understandable without private implementation details.",
            ),
            timeline=("Day 0 kickoff", "Days 1-2 ADR review", "Day 3 decision review"),
            buyer_responsibilities=(
                "Select source-free incident or decision scenarios for assessment.",
                "Review whether ADR outputs fit internal governance workflows.",
            ),
            codetrials_responsibilities=(
                "Generate ADR-focused summaries and proof references.",
                "Document what cannot be inferred without live telemetry.",
            ),
            deliverables=("ADR assessment report", "Decision summary", "Recommended next controls"),
            limitations=("ADR-only scope cannot prove live runtime behavior.",),
        ),
        "trust-center-only": ScopeProfileDefinition(
            profile="trust-center-only",
            title="Trust Center Evidence Pilot",
            objective=(
                "Package source-free CodeTrials evidence into a buyer-reviewable trust posture "
                "report."
            ),
            included_systems=("Trust evidence index", "Proof artifacts", "Security-review package"),
            excluded_systems=(
                "Live tool proxying",
                "Raw code or log review",
                "Compliance certification",
            ),
            success_criteria=(
                "Evidence artifacts are easy to inspect locally.",
                "Limitations and trust boundaries are explicit.",
                "The buyer can map outputs to internal review needs.",
            ),
            timeline=("Day 0 kickoff", "Days 1-2 evidence package", "Day 3 trust review"),
            buyer_responsibilities=(
                "Identify required evidence categories.",
                "Review whether the package supports security review.",
            ),
            codetrials_responsibilities=(
                "Generate a source-free evidence package.",
                "Avoid unsupported compliance or certification claims.",
            ),
            deliverables=("Trust evidence report", "Proof bundle", "Security-review notes"),
            limitations=("This scope is readiness evidence, not a formal compliance audit.",),
        ),
        "assessment-lite": ScopeProfileDefinition(
            profile="assessment-lite",
            title="Assessment Lite",
            objective=(
                "Run a narrow, source-free assessment to determine whether a paid pilot or broader "
                "security assessment is worthwhile."
            ),
            included_systems=(
                "Launch intake",
                "Discovery questions",
                "One selected evidence surface",
            ),
            excluded_systems=(
                "Multiple live integrations",
                "Custom enforcement policy",
                "Vendor APIs",
            ),
            success_criteria=(
                "A qualified/maybe/unqualified recommendation is explainable.",
                "The buyer identifies a useful follow-up question or disqualifier.",
            ),
            timeline=("Day 0 kickoff", "Day 1 review", "Day 2 recommendation"),
            buyer_responsibilities=(
                "Complete a source-free intake.",
                "Choose one evidence surface to examine.",
            ),
            codetrials_responsibilities=(
                "Generate assessment-lite outputs and next-step options.",
                "Keep all scope claims conservative and source-free.",
            ),
            deliverables=(
                "Assessment-lite report",
                "Qualification score",
                "Next-step recommendation",
            ),
            limitations=("Assessment-lite is intentionally shallow and does not replace a pilot.",),
        ),
        "regulated-fintech": ScopeProfileDefinition(
            profile="regulated-fintech",
            title="Regulated Fintech Pilot",
            objective=(
                "Evaluate whether source-free AI coding-agent governance evidence can support a "
                "regulated security review without exposing private implementation data."
            ),
            included_systems=(
                "Strict privacy boundaries",
                "Evidence/proof package",
                "GitHub, CI, MCP, or Trust Center categories selected by the buyer",
            ),
            excluded_systems=(
                "Customer financial data",
                "PII, secrets, production credentials, or account identifiers",
                "Compliance certification or legal attestation",
            ),
            success_criteria=(
                "Privacy restrictions are enforceable in generated artifacts.",
                "Risk findings are reviewable by security, governance, and engineering.",
                "The buyer can decide whether a controlled paid assessment is justified.",
            ),
            timeline=(
                "Day 0 kickoff",
                "Days 1-2 privacy and security review",
                "Days 3-5 pilot evidence review",
            ),
            buyer_responsibilities=(
                "Confirm approved source-free data categories.",
                "Provide a reviewer for security and governance constraints.",
            ),
            codetrials_responsibilities=(
                "Use strict source-free defaults.",
                "Call out limitations and unsupported compliance claims.",
            ),
            deliverables=("Regulated pilot report", "Privacy boundary summary", "Proof package"),
            limitations=(
                "Outputs are governance evidence, not regulatory advice or certification.",
            ),
        ),
        "startup-default": ScopeProfileDefinition(
            profile="startup-default",
            title="Startup Default Pilot",
            objective=(
                "Quickly determine whether CodeTrials can help a small engineering team understand "
                "AI coding-agent risk without adding heavy process."
            ),
            included_systems=("Launch intake", "GitHub or fixture telemetry", "Source-free report"),
            excluded_systems=(
                "Enterprise SSO/RBAC",
                "Complex custom policy",
                "Long procurement review",
            ),
            success_criteria=(
                "A useful report is generated quickly.",
                "The buyer can identify one practical next control or reason to defer.",
            ),
            timeline=("Day 0 kickoff", "Day 1 setup", "Day 2 report review"),
            buyer_responsibilities=(
                "Choose one simple workflow or fixture to examine.",
                "Give fast feedback on report usefulness.",
            ),
            codetrials_responsibilities=(
                "Keep setup lightweight and local-first.",
                "Avoid overclaiming enterprise readiness for a small pilot.",
            ),
            deliverables=(
                "Startup pilot report",
                "Actionable next-step list",
                "Scope upgrade path",
            ),
            limitations=("Startup-default scope optimizes speed over deep control coverage.",),
        ),
    }


def list_scope_profiles() -> tuple[ScopeProfile, ...]:
    """Return supported pilot scope profiles in deterministic order."""

    return SCOPE_PROFILE_ORDER


def generate_scope(profile: str) -> str:
    """Generate a source-free pilot scope Markdown document."""

    definition = _get_scope_profile(profile)
    lines = [
        f"# Pilot Scope: {definition.title}",
        "",
        f"Profile: `{definition.profile}`",
        "",
        "This scope is source-free by default. It does not request names, emails, company names, "
        "repository URLs, source code, prompts, raw logs, diffs, secrets, or private buyer data.",
        "",
        "## objective",
        "",
        definition.objective,
        "",
        "## included systems",
        "",
    ]
    lines.extend(_bullet_lines(definition.included_systems))
    lines.extend(["", "## excluded systems", ""])
    lines.extend(_bullet_lines(definition.excluded_systems))
    lines.extend(["", "## privacy boundaries", ""])
    lines.extend(_bullet_lines(_COMMON_PRIVACY_BOUNDARIES))
    lines.extend(["", "## data handling", ""])
    lines.extend(_bullet_lines(_COMMON_DATA_HANDLING))
    lines.extend(["", "## success criteria", ""])
    lines.extend(_bullet_lines(definition.success_criteria))
    lines.extend(["", "## timeline", ""])
    lines.extend(_bullet_lines(definition.timeline))
    lines.extend(["", "## buyer responsibilities", ""])
    lines.extend(_bullet_lines(definition.buyer_responsibilities))
    lines.extend(["", "## CodeTrials responsibilities", ""])
    lines.extend(_bullet_lines(definition.codetrials_responsibilities))
    lines.extend(["", "## deliverables", ""])
    lines.extend(_bullet_lines(definition.deliverables))
    lines.extend(["", "## limitations", ""])
    lines.extend(_bullet_lines(definition.limitations))
    return "\n".join(lines).rstrip() + "\n"


def validate_scope_text(text: str) -> ScopeValidation:
    """Validate a pilot scope Markdown document."""

    sections_present = tuple(
        _normalize_heading(match.group(1)) for match in _HEADING_RE.finditer(text)
    )
    missing = tuple(
        section for section in SCOPE_SECTIONS if _normalize_heading(section) not in sections_present
    )
    profile = _extract_profile(text)
    issues: list[str] = []
    if not profile:
        issues.append("missing profile")
    for section in missing:
        issues.append(f"missing section: {section}")
    if _EMAIL_RE.search(text):
        issues.append("contains email-like value")
    if _URL_RE.search(text):
        issues.append("contains URL-like value")
    privacy_boundaries_present = "privacy boundaries" in sections_present
    source_free = not any(issue.startswith("contains ") for issue in issues)
    valid = not issues and privacy_boundaries_present
    return ScopeValidation(
        valid=valid,
        profile=profile or "unknown",
        sections_present=sections_present,
        missing_sections=missing,
        privacy_boundaries_present=privacy_boundaries_present,
        source_free=source_free,
        issues=tuple(issues),
    )


def validate_scope(path: Path) -> ScopeValidation:
    """Load and validate a scope document from disk."""

    return validate_scope_text(path.read_text(encoding="utf-8"))


def scope_report_html(scope_path: Path) -> str:
    """Render a standalone HTML validation report for a pilot scope."""

    text = scope_path.read_text(encoding="utf-8")
    result = validate_scope_text(text)
    section_rows = "\n".join(
        "<tr>"
        f"<td>{escape(section)}</td>"
        f"<td>{'yes' if _normalize_heading(section) in result.sections_present else 'no'}</td>"
        "</tr>"
        for section in SCOPE_SECTIONS
    )
    issues = result.issues or ("none",)
    issue_items = "\n".join(f"<li>{escape(issue)}</li>" for issue in issues)
    status = "valid" if result.valid else "invalid"
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>CodeTrials Pilot Scope Report</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 2rem; max-width: 960px; }}
    table {{ border-collapse: collapse; width: 100%; }}
    th, td {{ border: 1px solid #d0d7de; padding: 0.5rem; text-align: left; }}
    .valid {{ color: #116329; }}
    .invalid {{ color: #b42318; }}
    code {{ background: #f6f8fa; padding: 0.1rem 0.25rem; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>CodeTrials Pilot Scope Report</h1>
  <p>Status: <strong class="{status}">{status}</strong></p>
  <p>Profile: <code>{escape(result.profile)}</code></p>
  <p>Privacy boundaries included: {'yes' if result.privacy_boundaries_present else 'no'}</p>
  <p>Source-free validation: {'yes' if result.source_free else 'no'}</p>
  <h2>Required sections</h2>
  <table>
    <thead><tr><th>Section</th><th>Present</th></tr></thead>
    <tbody>{section_rows}</tbody>
  </table>
  <h2>Issues</h2>
  <ul>{issue_items}</ul>
</body>
</html>
"""


def write_scope(path: Path, profile: str) -> Path:
    """Write a generated scope document."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(generate_scope(profile), encoding="utf-8")
    return path


def write_scope_report(path: Path, scope_path: Path) -> Path:
    """Write an HTML validation report for a scope document."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(scope_report_html(scope_path), encoding="utf-8")
    return path


def _bullet_lines(items: tuple[str, ...]) -> list[str]:
    return [f"- {item}" for item in items]


def _extract_profile(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("Profile:"):
            return line.removeprefix("Profile:").strip().strip("`")
    return ""


def _get_scope_profile(profile: str) -> ScopeProfileDefinition:
    normalized = profile.strip().lower().replace("_", "-")
    profiles = _profile_definitions()
    if normalized not in profiles:
        choices = ", ".join(SCOPE_PROFILE_ORDER)
        raise ValueError(f"unknown scope profile {profile!r}; choose one of: {choices}")
    return profiles[normalized]


def _normalize_heading(value: str) -> str:
    return value.strip().lower()
