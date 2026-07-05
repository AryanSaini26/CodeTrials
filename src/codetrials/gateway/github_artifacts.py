"""GitHub and issue artifacts for the Gateway (Phase 23).

Renders public-safe PR body, PR comment, issue comment, and check payload from gateway artifacts.
Buckets, categories, decisions, and reason codes only.
"""

from __future__ import annotations

from typing import cast

from codetrials.gateway.pipeline import GatewayArtifacts
from codetrials.gateway.proof import GatewayProof, verify_gateway_proof

COMMENT_MARKER = "<!-- codetrials-agent-access-gateway-comment:v1 -->"

_DECISION_LABEL: dict[str, str] = {
    "gateway_allow": "ALLOWED",
    "gateway_allow_with_redaction": "ALLOWED WITH REDACTION",
    "gateway_warn": "WARNED",
    "gateway_require_approval": "APPROVAL REQUIRED",
    "gateway_block": "BLOCKED TOOL CALL",
    "gateway_dataflow_blocked": "BLOCKED TOOL CALL",
    "gateway_signature_invalid": "BLOCKED (SIGNATURE INVALID)",
    "gateway_quarantine_tool": "TOOL QUARANTINED",
    "gateway_kill_session": "SESSION KILLED",
    "gateway_revoke_credential": "CREDENTIAL REVOKED",
}


def _actions(artifacts: GatewayArtifacts) -> list[str]:
    actions: list[str] = []
    if artifacts.decision in {"gateway_block", "gateway_dataflow_blocked"}:
        actions.append("Tool call blocked.")
    if artifacts.credential_lease and artifacts.decision in {
            "gateway_revoke_credential", "gateway_dataflow_blocked", "gateway_kill_session"}:
        actions.append("Credential lease revoked.")
    if artifacts.quarantine:
        actions.append("Tool quarantined.")
    if artifacts.kill_event:
        actions.append("Session killed.")
    actions.append("Gateway proof generated.")
    return actions


def render_pr_comment(
    artifacts: GatewayArtifacts, proof: GatewayProof | None = None
) -> str:
    label = _DECISION_LABEL.get(artifacts.decision, artifacts.decision.upper())
    reasons = tuple(str(c) for c in cast(
        "list[object]", artifacts.call_decision.get("reason_codes", [])))
    why = "\n".join(f"- {r}" for r in reasons) or "- (no reason codes)"
    actions = "\n".join(f"- {a}" for a in _actions(artifacts))
    return (
        f"{COMMENT_MARKER}\n\n"
        "## CodeTrials Agent Access Gateway\n\n"
        f"**Decision:** {label}\n\n"
        f"**Agent trust:** {artifacts.agent.get('trust_level')}  \n"
        f"**Tool category:** {artifacts.tool.get('tool_category')}  \n"
        f"**Permission:** {artifacts.call_decision.get('permission_category')}  \n"
        f"**Input label:** {artifacts.call_decision.get('input_label')}\n\n"
        f"**Why**\n{why}\n\n"
        f"**Action taken**\n{actions}\n\n"
        "**Verification**\nRun:\n\n"
        "```bash\ncodetrials gateway proof verify gateway-proof.json\n```\n"
    )


def render_issue_comment(
    artifacts: GatewayArtifacts, proof: GatewayProof | None = None
) -> str:
    return render_pr_comment(artifacts, proof)


def render_pr_body(artifacts: GatewayArtifacts, proof: GatewayProof | None = None) -> str:
    return (
        "## CodeTrials Agent Access Gateway\n\n"
        f"Decision: **{_DECISION_LABEL.get(artifacts.decision, 'PENDING')}**\n\n"
        f"- Tool category: {artifacts.tool.get('tool_category')}\n"
        f"- Permission: {artifacts.call_decision.get('permission_category')}\n"
        f"- Data label: {artifacts.call_decision.get('input_label')}\n\n"
        "Verify with `codetrials gateway proof verify`.\n"
    )


def render_check(
    artifacts: GatewayArtifacts, proof: GatewayProof | None = None
) -> dict[str, object]:
    conclusion = {
        "gateway_allow": "success",
        "gateway_allow_with_redaction": "success",
        "gateway_warn": "neutral",
        "gateway_require_approval": "action_required",
        "gateway_block": "failure",
        "gateway_dataflow_blocked": "failure",
        "gateway_signature_invalid": "failure",
        "gateway_quarantine_tool": "failure",
        "gateway_kill_session": "failure",
        "gateway_revoke_credential": "failure",
    }.get(artifacts.decision, "neutral")
    return {
        "name": "codetrials-agent-access-gateway",
        "conclusion": conclusion,
        "decision": artifacts.decision,
        "summary": {
            "agent_trust": artifacts.agent.get("trust_level"),
            "tool_category": artifacts.tool.get("tool_category"),
            "permission_category": artifacts.call_decision.get("permission_category"),
            "input_label": artifacts.call_decision.get("input_label"),
            "dataflow_decision": artifacts.dataflow.get("decision", "n/a"),
            "quarantine": bool(artifacts.quarantine),
            "kill_event": bool(artifacts.kill_event),
            "proof": "n/a" if proof is None else (
                "valid" if verify_gateway_proof(proof) else "invalid"),
        },
    }
