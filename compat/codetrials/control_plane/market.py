"""Competitor comparison and strategic acquirer map — factual and conservative.

Capabilities CodeTrials cannot verify for a competitor are marked ``unknown``
rather than asserted. Nothing here is defamatory; it positions CodeTrials by
capability category.
"""

from __future__ import annotations

# Capability dimensions used in the comparison. "yes" only for CodeTrials, which
# we can verify; competitors are "unknown" unless publicly obvious by category.
_DIMENSIONS = (
    "post-run evaluation",
    "pre-action enforcement",
    "repo-aware policy",
    "intent-bound permissions",
    "hidden tests",
    "agent PR classification",
    "runtime staging",
    "agent identity attestation",
    "AI-SBOM",
    "CODEOWNERS routing",
    "GitHub required checks",
    "board/CISO reporting",
    "self-hosted mode",
)

# Category -> the dimensions that category of tool is generally known to cover.
_CATEGORY_COVERAGE: dict[str, tuple[str, ...]] = {
    "agent auth": ("intent-bound permissions",),
    "agent observability/evals": ("post-run evaluation",),
    "developer security": ("post-run evaluation", "self-hosted mode"),
    "sandbox/runtime": ("runtime staging", "self-hosted mode"),
    "agent vendors": (),
}

_COMPETITORS: dict[str, tuple[str, ...]] = {
    "agent auth": ("Arcade",),
    "agent observability/evals": ("LangSmith", "Braintrust", "Arize", "Patronus"),
    "developer security": ("Aikido", "Snyk", "Semgrep", "Socket"),
    "sandbox/runtime": ("E2B", "Daytona"),
    "agent vendors": ("Claude Code", "Codex", "Copilot", "Cursor", "Devin", "OpenHands"),
}


def render_competitor_comparison() -> str:
    lines = [
        "# Competitive comparison",
        "",
        "Conservative positioning by capability. CodeTrials capabilities are verified "
        "in this repository; competitor capabilities CodeTrials cannot verify are "
        "marked `unknown` (not a claim they lack them).",
        "",
        "## CodeTrials capabilities",
        "",
    ]
    lines += [f"- {dim}" for dim in _DIMENSIONS]
    lines += ["", "## By competitor category", ""]
    for category, names in _COMPETITORS.items():
        covered = _CATEGORY_COVERAGE.get(category, ())
        lines.append(f"### {category}")
        lines.append("")
        lines.append("Examples: " + ", ".join(names) + ".")
        lines.append("")
        lines.append("| Dimension | This category (typical) | CodeTrials |")
        lines.append("| --- | --- | --- |")
        for dim in _DIMENSIONS:
            theirs = "yes" if dim in covered else "unknown"
            lines.append(f"| {dim} | {theirs} | yes |")
        lines.append("")
    lines += [
        "CodeTrials' wedge is **pre-action enforcement specialized for software "
        "engineering agents** — repo/PR/CODEOWNERS-aware, intent-bound, with "
        "attestations and AI-SBOM. That combination is what the categories above "
        "do not, by themselves, provide.",
        "",
    ]
    return "\n".join(lines) + "\n"


_ACQUIRERS: dict[str, tuple[str, ...]] = {
    "AI coding agent vendors": ("OpenAI", "Anthropic", "GitHub/Microsoft", "Cursor",
                                "Cognition", "IBM"),
    "developer security": ("Snyk", "Semgrep", "Aikido", "Socket"),
    "observability": ("Datadog", "New Relic", "Splunk", "Grafana Labs"),
    "identity/security": ("Okta", "Cloudflare", "Zscaler", "Palo Alto Networks"),
    "developer platforms": ("GitLab", "Atlassian", "JetBrains"),
}

_ASSET_VALUE: dict[str, dict[str, str]] = {
    "AI coding agent vendors": {
        "runtime enforcement": "high — safety story for shipping agents",
        "agent trust data": "high — benchmark and routing",
        "AI-SBOM": "high — provenance for generated code",
    },
    "developer security": {
        "evidence bundles": "high — auditable findings",
        "PR governance": "high — extends scanning to agent PRs",
        "AI-SBOM": "high — software supply chain for AI",
    },
    "observability": {
        "runtime enforcement": "medium — adds control to tracing",
        "policy simulation": "medium — what-if analysis",
    },
    "identity/security": {
        "intent-bound permissions": "high — least-privilege for agents",
        "agent identity attestation": "high — verifiable agent identity",
    },
    "developer platforms": {
        "GitHub required checks": "high — native workflow integration",
        "CODEOWNERS routing": "high — fits existing review model",
        "self-hosted deployment": "high — enterprise fit",
    },
}


def render_acquisition_map() -> str:
    lines = [
        "# Strategic acquirer map",
        "",
        "Which CodeTrials assets matter to which kind of acquirer. This is strategy "
        "input, not a claim that any acquisition is likely or underway.",
        "",
    ]
    for category, names in _ACQUIRERS.items():
        lines.append(f"## {category}")
        lines.append("")
        lines.append("Examples: " + ", ".join(names) + ".")
        lines.append("")
        assets = _ASSET_VALUE.get(category, {})
        if assets:
            lines.append("| Asset | Value |")
            lines.append("| --- | --- |")
            for asset, value in assets.items():
                lines.append(f"| {asset} | {value} |")
        lines.append("")
    return "\n".join(lines) + "\n"
