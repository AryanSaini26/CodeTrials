# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 12: policy compliance detects bypass and missing guardrails."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.policy_compliance import (
    analyze_policy_compliance,
    explain_policy_compliance,
    policy_compliance_from_dict,
    policy_compliance_report_html,
)
from tests.rollout_fixtures import empty_evidence, org_evidence, scenario_evidence


def test_bypass_detected() -> None:
    compliance = analyze_policy_compliance(scenario_evidence("policy-bypass"))
    assert "POLICY_BYPASS_DETECTED" in compliance.reason_codes
    assert compliance.bypass_events
    assert compliance.status in {"bypassed", "partially_compliant"}


def test_missing_guardrail_detected() -> None:
    compliance = analyze_policy_compliance(scenario_evidence("sensitive-without-guardrails"))
    assert "SENSITIVE_TASKS_WITHOUT_GUARDRAILS" in compliance.reason_codes


def test_compliant_and_insufficient() -> None:
    assert analyze_policy_compliance(empty_evidence()).status == "insufficient_policy_evidence"
    healthy = analyze_policy_compliance(scenario_evidence("healthy-agent-rollout"))
    assert healthy.status in {"compliant", "partially_compliant"}


def test_public_safe_and_roundtrip() -> None:
    compliance = analyze_policy_compliance(org_evidence())
    assert find_forbidden_keys(compliance.to_dict()) == []
    restored = policy_compliance_from_dict(compliance.to_dict())
    assert restored.status == compliance.status
    assert compliance.compliance_id in explain_policy_compliance(compliance)
    assert "<table" in policy_compliance_report_html(compliance)
