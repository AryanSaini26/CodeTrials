# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 11: rollout risk across agents, categories, sensitive, and incident-linked."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.risk import (
    analyze_risk,
    explain_risk,
    risk_bucket_for,
    risk_from_dict,
    risk_report_html,
)
from tests.rollout_fixtures import empty_evidence, org_evidence, scenario_evidence


def test_sensitive_and_incident_reason_codes() -> None:
    sensitive = analyze_risk(scenario_evidence("sensitive-without-guardrails"))
    assert "SENSITIVE_TASKS_WITHOUT_GUARDRAILS" in sensitive.reason_codes
    incident = analyze_risk(scenario_evidence("incident-linked-agent-rollout"))
    assert "INCIDENT_LINKED_TO_AGENT_ROLLOUT" in incident.reason_codes
    assert incident.incident_linked_risk_bucket in {"high", "critical"}


def test_unknown_and_low_risk() -> None:
    assert analyze_risk(empty_evidence()).overall_risk_bucket in {"low", "unknown"}
    assert risk_bucket_for([]) == "unknown"


def test_risk_public_safe_and_roundtrip() -> None:
    risk = analyze_risk(org_evidence())
    assert find_forbidden_keys(risk.to_dict()) == []
    assert risk_from_dict(risk.to_dict()).overall_risk_bucket == risk.overall_risk_bucket
    assert risk.risk_id in explain_risk(risk)
    assert "<table" in risk_report_html(risk)
