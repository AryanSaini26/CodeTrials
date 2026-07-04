# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 16: recommendation engine emits grouped, evidence-backed actions."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.recommend import (
    explain_recommendations,
    recommend_rollout,
    recommendations_from_dict,
    recommendations_report_html,
)
from tests.rollout_fixtures import empty_evidence, org_evidence, scenario_evidence


def _categories(scenario: str) -> set[str]:
    return {r.category for r in recommend_rollout(scenario_evidence(scenario)).recommendations}


def test_recommendations_carry_reason_codes_and_hashes() -> None:
    recs = recommend_rollout(org_evidence())
    assert recs.recommendations
    for rec in recs.recommendations:
        assert rec.evidence_hashes


def test_expected_categories_present() -> None:
    assert "expand_access" in _categories("healthy-agent-rollout")
    assert "restrict_access" in _categories("high-cost-low-value")
    assert "require_strict_guardrails" in _categories("sensitive-without-guardrails")


def test_empty_evidence_collects_more_evidence() -> None:
    categories = {r.category for r in recommend_rollout(empty_evidence()).recommendations}
    assert "collect_more_evidence" in categories


def test_public_safe_and_roundtrip() -> None:
    recs = recommend_rollout(org_evidence())
    assert find_forbidden_keys(recs.to_dict()) == []
    assert recommendations_from_dict(recs.to_dict()).recommendations_id == recs.recommendations_id
    assert recs.recommendations_id in explain_recommendations(recs)
    assert "<table" in recommendations_report_html(recs)
