# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 6: access review + revocation (dry-run, confirm-gated)."""

from __future__ import annotations

from codetrials.identity.access_review import (
    explain_review,
    generate_review,
    summarize_reviews,
)
from codetrials.identity.common import find_forbidden_keys
from codetrials.identity.revocation import apply_plan, build_plan, explain_plan

_ENV = {"agent_identity_hash": "h_agent", "authorization_envelope_hash": "h_env"}


def _review(scope_risk: str, validity: dict[str, object]) -> dict[str, object]:
    return generate_review(
        _ENV, {"worst_risk_bucket": scope_risk, "findings": []}, validity)


def test_healthy_review_allows() -> None:
    review = _review("low", {"validity_bucket": "valid"})
    assert review["recommendation"] == "allow_with_evidence"
    assert review["decision_state"] == "identity_trusted"
    assert review["dry_run"] is True
    assert find_forbidden_keys(review) == []


def test_orphaned_review_revokes() -> None:
    review = _review("low", {"validity_bucket": "orphaned", "orphaned": True})
    assert review["recommendation"] == "revoke_or_rotate"
    assert "IDENTITY_AGENT_ORPHANED" in review["reason_codes"]


def test_critical_scope_denies() -> None:
    review = _review("critical", {"validity_bucket": "valid"})
    assert review["recommendation"] == "deny_until_fixed"
    assert review["decision_state"] == "identity_block"


def test_missing_claims_insufficient() -> None:
    review = generate_review(
        _ENV, {"worst_risk_bucket": "low", "findings": []},
        {"validity_bucket": "valid"}, claims={"missing": True})
    assert review["recommendation"] == "insufficient_evidence"


def test_summarize_reviews() -> None:
    reviews = [
        _review("low", {"validity_bucket": "valid"}),
        _review("critical", {"validity_bucket": "valid"}),
        _review("low", {"validity_bucket": "orphaned", "orphaned": True}),
    ]
    summary = summarize_reviews(reviews)
    assert summary["review_count"] == 3
    assert summary["by_recommendation"]["deny_until_fixed"] == 1
    assert summary["worst_overall_risk_bucket"] in ("critical", "high", "medium")


def test_revocation_plan_is_dry_run() -> None:
    review = _review("critical", {"validity_bucket": "valid"})
    scope = {"findings": [{"category": "overbroad_credential_scope", "risk_bucket": "critical"}]}
    plan = build_plan(review, scope)
    assert plan["dry_run"] is True
    assert plan["executed"] is False
    assert plan["confirm_required"] is True
    assert plan["allow_live_revocation"] is False
    assert "rotate_credential" in plan["actions"]
    assert find_forbidden_keys(plan) == []


def test_apply_plan_never_executes_live() -> None:
    plan = build_plan(_review("critical", {"validity_bucket": "valid"}))
    # Default: refuses.
    assert apply_plan(plan)["executed"] is False
    # Even confirmed + allow_live records intent only, never a live call.
    result = apply_plan(plan, confirmed=True, allow_live=True)
    assert result["executed"] is False
    assert result["dry_run"] is True
    assert result.get("recorded_intent") is True


def test_allow_review_yields_no_actions() -> None:
    plan = build_plan(_review("low", {"validity_bucket": "valid"}))
    assert plan["action_count"] == 0


def test_explains() -> None:
    review = _review("low", {"validity_bucket": "valid"})
    assert "never grants or revokes" in explain_review(review).lower()
    assert "never executed live" in explain_plan(build_plan(review)).lower()
