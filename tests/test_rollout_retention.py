# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 7: retention cohorts across retained/abandoned/one-time/insufficient."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.retention import (
    analyze_retention,
    explain_retention,
    retention_from_dict,
    retention_report_html,
)
from tests.rollout_fixtures import empty_evidence, org_evidence, scenario_evidence


def test_retained_cohort() -> None:
    cohort = analyze_retention(scenario_evidence("healthy-agent-rollout")).overall_cohort
    assert cohort == "retained"


def test_abandoned_or_one_time_cohort() -> None:
    cohort = analyze_retention(scenario_evidence("low-retention-after-trial")).overall_cohort
    assert cohort in {"abandoned", "one_time"}


def test_insufficient_evidence_cohort() -> None:
    assert analyze_retention(empty_evidence()).overall_cohort == "insufficient_evidence"


def test_retention_public_safe_and_roundtrip() -> None:
    retention = analyze_retention(org_evidence())
    assert find_forbidden_keys(retention.to_dict()) == []
    assert retention_from_dict(retention.to_dict()).overall_cohort == retention.overall_cohort
    assert retention.retention_id in explain_retention(retention)
    assert "<table" in retention_report_html(retention)
