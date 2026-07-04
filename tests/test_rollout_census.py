# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 5: agent activity census combines signals and reports unknowns honestly."""

from __future__ import annotations

from codetrials.rollout.census import (
    build_census,
    census_from_dict,
    census_report_html,
    explain_census,
)
from codetrials.rollout.evidence import find_forbidden_keys
from tests.rollout_fixtures import empty_evidence, org_evidence


def test_census_reports_active_agents_and_repos() -> None:
    census = build_census(org_evidence())
    assert census.census_id.startswith("ctcensus_")
    assert census.agents_active_count_bucket != "0"
    assert census.agent_activity_by_category
    assert census.limitations


def test_empty_census() -> None:
    census = build_census(empty_evidence())
    assert census.agents_active_count_bucket == "0"
    assert census.unknown_activity_bucket in {"low", "medium", "high"}


def test_census_public_safe_and_roundtrip() -> None:
    census = build_census(org_evidence())
    assert find_forbidden_keys(census.to_dict()) == []
    assert census_from_dict(census.to_dict()).census_id == census.census_id
    assert "census" in explain_census(census).lower() or census.census_id in explain_census(census)
    assert "<table" in census_report_html(census)
