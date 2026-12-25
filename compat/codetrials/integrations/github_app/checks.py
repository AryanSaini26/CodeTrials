"""Build GitHub Checks API output from a CodeTrials gate verdict."""

from __future__ import annotations

from dataclasses import dataclass

# Maps a CodeTrials verdict to (status, conclusion).
_VERDICT_MAP: dict[str, tuple[str, str]] = {
    "pass": ("completed", "success"),
    "safe": ("completed", "success"),
    "warn": ("completed", "neutral"),
    "block": ("completed", "failure"),
    "blocked": ("completed", "failure"),
    "require_approval": ("completed", "action_required"),
    "needs_review": ("completed", "action_required"),
}


@dataclass(frozen=True, slots=True)
class CheckRun:
    name: str
    status: str
    conclusion: str
    title: str
    summary: str

    def to_payload(self) -> dict[str, object]:
        return {
            "name": self.name,
            "status": self.status,
            "conclusion": self.conclusion,
            "output": {"title": self.title, "summary": self.summary},
        }


def build_check_run(
    verdict: str, *, finding_count: int = 0, report_url: str | None = None
) -> CheckRun:
    """Translate a gate verdict into a Checks API run payload."""
    status, conclusion = _VERDICT_MAP.get(verdict, ("completed", "neutral"))
    title = {
        "success": "CodeTrials: safe",
        "neutral": "CodeTrials: warnings",
        "failure": "CodeTrials: blocked",
        "action_required": "CodeTrials: approval needed",
    }.get(conclusion, "CodeTrials")
    summary = f"Independent verification verdict: **{verdict}** · {finding_count} finding(s)."
    if report_url:
        summary += f"\n\n[View full report]({report_url})"
    return CheckRun(
        name="CodeTrials",
        status=status,
        conclusion=conclusion,
        title=title,
        summary=summary,
    )
