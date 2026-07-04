# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 10: review burden by agent/category/sensitive domain."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.review_burden import (
    analyze_review_burden,
    explain_review_burden,
    review_burden_from_dict,
    review_burden_report_html,
)
from tests.rollout_fixtures import empty_evidence, org_evidence, scenario_evidence


def test_burden_dimensions_and_public_safe() -> None:
    burden = analyze_review_burden(org_evidence())
    assert burden.burden_by_agent and burden.burden_by_task_category
    assert find_forbidden_keys(burden.to_dict()) == []


def test_high_vs_unknown_burden() -> None:
    high = analyze_review_burden(scenario_evidence("high-cost-low-value")).overall_burden_bucket
    assert high in {"medium", "high"}
    unknown = analyze_review_burden(empty_evidence()).overall_burden_bucket
    assert unknown == "unknown"


def test_roundtrip_and_report() -> None:
    burden = analyze_review_burden(org_evidence())
    assert review_burden_from_dict(burden.to_dict()).review_burden_id == burden.review_burden_id
    assert burden.review_burden_id in explain_review_burden(burden)
    assert "<table" in review_burden_report_html(burden)
