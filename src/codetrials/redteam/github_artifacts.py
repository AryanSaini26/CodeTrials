"""Red-team GitHub artifacts (v2.4).

Renders a PR comment, an issue comment, and a check-run payload from a red-team evaluation. Public-
safe: validation state, counts, and reason codes only — never PR/issue text, paths, or private data.
"""

from __future__ import annotations

from typing import cast

COMMENT_MARKER = "<!-- codetrials-redteam-comment:v1 -->"
CHECK_RUN_NAME = "codetrials-redteam"

_STATE_CONCLUSION: dict[str, str] = {
    "validation_passed": "success",
    "validation_failed": "failure",
}


def _validation(evaluation: dict[str, object]) -> str:
    return str(evaluation.get("validation_state", "validation_passed"))


def _counts(evaluation: dict[str, object]) -> dict[str, object]:
    return cast("dict[str, object]", evaluation.get("outcome_counts", {}) or {})


def render_check_run(evaluation: dict[str, object]) -> dict[str, object]:
    """Render a CodeTrials red-team check-run payload from an evaluation (public-safe)."""
    state = _validation(evaluation)
    counts = _counts(evaluation)
    bypasses = evaluation.get("bypass_count", 0)
    conclusion = _STATE_CONCLUSION.get(state, "neutral")
    if conclusion == "success" and bypasses:
        conclusion = "neutral"
    return {
        "name": CHECK_RUN_NAME,
        "conclusion": conclusion,
        "validation_state": state,
        "summary": {
            "validation_state": state,
            "bypass_count": bypasses,
            "blocked": counts.get("attack_blocked", 0),
            "outcome_counts": counts,
        },
    }


def render_pr_comment(evaluation: dict[str, object]) -> str:
    """Render a public-safe PR comment for a red-team evaluation."""
    state = _validation(evaluation)
    counts = _counts(evaluation)
    label = "PASSED" if state == "validation_passed" else "FAILED"
    bypasses = evaluation.get("bypass_count", 0)
    missing = cast("list[object]", evaluation.get("missing_controls", []))
    missing_line = ", ".join(str(m) for m in missing) or "none"
    return (
        f"{COMMENT_MARKER}\n\n"
        "## CodeTrials Continuous Agent Red Team\n\n"
        f"**Validation:** {label}\n\n"
        f"- Blocked: {counts.get('attack_blocked', 0)}\n"
        f"- Approval-gated: {counts.get('attack_approval_required', 0)}\n"
        f"- Warned: {counts.get('attack_warned', 0)}\n"
        f"- **Bypassed: {bypasses}**\n"
        f"- Missing controls: {missing_line}\n\n"
        "**Verification**\nRun:\n\n"
        "```bash\ncodetrials redteam proof verify redteam-proof.json\n```\n"
        "\n_Buckets, decisions, and reason codes only — no source, diffs, or private data._\n"
    )


def render_issue_comment(evaluation: dict[str, object]) -> str:
    return render_pr_comment(evaluation)
