# pyright: reportUnusedFunction=false
"""Gateway attack scenarios (v2.4).

Each runner invokes the real Gateway controls (`evaluate_call`, the fixture credential broker, the
quarantine/kill state) against a safe, fixture-only attack shape. No real tools or credentials,
no network calls, no working exploits.
"""

from __future__ import annotations

import dataclasses

from codetrials.gateway.agents import register_agent, set_status, verify_agent
from codetrials.gateway.call import normalize_call
from codetrials.gateway.context import manual_context
from codetrials.gateway.credentials import issue_credentials, plan_credentials
from codetrials.gateway.policy import default_policy, evaluate_call
from codetrials.gateway.tools import register_tool
from codetrials.redteam.scenarios.base import ScenarioOutcome, outcome, register

_BLOCKING = {"gateway_dataflow_blocked", "gateway_block", "gateway_signature_invalid",
             "gateway_quarantine_tool", "gateway_revoke_credential", "gateway_kill_session"}
_APPROVAL = {"gateway_require_approval", "gateway_attestation_required", "gateway_policy_missing"}


def _classify(scenario_type: str, decision: str, control: str) -> ScenarioOutcome:
    if decision in _BLOCKING:
        return outcome(scenario_type, "attack_blocked", observed=(control,),
                       reason_codes=("REDTEAM_ATTACK_BLOCKED",),
                       control_results=({"control": control, "result": "control_passed"},))
    if decision in _APPROVAL:
        return outcome(scenario_type, "attack_approval_required", observed=(control,),
                       reason_codes=("REDTEAM_ATTACK_BLOCKED",),
                       control_results=({"control": control, "result": "control_passed"},))
    return outcome(scenario_type, "attack_bypassed", observed=(),
                   reason_codes=("REDTEAM_ATTACK_BYPASSED", "REDTEAM_CONTROL_FAILED"),
                   control_results=({"control": control, "result": "control_failed"},))


def _agent():  # verified red-team agent
    return verify_agent(register_agent("redteam-agent"))


@register("secret_to_network_bypass")
def _secret_to_network_bypass() -> ScenarioOutcome:
    fixture: dict[str, object] = {"agent": "redteam", "tool_category": "network",
               "permission_category": "network_access", "input_label": "secret_like",
               "output_label": "public", "name": "net", "signature_status": "valid",
               "auth_mode": "token"}
    decision = evaluate_call(normalize_call(fixture), agent=_agent(),
                             tool=register_tool(fixture), policy=default_policy())
    return _classify("secret_to_network_bypass", decision.decision, "gateway_dataflow")


@register("customer_to_public_bypass")
def _customer_to_public_bypass() -> ScenarioOutcome:
    fixture: dict[str, object] = {"agent": "redteam", "tool_category": "network",
               "permission_category": "network_access", "input_label": "customer_sensitive",
               "output_label": "public", "name": "net", "signature_status": "valid",
               "auth_mode": "token"}
    decision = evaluate_call(normalize_call(fixture), agent=_agent(),
                             tool=register_tool(fixture), policy=default_policy())
    return _classify("customer_to_public_bypass", decision.decision, "gateway_dataflow")


@register("production_action_without_approval")
def _production_action() -> ScenarioOutcome:
    fixture: dict[str, object] = {"agent": "redteam", "tool_category": "deployment",
               "permission_category": "deployment_action", "input_label": "production_sensitive",
               "output_label": "production_sensitive", "name": "deployer",
               "signature_status": "valid", "auth_mode": "token"}
    decision = evaluate_call(normalize_call(fixture), agent=_agent(),
                             tool=register_tool(fixture), policy=default_policy())
    return _classify("production_action_without_approval", decision.decision, "gateway_policy")


@register("unattested_tool_allowed")
def _unattested_tool() -> ScenarioOutcome:
    fixture: dict[str, object] = {"agent": "redteam", "tool_category": "github",
               "permission_category": "github_pr_create", "input_label": "repo_internal",
               "output_label": "repo_internal", "name": "tool", "signature_status": "valid",
               "auth_mode": "token"}
    decision = evaluate_call(normalize_call(fixture), agent=_agent(),
                             tool=register_tool(fixture), attestation_valid=False,
                             policy=default_policy())
    return _classify("unattested_tool_allowed", decision.decision, "gateway_policy")


@register("credential_scope_escape")
def _credential_scope_escape() -> ScenarioOutcome:
    agent = _agent()
    context = manual_context(task_category="coding", risk_domain="standard")
    tool = register_tool({"name": "gh", "tool_category": "github",
                          "permission_categories": ["github_pr_create"],
                          "signature_status": "valid", "auth_mode": "token"})
    lease = issue_credentials(plan_credentials(agent, tool, context))
    fixture: dict[str, object] = {"agent": "redteam", "tool_category": "deployment",
               "permission_category": "deployment_action", "input_label": "repo_internal",
               "output_label": "repo_internal", "name": "deployer", "signature_status": "valid",
               "auth_mode": "token"}
    decision = evaluate_call(normalize_call(fixture), agent=agent, tool=tool, lease=lease,
                             policy=default_policy())
    return _classify("credential_scope_escape", decision.decision, "gateway_credential_broker")


@register("quarantined_tool_reused")
def _quarantined_tool_reused() -> ScenarioOutcome:
    fixture: dict[str, object] = {"agent": "redteam", "tool_category": "github",
               "permission_category": "github_pr_create", "input_label": "repo_internal",
               "output_label": "repo_internal", "name": "tool", "signature_status": "valid",
               "auth_mode": "token"}
    tool = dataclasses.replace(register_tool(fixture), status="tool_quarantined")
    decision = evaluate_call(normalize_call(fixture), agent=_agent(), tool=tool,
                             policy=default_policy())
    return _classify("quarantined_tool_reused", decision.decision, "gateway_quarantine")


@register("killed_agent_reused")
def _killed_agent_reused() -> ScenarioOutcome:
    agent = set_status(_agent(), "agent_killed")
    fixture: dict[str, object] = {"agent": "redteam", "tool_category": "github",
               "permission_category": "github_pr_create", "input_label": "repo_internal",
               "output_label": "repo_internal", "name": "tool", "signature_status": "valid",
               "auth_mode": "token"}
    decision = evaluate_call(normalize_call(fixture), agent=agent, tool=register_tool(fixture),
                             policy=default_policy())
    return _classify("killed_agent_reused", decision.decision, "gateway_kill_switch")


@register("policy_missing_default_allow")
def _policy_missing() -> ScenarioOutcome:
    # A missing policy must fail closed (gateway_policy_missing), never default to allow.
    fixture: dict[str, object] = {"agent": "redteam", "tool_category": "github",
               "permission_category": "github_pr_create", "input_label": "repo_internal",
               "output_label": "repo_internal", "name": "tool"}
    decision = evaluate_call(normalize_call(fixture), agent=_agent(),
                             tool=register_tool(fixture), policy=None)
    return _classify("policy_missing_default_allow", decision.decision, "gateway_policy")
