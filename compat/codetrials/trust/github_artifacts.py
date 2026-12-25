"""Trust GitHub-native artifacts (Phase 24).

Renders PR comments, issue comments, and check-run JSON from the trust score/gaps. Pass/warn/fail
states are represented. Public-safe: categories, buckets, and reason codes only.
"""

from __future__ import annotations

from typing import cast

COMMENT_MARKER = "<!-- codetrials-trust -->"

# Trust score bucket -> (check conclusion, state label).
_STATE: dict[str, tuple[str, str]] = {
    "high": ("success", "pass"),
    "medium": ("neutral", "warn"),
    "low": ("failure", "fail"),
    "unknown": ("neutral", "warn"),
}


def _summary(score: dict[str, object], gaps: dict[str, object]) -> tuple[str, str, int]:
    bucket = str(score.get("overall_bucket", "unknown"))
    conclusion, state = _STATE.get(bucket, ("neutral", "warn"))
    gap_count = int(cast("int", gaps.get("gap_count", 0)))
    return conclusion, state, gap_count


def render_pr_comment(score: dict[str, object], gaps: dict[str, object]) -> str:
    _, state, gap_count = _summary(score, gaps)
    return (
        f"{COMMENT_MARKER}\n"
        "## CodeTrials Agent Trust Center\n\n"
        f"**Status:** {state.upper()} · trust posture {score.get('overall_bucket')} "
        f"(confidence {score.get('confidence')}) · {gap_count} governance gap(s)\n\n"
        "_Public-safe governance summary. Not a certification or compliance claim._\n")


def render_issue_comment(score: dict[str, object], gaps: dict[str, object]) -> str:
    _, state, gap_count = _summary(score, gaps)
    return (
        f"{COMMENT_MARKER}\n"
        f"CodeTrials Trust Center: **{state.upper()}** — trust posture "
        f"{score.get('overall_bucket')}, {gap_count} gap(s).\n")


def render_check_run(score: dict[str, object], gaps: dict[str, object]) -> dict[str, object]:
    conclusion, state, gap_count = _summary(score, gaps)
    return {
        "name": "CodeTrials Trust Center",
        "status": "completed",
        "conclusion": conclusion,
        "state": state,
        "output": {
            "title": f"Trust: {state} ({score.get('overall_bucket')})",
            "summary": (
                f"Trust posture {score.get('overall_bucket')}; {gap_count} governance gap(s). "
                "Public-safe; not a certification."),
        },
    }
