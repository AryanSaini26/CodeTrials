"""GitHub-native release assurance artifacts.

Renders a public-safe PR comment, a check-run payload, and a deployment-check payload from the
gate result, release plan, and monitor pack. All output carries only categories, decisions,
reason codes, and strategy — never source, paths, logs, or production identifiers.
"""

from __future__ import annotations

from typing import cast

_COMMENT_MARKER = "<!-- codetrials-release-assurance-comment:v1 -->"

_DECISION_TITLE: dict[str, str] = {
    "release_allowed": "RELEASE ALLOWED",
    "release_allowed_with_monitoring": "RELEASE ALLOWED WITH MONITORING",
    "release_requires_approval": "RELEASE REQUIRES APPROVAL",
    "release_hold": "RELEASE HELD",
    "release_blocked": "RELEASE BLOCKED",
}

_CHECK_CONCLUSION: dict[str, str] = {
    "release_allowed": "success",
    "release_allowed_with_monitoring": "success",
    "release_requires_approval": "action_required",
    "release_hold": "action_required",
    "release_blocked": "failure",
}


def _strlist(value: object) -> list[str]:
    return [str(v) for v in cast("list[object]", value)] if isinstance(value, list) else []


def _why(decision: str, reason_codes: list[str]) -> str:
    if "PAYMENT_ROUTE_CHANGED" in reason_codes:
        return "This AI-generated change affects payment logic and requires canary monitoring."
    if "AUTH_ROUTE_CHANGED" in reason_codes:
        return "This AI-generated change affects authentication and requires approval."
    if "MISSING_ACV_EVIDENCE" in reason_codes:
        return "Required Agent Change Verification evidence is missing."
    if decision == "release_allowed":
        return "All required evidence is present and the change is low blast radius."
    return "This change requires the controls listed below before release."


def render_comment(
    gate_result: dict[str, object], plan: dict[str, object], monitors: list[str]
) -> str:
    decision = str(gate_result.get("decision", "release_blocked"))
    reason_codes = _strlist(gate_result.get("reason_codes"))
    actions = _strlist(gate_result.get("required_actions"))
    strategy = str(plan.get("strategy", "standard"))
    title = _DECISION_TITLE.get(decision, decision.upper())

    controls = actions or ["ACV package verified", "validation proof verified",
                           "kernel proof verified"]
    monitor_line = ", ".join(monitors) if monitors else "error rate, latency"
    lines = [
        _COMMENT_MARKER,
        "",
        "## CodeTrials Release Assurance",
        "",
        f"**Decision:** {title}",
        "",
        f"**Why:** {_why(decision, reason_codes)}",
        "",
        "**Required controls**",
    ]
    lines += [f"- {control}" for control in controls]
    lines += [
        "",
        "**Release strategy**",
        f"- Strategy: {strategy}",
        f"- Required monitor categories: {monitor_line}",
        "- Rollback trigger: error or security regression spike",
        "",
        "**Verification**",
        "Run:",
        "",
        "```bash",
        "codetrials release-assurance attest-verify release-attestation.json",
        "```",
        "",
    ]
    return "\n".join(lines)


def render_check(gate_result: dict[str, object]) -> dict[str, object]:
    decision = str(gate_result.get("decision", "release_blocked"))
    reason_codes = _strlist(gate_result.get("reason_codes"))
    conclusion = _CHECK_CONCLUSION.get(decision, "failure")
    return {
        "name": "CodeTrials Release Assurance",
        "head_sha": "",
        "status": "completed",
        "conclusion": conclusion,
        "output": {
            "title": _DECISION_TITLE.get(decision, decision.upper()),
            "summary": f"Release decision: {decision}",
            "reason_codes": reason_codes,
        },
    }


def render_deployment_check(
    gate_result: dict[str, object], plan: dict[str, object]
) -> dict[str, object]:
    decision = str(gate_result.get("decision", "release_blocked"))
    allowed = decision in ("release_allowed", "release_allowed_with_monitoring")
    return {
        "deployment_allowed": allowed,
        "decision": decision,
        "strategy": str(plan.get("strategy", "standard")),
        "required_monitors": _strlist(plan.get("required_monitors")),
        "rollback_required": bool(plan.get("rollback_required")),
    }
