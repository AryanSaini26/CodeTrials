# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 13: governance gap detector covers every gap category."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.governance import (
    all_gap_categories,
    detect_governance_gaps,
    explain_governance_gaps,
    governance_gaps_from_dict,
    governance_gaps_report_html,
)
from codetrials.rollout.reasons import GOVERNANCE_GAP_CATEGORIES
from tests.rollout_fixtures import org_evidence, scenario_evidence


def test_gaps_have_severity_scope_and_action() -> None:
    gaps = detect_governance_gaps(scenario_evidence("policy-bypass"))
    assert gaps.gaps
    for gap in gaps.gaps:
        assert gap.severity in {"low", "medium", "high", "critical"}
        assert gap.affected_scope_bucket
        assert gap.recommended_action


def test_all_gap_categories_are_defined() -> None:
    assert set(all_gap_categories()) == set(GOVERNANCE_GAP_CATEGORIES)


def test_public_safe_and_roundtrip() -> None:
    gaps = detect_governance_gaps(org_evidence())
    assert find_forbidden_keys(gaps.to_dict()) == []
    assert governance_gaps_from_dict(gaps.to_dict()).gap_count_bucket == gaps.gap_count_bucket
    assert gaps.gaps_id in explain_governance_gaps(gaps)
    assert "<table" in governance_gaps_report_html(gaps)
