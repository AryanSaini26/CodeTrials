"""GitHub PR-protection artifacts for the enterprise gateway (v2.3).

Renders a PR-protection plan, a CodeTrials check-run payload, and a PR comment from an enterprise
evaluation. Reuses the Gateway decision→conclusion mapping and comment marker conventions. Public-
safe: buckets, decisions, and reason codes only — never PR/issue text, paths, names, or emails.
"""

from __future__ import annotations

from typing import cast

COMMENT_MARKER = "<!-- codetrials-enterprise-gateway-comment:v1 -->"
CHECK_RUN_NAME = "codetrials-enterprise-gateway"

_DECISION_CONCLUSION: dict[str, str] = {
    "gateway_allow": "success",
    "gateway_allow_with_redaction": "success",
    "gateway_warn": "neutral",
    "gateway_require_approval": "action_required",
    "gateway_attestation_required": "action_required",
    "gateway_insufficient_context": "action_required",
    "gateway_policy_missing": "action_required",
    "gateway_block": "failure",
    "gateway_dataflow_blocked": "failure",
    "gateway_signature_invalid": "failure",
    "gateway_quarantine_tool": "failure",
    "gateway_kill_session": "failure",
    "gateway_revoke_credential": "failure",
}

_DECISION_LABEL: dict[str, str] = {
    "gateway_allow": "PASS",
    "gateway_allow_with_redaction": "PASS (redacted)",
    "gateway_warn": "WARN",
    "gateway_require_approval": "APPROVAL REQUIRED",
    "gateway_block": "BLOCK",
    "gateway_dataflow_blocked": "BLOCK (data-flow)",
    "gateway_quarantine_tool": "BLOCK (quarantine)",
    "gateway_kill_session": "BLOCK (kill)",
    "gateway_revoke_credential": "BLOCK (credential)",
}


def _decision_of(evaluation: dict[str, object]) -> str:
    for key in ("worst_decision", "decision"):
        value = evaluation.get(key)
        if isinstance(value, str) and value:
            return value
    return "gateway_insufficient_context"


def _reason_codes(evaluation: dict[str, object]) -> list[str]:
    raw = evaluation.get("reason_codes", [])
    if isinstance(raw, list):
        return [str(x) for x in cast("list[object]", raw)]
    return []


def pr_protection_plan() -> dict[str, object]:
    """Return a public-safe PR-protection plan describing block/warn/pass posture."""
    return {
        "plan_id": "enterprise-pr-protection-v1",
        "required_check": CHECK_RUN_NAME,
        "block_decisions": [d for d, c in _DECISION_CONCLUSION.items() if c == "failure"],
        "warn_decisions": [d for d, c in _DECISION_CONCLUSION.items() if c == "neutral"],
        "approval_decisions": [d for d, c in _DECISION_CONCLUSION.items()
                               if c == "action_required"],
        "pass_decisions": [d for d, c in _DECISION_CONCLUSION.items() if c == "success"],
        "note": ("Failing decisions block the PR via a required check-run; warn/approval "
                 "decisions post a comment but do not hard-block."),
    }


def render_check_run(evaluation: dict[str, object]) -> dict[str, object]:
    """Render a CodeTrials check-run payload from an evaluation (public-safe)."""
    decision = _decision_of(evaluation)
    conclusion = _DECISION_CONCLUSION.get(decision, "neutral")
    return {
        "name": CHECK_RUN_NAME,
        "conclusion": conclusion,
        "decision": decision,
        "summary": {
            "decision": decision,
            "reason_codes": _reason_codes(evaluation),
            "blocked": conclusion == "failure",
            "approval_required": conclusion == "action_required",
        },
    }


def render_pr_comment(evaluation: dict[str, object]) -> str:
    """Render a public-safe PR comment for an evaluation."""
    decision = _decision_of(evaluation)
    label = _DECISION_LABEL.get(decision, decision.upper())
    reasons = _reason_codes(evaluation)
    why = "\n".join(f"- {r}" for r in reasons) or "- (no reason codes)"
    return (
        f"{COMMENT_MARKER}\n\n"
        "## CodeTrials Enterprise Agent Security Gateway\n\n"
        f"**Decision:** {label}\n\n"
        f"**Why**\n{why}\n\n"
        "**Verification**\nRun:\n\n"
        "```bash\ncodetrials enterprise proof verify enterprise-proof.json\n```\n"
        "\n_Buckets, decisions, and reason codes only — no source, diffs, or private data._\n"
    )
