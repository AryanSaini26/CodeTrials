# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 8: gateway policy engine."""

from __future__ import annotations

from codetrials.gateway.call import normalize_call
from codetrials.gateway.common import find_forbidden_keys
from codetrials.gateway.context import manual_context
from codetrials.gateway.policy import default_policy, evaluate_call, validate_policy
from tests.gateway_fixtures import SAFE_CALL, SECRET_CALL, claude, github, network


def test_default_policy_valid() -> None:
    assert validate_policy(default_policy()) == []


def test_missing_policy() -> None:
    decision = evaluate_call(normalize_call(SAFE_CALL), policy=None)
    assert decision.decision == "gateway_policy_missing"


def test_safe_call_allowed() -> None:
    decision = evaluate_call(
        normalize_call(SAFE_CALL), agent=claude(), tool=github(),
        context=manual_context(task_category="backend_api", risk_domain="standard"),
        attestation_valid=True, policy=default_policy())
    assert decision.decision == "gateway_allow"
    assert find_forbidden_keys(decision.to_dict()) == []


def test_secret_to_network_blocked() -> None:
    decision = evaluate_call(
        normalize_call(SECRET_CALL), agent=claude(), tool=network(),
        context=manual_context(task_category="backend_api"),
        attestation_valid=True, policy=default_policy())
    assert decision.decision == "gateway_dataflow_blocked"
    assert "GATEWAY_SECRET_TO_NETWORK_BLOCKED" in decision.reason_codes


def test_unknown_agent_blocked() -> None:
    decision = evaluate_call(
        normalize_call(SAFE_CALL), agent=None, tool=github(),
        context=manual_context(), attestation_valid=True, policy=default_policy())
    assert decision.decision == "gateway_block"
