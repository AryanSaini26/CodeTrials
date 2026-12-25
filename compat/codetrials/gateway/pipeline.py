"""Gateway pipeline orchestrator.

Runs a full agent→tool access evaluation — agent identity, tool registration, attestation,
permission inference, context, credential plan/lease, call normalization + policy evaluation,
data-flow analysis, approval (when required), quarantine/kill (when triggered), evidence, and a
signed gateway proof. Reused by the report, demo pack, API, and readiness so the flow is defined
once. Every returned artifact is public-safe.
"""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.gateway.agents import AgentIdentity, register_agent, verify_agent
from codetrials.gateway.approvals import ApprovalRequest, create_approval
from codetrials.gateway.attestation import attest_tool, verify_attestation
from codetrials.gateway.call import CallDecision, GatewayCall, normalize_call
from codetrials.gateway.context import GatewayContext, manual_context
from codetrials.gateway.credentials import (
    CredentialLease,
    CredentialPlan,
    issue_credentials,
    plan_credentials,
)
from codetrials.gateway.dataflow import DataflowAnalysis, analyze_dataflow
from codetrials.gateway.enforcement import (
    KillEvent,
    QuarantineEvent,
    kill_session,
    quarantine_tool,
)
from codetrials.gateway.evidence import build_evidence
from codetrials.gateway.incident_link import build_incident_feedback
from codetrials.gateway.permissions import infer_permissions
from codetrials.gateway.policy import default_policy, evaluate_call
from codetrials.gateway.proof import GatewayProof, build_gateway_proof
from codetrials.gateway.tools import GatewayTool, register_tool


@dataclass(frozen=True, slots=True)
class GatewayArtifacts:
    agent: dict[str, object]
    tool: dict[str, object]
    attestation: dict[str, object]
    attestation_verification: dict[str, object]
    permissions: dict[str, object]
    context: dict[str, object]
    credential_plan: dict[str, object]
    credential_lease: dict[str, object]
    call: dict[str, object]
    call_decision: dict[str, object]
    dataflow: dict[str, object]
    approval: dict[str, object]
    quarantine: dict[str, object]
    kill_event: dict[str, object]
    incident_feedback: dict[str, object]
    policy: dict[str, object]
    evidence: dict[str, object]
    decision: str

    def as_map(self) -> dict[str, dict[str, object]]:
        return {
            "agents.json": self.agent,
            "tools.json": self.tool,
            "attestations.json": self.attestation,
            "permissions.json": self.permissions,
            "gateway-context.json": self.context,
            "credential-plan.json": self.credential_plan,
            "credential-lease.json": self.credential_lease,
            "call-decision.json": self.call_decision,
            "dataflow.json": self.dataflow,
            "approval-request.json": self.approval,
            "quarantine.json": self.quarantine,
            "kill-event.json": self.kill_event,
            "gateway-evidence.json": self.evidence,
        }


def run_gateway_pipeline(
    *,
    agent_name: str = "claude-code",
    tool_fixture: dict[str, object] | None = None,
    call_fixture: dict[str, object],
    agent: AgentIdentity | None = None,
    tool: GatewayTool | None = None,
    context: GatewayContext | None = None,
    trace: dict[str, object] | None = None,
    policy: dict[str, object] | None = None,
    quarantine_on_block: bool = False,
    kill_on_block: bool = False,
    kill_session_id: str = "session_risky_001",
) -> GatewayArtifacts:
    policy = policy or default_policy()
    if agent is None:
        agent = verify_agent(register_agent(agent_name))
    if tool is None:
        tool = register_tool(tool_fixture or {})
    attestation = attest_tool(tool)
    attestation_verdict = verify_attestation(attestation)
    permissions = infer_permissions(tool)
    ctx: GatewayContext = context or manual_context(
        task_category="backend_api", risk_domain="standard", agent_trust_level=agent.trust_level)

    plan: CredentialPlan = plan_credentials(agent, tool, ctx)
    lease: CredentialLease | None = None
    if plan.decision != "credential_denied":
        lease = issue_credentials(plan)

    call: GatewayCall = normalize_call(call_fixture)
    decision: CallDecision = evaluate_call(
        call, agent=agent, tool=tool, context=ctx, lease=lease,
        attestation_valid=bool(attestation_verdict.get("verified")), policy=policy)

    dataflow: DataflowAnalysis | None = analyze_dataflow(trace) if trace is not None else None

    approval: ApprovalRequest | None = None
    if decision.decision == "gateway_require_approval":
        approval = create_approval(decision, agent_ref=agent.agent_id, tool_ref=tool.tool_id)

    blocked = decision.decision in {
        "gateway_block", "gateway_dataflow_blocked", "gateway_revoke_credential",
        "gateway_signature_invalid"}
    quarantine: QuarantineEvent | None = None
    if quarantine_on_block and blocked:
        quarantine = quarantine_tool(
            tool.tool_id, reason="suspicious-network-exfiltration", confirm=True)
    kill: KillEvent | None = None
    if kill_on_block and blocked:
        kill = kill_session(kill_session_id, reason="policy-violation", confirm=True)

    incident = build_incident_feedback(
        call_decision=decision.to_dict(),
        dataflow=dataflow.to_dict() if dataflow else None,
        quarantine=quarantine.to_dict() if quarantine else None,
        kill_event=kill.to_dict() if kill else None)

    artifact_map: dict[str, object | None] = {
        "agent": agent.to_dict(), "tool": tool.to_dict(),
        "attestation": attestation.to_dict(),
        "permission_verification": permissions.to_dict(), "policy": policy,
        "context": ctx.to_dict(), "credential_plan": plan.to_dict(),
        "credential_lease": lease.to_dict() if lease else None,
        "call_decision": decision.to_dict(),
        "dataflow": dataflow.to_dict() if dataflow else None,
        "approval": approval.to_dict() if approval else None,
        "quarantine": quarantine.to_dict() if quarantine else None,
        "kill_event": kill.to_dict() if kill else None,
        "incident_feedback": incident.to_dict(),
    }
    evidence = build_evidence(artifact_map)

    return GatewayArtifacts(
        agent=agent.to_dict(), tool=tool.to_dict(), attestation=attestation.to_dict(),
        attestation_verification=attestation_verdict, permissions=permissions.to_dict(),
        context=ctx.to_dict(), credential_plan=plan.to_dict(),
        credential_lease=lease.to_dict() if lease else {},
        call=call.to_dict(), call_decision=decision.to_dict(),
        dataflow=dataflow.to_dict() if dataflow else {},
        approval=approval.to_dict() if approval else {},
        quarantine=quarantine.to_dict() if quarantine else {},
        kill_event=kill.to_dict() if kill else {},
        incident_feedback=incident.to_dict(), policy=policy,
        evidence=evidence.to_dict(), decision=decision.decision)


def build_proof(artifacts: GatewayArtifacts) -> GatewayProof:
    from typing import cast

    reason_codes = tuple(str(c) for c in cast(
        "list[object]", artifacts.call_decision.get("reason_codes", [])))
    return build_gateway_proof(
        agent=artifacts.agent, tool=artifacts.tool, attestation=artifacts.attestation,
        permission=artifacts.permissions, policy=artifacts.policy, context=artifacts.context,
        credential_plan=artifacts.credential_plan,
        credential_lease=artifacts.credential_lease or None,
        call_decision=artifacts.call_decision, dataflow=artifacts.dataflow or None,
        approval=artifacts.approval or None, quarantine=artifacts.quarantine or None,
        kill_event=artifacts.kill_event or None, evidence_bundle=artifacts.evidence,
        decision=artifacts.decision, reason_codes=reason_codes)
