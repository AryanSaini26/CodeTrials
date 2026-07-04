# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 9: value proxies are labeled proxies with limitations."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.value import (
    analyze_value,
    explain_value,
    value_from_dict,
    value_report_html,
)
from tests.rollout_fixtures import empty_evidence, org_evidence, scenario_evidence


def test_value_has_proxies_and_limitations() -> None:
    value = analyze_value(org_evidence())
    assert value.limitations
    assert value.safe_delegation_rate in {"low", "medium", "high", "unknown"}
    assert value.human_handoff_rate in {"low", "medium", "high", "unknown"}
    assert find_forbidden_keys(value.to_dict()) == []


def test_high_vs_low_value() -> None:
    high = analyze_value(scenario_evidence("healthy-agent-rollout")).overall_value_bucket
    low = analyze_value(scenario_evidence("high-cost-low-value")).overall_value_bucket
    order = {"low": 1, "medium": 2, "high": 3}
    assert order[high] >= order[low]


def test_insufficient_data_reported() -> None:
    value = analyze_value(empty_evidence())
    assert value.successful_task_rate == "unknown"


def test_roundtrip_and_report() -> None:
    value = analyze_value(org_evidence())
    assert value_from_dict(value.to_dict()).value_id == value.value_id
    assert value.value_id in explain_value(value)
    assert "proxies" in value_report_html(value).lower()
