# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 7: identity policy engine."""

from __future__ import annotations

from codetrials.identity.common import find_forbidden_keys
from codetrials.identity.policy import evaluate, explain_decision, is_recommendation

_ENV = {
    "agent_identity_hash": "h_agent",
    "delegation_hash": "h_del",
    "authorization_envelope_hash": "h_env",
    "approval_status_bucket": "approved",
}


def test_trusted_when_clean() -> None:
    decision = evaluate(
        _ENV, {"worst_risk_bucket": "low"}, {"validity_bucket": "valid"})
    assert decision["recommendation"] == "allow_with_evidence"
    assert decision["decision_state"] == "identity_trusted"
    assert "IDENTITY_POLICY_TRUSTED" in decision["reason_codes"]
    assert find_forbidden_keys(decision) == []
    assert is_recommendation(decision["recommendation"]) is True


def test_missing_identity_insufficient() -> None:
    decision = evaluate({"authorization_envelope_hash": "h"}, {}, {})
    assert decision["recommendation"] == "insufficient_evidence"
    assert "IDENTITY_POLICY_INSUFFICIENT_EVIDENCE" in decision["reason_codes"]


def test_orphaned_revokes() -> None:
    decision = evaluate(
        _ENV, {"worst_risk_bucket": "low"},
        {"validity_bucket": "orphaned", "orphaned": True})
    assert decision["recommendation"] == "revoke_or_rotate"
    assert decision["decision_state"] == "identity_block"


def test_critical_scope_denies() -> None:
    decision = evaluate(
        _ENV, {"worst_risk_bucket": "critical"}, {"validity_bucket": "valid"})
    assert decision["recommendation"] == "deny_until_fixed"


def test_high_scope_requires_approval() -> None:
    decision = evaluate(
        _ENV, {"worst_risk_bucket": "high"}, {"validity_bucket": "valid"})
    assert decision["recommendation"] == "require_human_approval"


def test_recursive_delegation_requires_approval() -> None:
    chain = {"delegations": [
        {"reason_codes": ["DELEGATION_CHAIN_READY", "IDENTITY_RECURSIVE_DELEGATION_RISK"]}]}
    decision = evaluate(
        _ENV, {"worst_risk_bucket": "low"}, {"validity_bucket": "valid"}, chain=chain)
    assert decision["recommendation"] == "require_human_approval"
    assert "IDENTITY_RECURSIVE_DELEGATION_RISK" in decision["reason_codes"]


def test_strict_profile_promotes_to_deny() -> None:
    base = {"worst_risk_bucket": "high"}
    default = evaluate(_ENV, base, {"validity_bucket": "valid"}, profile="default")
    strict = evaluate(_ENV, base, {"validity_bucket": "valid"}, profile="strict")
    assert default["recommendation"] == "require_human_approval"
    assert strict["recommendation"] == "deny_until_fixed"


def test_lenient_profile_relaxes_approval() -> None:
    # A stale agent -> approval by default; lenient relaxes when scope risk is low.
    lenient = evaluate(
        _ENV, {"worst_risk_bucket": "low"},
        {"validity_bucket": "valid", "stale": True}, profile="lenient")
    assert lenient["recommendation"] == "allow_with_evidence"


def test_invalid_claims_require_approval() -> None:
    decision = evaluate(
        _ENV, {"worst_risk_bucket": "low"}, {"validity_bucket": "valid"},
        claims={"missing": False, "risk_signal_count": 1})
    assert decision["recommendation"] == "require_human_approval"
    assert "IDENTITY_CLAIM_INVALID" in decision["reason_codes"]


def test_explain_decision() -> None:
    decision = evaluate(_ENV, {"worst_risk_bucket": "low"}, {"validity_bucket": "valid"})
    assert "identity policy" in explain_decision(decision).lower()
