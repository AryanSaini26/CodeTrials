"""Render a PR gate report as a Markdown comment."""

from __future__ import annotations

from codetrials.pr.gate import PRGateReport

_VERDICT_BADGE = {
    "pass": "✅ **CodeTrials gate: pass**",
    "warn": "⚠️ **CodeTrials gate: warnings**",
    "block": "🛑 **CodeTrials gate: blocked**",
}


def render_pr_comment(report: PRGateReport) -> str:
    """Return a Markdown comment summarizing the gate decision."""
    lines: list[str] = [_VERDICT_BADGE.get(report.verdict, report.verdict), ""]
    lines.append(
        f"Reviewed **{len(report.changed_files)}** changed file(s)"
        + (f" · areas: {', '.join(report.route.areas)}" if report.route.areas else "")
    )
    if report.route.recommended_packs:
        lines.append("")
        lines.append(
            "**Recommended packs:** " + ", ".join(f"`{p}`" for p in report.route.recommended_packs)
        )

    if report.findings:
        lines.append("")
        lines.append("**Insecure-code findings**")
        lines.append("")
        lines.append("| Severity | Category | File | Snippet |")
        lines.append("| --- | --- | --- | --- |")
        for finding in report.findings[:25]:
            snippet = finding.line.replace("|", "\\|")[:80]
            lines.append(
                f"| {finding.severity} | {finding.category} | `{finding.file}` | `{snippet}` |"
            )

    if report.injection_hits:
        lines.append("")
        lines.append("**Prompt-injection signals in the diff**")
        lines.append("")
        for hit in report.injection_hits[:10]:
            lines.append(f"- {hit.rule_id}: `{hit.snippet[:100]}`")

    if not report.findings and not report.injection_hits:
        lines.append("")
        lines.append("No insecure-code patterns or prompt-injection signals detected.")

    lines.append("")
    lines.append("---")
    lines.append(
        "_Heuristic triage from changed files; not a substitute for full review._"
    )
    return "\n".join(lines)
