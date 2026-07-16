# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOperatorIssue=false
"""Batch 5: Exceptions, remediation commitments, and escalation."""

from __future__ import annotations

from codetrials.contracts import accountability as acc
from codetrials.contracts.privacy import assert_contract_public_artifact, find_raw_contract_keys


def _run(*, breached: int = 1, at_risk: int = 1, insufficient: int = 0) -> dict[str, object]:
    results = []
    for i in range(breached):
        results.append({"objective_id": f"CT-B-{i:03d}", "category": "agentic_change",
                        "severity_bucket": "critical", "remediation_required": True})
    for i in range(at_risk):
        results.append({"objective_id": f"CT-A-{i:03d}", "category": "mcp_trust",
                        "severity_bucket": "high", "remediation_required": True})
    return {"breached_count": breached, "at_risk_count": at_risk,
            "insufficient_evidence_count": insufficient, "objective_results": results}


def test_exception_source_free() -> None:
    exception = acc.build_exception(
        objective_category="agent_authorization", risk_acceptance_bucket="high")
    assert exception["risk_acceptance_bucket"] == "high"
    assert exception["exception_hash"]
    assert find_raw_contract_keys(exception) == []
    assert_contract_public_artifact(exception, source="exception.json")
    # unknown risk bucket collapses
    assert acc.build_exception(objective_category="x", risk_acceptance_bucket="apocalyptic")[
        "risk_acceptance_bucket"] == "unknown"


def test_expire_exceptions() -> None:
    exceptions = {"exceptions": [
        acc.build_exception(objective_category="a", expiry_date="2026-09-01"),
        acc.build_exception(objective_category="b", expiry_date="2027-01-01")]}
    result = acc.expire_exceptions(exceptions, as_of_date="2026-12-01")
    assert result["active_count"] == 1
    assert result["expired_count"] == 1
    assert_contract_public_artifact(result, source="exceptions-state.json")


def test_remediation_plan_from_run() -> None:
    plan = acc.build_remediation_plan(_run(breached=2, at_risk=1))
    assert plan["commitment_count"] == 3
    assert plan["remediation_state_hash"]
    assert_contract_public_artifact(plan, source="remediation.json")
    status = acc.remediation_status(plan)
    assert status["commitment_count"] == 3
    assert status["status_counts"]["planned"] == 3


def test_remediation_status_overdue() -> None:
    plan = {"commitments": [{"objective_id": "x", "status": "overdue"}]}
    status = acc.remediation_status(plan)
    assert status["overdue_count"] == 1
    assert status["reason_codes"] == ["CONTRACT_REMEDIATION_OVERDUE"]


def test_escalation_recommendations() -> None:
    assert acc.evaluate_escalation(_run(breached=0, at_risk=0))["recommendation"] == "no_action"
    assert acc.evaluate_escalation(_run(breached=0, at_risk=1))["recommendation"] == "review"
    assert acc.evaluate_escalation(
        _run(breached=1, at_risk=0))["recommendation"] == "remediation_due"
    assert acc.evaluate_escalation(_run(breached=3))["recommendation"] == "executive_attention"
    assert acc.evaluate_escalation(
        _run(breached=0, at_risk=0, insufficient=3))["recommendation"] == "scope_reassessment"
    # overdue remediation escalates to executive attention
    escalation = acc.evaluate_escalation(_run(breached=1), {"overdue_count": 2})
    assert escalation["recommendation"] == "executive_attention"
    assert_contract_public_artifact(escalation, source="escalation.json")


def test_escalation_no_live_action_note() -> None:
    escalation = acc.evaluate_escalation(_run())
    assert any("no_live_action" in lim for lim in escalation["limitations"])
