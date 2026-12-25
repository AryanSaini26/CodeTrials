"""AgentOps GitHub-native artifacts.

Renders public-safe PR comments, PR check-run payloads, and issue comments from the AgentOps
decision artifacts. No source, diffs, prompts, logs, or paths are ever emitted — only categories,
decisions, reason codes, and verification instructions.
"""

from __future__ import annotations

from typing import cast

COMMENT_MARKER = "<!-- codetrials-agentops-comment:v1 -->"
ISSUE_COMMENT_MARKER = "<!-- codetrials-agentops-issue-comment:v1 -->"

_ACTION_HEADLINE: dict[str, str] = {
    "continue": "CONTINUE AGENT RUN",
    "warn": "WARN",
    "pause": "PAUSE AGENT RUN",
    "switch_agent": "SWITCH AGENT",
    "require_human": "REQUIRE HUMAN REVIEW",
    "rollback_attempt": "ROLL BACK ATTEMPT",
    "block": "BLOCK AGENT RUN",
}

_CHECK_CONCLUSION: dict[str, str] = {
    "monitor_continue": "success",
    "monitor_warn": "neutral",
    "monitor_pause": "action_required",
    "monitor_switch_agent": "action_required",
    "monitor_require_human": "action_required",
    "monitor_rollback_attempt": "action_required",
    "monitor_block": "failure",
}


def _reasons(monitor: dict[str, object]) -> list[str]:
    return [str(c) for c in cast("list[object]", monitor.get("reason_codes", []))]


def _signals(monitor: dict[str, object]) -> list[str]:
    return [str(s) for s in cast("list[object]", monitor.get("signals", []))]


def render_comment(
    *,
    monitor: dict[str, object],
    intervention: dict[str, object],
    routing: dict[str, object] | None = None,
    shadow: dict[str, object] | None = None,
) -> str:
    action = str(intervention.get("action", "warn"))
    headline = _ACTION_HEADLINE.get(action, action.upper())
    routing = routing or {}
    shadow = shadow or {}
    observed = str(shadow.get("observed_agent", routing.get("preferred_agent", "the agent")))
    fallback = str(routing.get("fallback_agent", shadow.get("recommended_agent", "a fallback")))
    confidence = str(monitor.get("confidence", "unknown")).capitalize()
    signal_lines = "\n".join(f"- {signal}" for signal in _signals(monitor)) or "- (none)"
    return (
        f"{COMMENT_MARKER}\n\n"
        "## CodeTrials AgentOps Decision\n\n"
        f"**Decision:** {headline}\n\n"
        "**Recommended action:** Switch to fallback agent or require human review  \n"
        f"**Observed agent:** {observed}  \n"
        f"**Recommended fallback:** {fallback}  \n"
        f"**Confidence:** {confidence}\n\n"
        "**Why**\n"
        f"{signal_lines}\n\n"
        "**Verification**\n"
        "Run:\n\n"
        "```bash\n"
        "codetrials agentops proof verify agentops-proof.json\n"
        "```\n"
    )


def render_check(
    *,
    monitor: dict[str, object],
    intervention: dict[str, object],
) -> dict[str, object]:
    decision = str(monitor.get("decision", "monitor_warn"))
    conclusion = _CHECK_CONCLUSION.get(decision, "neutral")
    action = str(intervention.get("action", "warn"))
    reasons = _reasons(monitor)
    summary = (
        f"AgentOps recommends '{action}' ({decision}). "
        f"Reason codes: {', '.join(reasons) or 'none'}."
    )
    return {
        "name": "CodeTrials AgentOps",
        "status": "completed",
        "conclusion": conclusion,
        "output": {
            "title": f"AgentOps: {action}",
            "summary": summary,
        },
    }


def render_issue_comment(
    *,
    routing: dict[str, object],
    task_category: str = "unknown",
) -> str:
    decision = str(routing.get("decision", "route_shadow_only"))
    preferred = str(routing.get("preferred_agent", "(none)"))
    fallback = str(routing.get("fallback_agent", "(none)"))
    guardrails = ", ".join(
        str(g) for g in cast("list[object]", routing.get("required_guardrails", []))
    ) or "standard"
    return (
        f"{ISSUE_COMMENT_MARKER}\n\n"
        "## CodeTrials AgentOps Routing\n\n"
        f"**Task category:** {task_category}\n\n"
        f"**Routing decision:** {decision}\n\n"
        f"**Preferred agent:** {preferred}  \n"
        f"**Fallback agent:** {fallback}  \n"
        f"**Guardrails:** {guardrails}\n\n"
        "Routing is based on local benchmark evidence and is not a global ranking.\n"
    )
