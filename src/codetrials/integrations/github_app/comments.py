"""Build a PR comment summarizing a CodeTrials gate result."""

from __future__ import annotations

_BADGE = {
    "pass": "✅ **CodeTrials: safe**",
    "warn": "⚠️ **CodeTrials: warnings**",
    "block": "🛑 **CodeTrials: blocked**",
    "require_approval": "🔶 **CodeTrials: approval required**",
}


def build_app_comment(
    verdict: str,
    *,
    agent: str | None = None,
    finding_count: int = 0,
    recommended_packs: tuple[str, ...] = (),
    report_url: str | None = None,
) -> str:
    """Render the PR comment the GitHub App posts."""
    lines = [_BADGE.get(verdict, f"**CodeTrials: {verdict}**"), ""]
    if agent:
        lines.append(f"Independent verification of work attributed to **{agent}**.")
    lines.append(f"Findings: {finding_count}")
    if recommended_packs:
        lines.append("Recommended packs: " + ", ".join(f"`{p}`" for p in recommended_packs))
    if report_url:
        lines += ["", f"[View full report]({report_url})"]
    lines += [
        "",
        "---",
        "_CodeTrials independently verified this PR. Reply `/codetrials explain` for detail._",
    ]
    return "\n".join(lines)
