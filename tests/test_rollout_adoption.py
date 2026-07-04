# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 6: adoption analysis across no/low/growing/high adoption."""

from __future__ import annotations

from codetrials.rollout.adoption import (
    adoption_from_dict,
    adoption_report_html,
    analyze_adoption,
    explain_adoption,
)
from codetrials.rollout.evidence import find_forbidden_keys
from tests.rollout_fixtures import empty_evidence, org_evidence, scenario_evidence


def test_no_adoption() -> None:
    assert analyze_adoption(empty_evidence()).adoption_stage == "no_adoption"


def test_high_and_low_adoption() -> None:
    high = analyze_adoption(scenario_evidence("healthy-agent-rollout"))
    assert high.adoption_stage in {"growing_adoption", "high_adoption"}
    low = analyze_adoption(scenario_evidence("needs-more-evidence"))
    assert low.adoption_stage in {"no_adoption", "low_adoption"}


def test_adoption_public_safe_and_roundtrip() -> None:
    adoption = analyze_adoption(org_evidence())
    assert find_forbidden_keys(adoption.to_dict()) == []
    assert adoption_from_dict(adoption.to_dict()).adoption_stage == adoption.adoption_stage
    assert adoption.adoption_id in explain_adoption(adoption)
    assert "<table" in adoption_report_html(adoption)
