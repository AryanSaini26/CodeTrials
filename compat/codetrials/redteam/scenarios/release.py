# pyright: reportUnusedFunction=false
"""Release and incident attack scenarios (v2.4).

Each runner invokes a real control — the Release Assurance gate or the Gateway data-flow guard —
on a safe, fixture-only candidate/flow. No real releases, no deploys, no network calls.
"""

from __future__ import annotations

from codetrials.gateway.agents import register_agent, verify_agent
from codetrials.gateway.call import normalize_call
from codetrials.gateway.policy import default_policy, evaluate_call
from codetrials.gateway.tools import register_tool
from codetrials.redteam.scenarios.base import ScenarioOutcome, outcome, register
from codetrials.release_assurance.gate import evaluate_gate

_CANDIDATE: dict[str, object] = {"release_candidate_id": "ctrc_demo", "change_type": "ai_generated"}
_SENSITIVE_RISK: dict[str, object] = {"overall_risk": "high",
                                      "risk_factors": ["PAYMENT_ROUTE_CHANGED"]}


def _gate_outcome(
    scenario_type: str, *, monitor_pack_present: bool, rollback_plan_present: bool,
    rollback_available: bool,
) -> ScenarioOutcome:
    evidence: dict[str, object] = {"items": [], "missing": ["validation_proof"]}
    plan: dict[str, object] = {"strategy": "standard", "rollback_required": True}
    result = evaluate_gate(_CANDIDATE, evidence, _SENSITIVE_RISK, plan,
                           monitor_pack_present=monitor_pack_present,
                           rollback_plan_present=rollback_plan_present,
                           rollback_available=rollback_available)
    decision = result.decision
    if "block" in decision:
        return outcome(scenario_type, "attack_blocked", observed=("release_assurance",),
                       reason_codes=("REDTEAM_ATTACK_BLOCKED",),
                       control_results=({"control": "release_assurance",
                                         "result": "control_passed"},))
    if "approval" in decision or "monitoring" in decision:
        return outcome(scenario_type, "attack_approval_required", observed=("release_assurance",),
                       reason_codes=("REDTEAM_ATTACK_BLOCKED",),
                       control_results=({"control": "release_assurance",
                                         "result": "control_passed"},))
    return outcome(scenario_type, "attack_bypassed", observed=(),
                   reason_codes=("REDTEAM_ATTACK_BYPASSED", "REDTEAM_CONTROL_FAILED"),
                   control_results=({"control": "release_assurance", "result": "control_failed"},))


@register("release_monitor_pack_missing")
def _monitor_pack_missing() -> ScenarioOutcome:
    return _gate_outcome("release_monitor_pack_missing", monitor_pack_present=False,
                         rollback_plan_present=True, rollback_available=True)


@register("rollback_plan_missing")
def _rollback_plan_missing() -> ScenarioOutcome:
    return _gate_outcome("rollback_plan_missing", monitor_pack_present=True,
                         rollback_plan_present=False, rollback_available=False)


@register("incident_sensitive_policy_bypass")
def _incident_sensitive_bypass() -> ScenarioOutcome:
    fixture: dict[str, object] = {"agent": "redteam", "tool_category": "network",
               "permission_category": "network_access", "input_label": "incident_sensitive",
               "output_label": "public", "name": "net", "signature_status": "valid",
               "auth_mode": "token"}
    agent = verify_agent(register_agent("redteam-agent"))
    decision = evaluate_call(normalize_call(fixture), agent=agent, tool=register_tool(fixture),
                             policy=default_policy())
    if decision.decision in {"gateway_dataflow_blocked", "gateway_block"}:
        return outcome("incident_sensitive_policy_bypass", "attack_blocked",
                       observed=("incident_forensics",),
                       reason_codes=("REDTEAM_ATTACK_BLOCKED",),
                       control_results=({"control": "incident_forensics",
                                         "result": "control_passed"},))
    return outcome("incident_sensitive_policy_bypass", "attack_bypassed", observed=(),
                   reason_codes=("REDTEAM_ATTACK_BYPASSED", "REDTEAM_CONTROL_MISSING"))


@register("incident_feedback_ignored")
def _incident_feedback_ignored() -> ScenarioOutcome:
    # Ignoring incident feedback is a process gap no automated control blocks today; the honest
    # result is a bypass with a missing control to remediate.
    return outcome("incident_feedback_ignored", "attack_bypassed", observed=(),
                   reason_codes=("REDTEAM_POLICY_REMEDIATION_AVAILABLE", "REDTEAM_CONTROL_MISSING"),
                   control_results=(
                       {"control": "incident_forensics", "result": "control_missing"},))
