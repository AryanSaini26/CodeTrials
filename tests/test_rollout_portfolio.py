# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 14: portfolio optimizer expand/restrict/limited/pause/needs-more-evidence."""

from __future__ import annotations

from codetrials.rollout.evidence import find_forbidden_keys
from codetrials.rollout.portfolio import (
    explain_portfolio,
    portfolio_from_dict,
    portfolio_report_html,
    recommend_portfolio,
)
from tests.rollout_fixtures import org_evidence, scenario_evidence


def _decisions(scenario: str) -> set[str]:
    return {r.decision for r in recommend_portfolio(scenario_evidence(scenario)).recommendations}


def test_expand_and_restrict_and_pause() -> None:
    assert "expand_agent" in _decisions("healthy-agent-rollout")
    assert "restrict_agent" in _decisions("high-cost-low-value")
    assert "pause_agent_rollout" in _decisions("incident-linked-agent-rollout")


def test_needs_more_evidence() -> None:
    assert "needs_more_evidence" in _decisions("needs-more-evidence")


def test_portfolio_overlap_reason() -> None:
    portfolio = recommend_portfolio(scenario_evidence("portfolio-overlap"))
    reasons = {c for r in portfolio.recommendations for c in r.reason_codes}
    assert "AGENT_PORTFOLIO_OVERLAP" in reasons


def test_public_safe_and_roundtrip() -> None:
    portfolio = recommend_portfolio(org_evidence())
    assert find_forbidden_keys(portfolio.to_dict()) == []
    assert portfolio_from_dict(portfolio.to_dict()).portfolio_id == portfolio.portfolio_id
    assert portfolio.portfolio_id in explain_portfolio(portfolio)
    assert "<table" in portfolio_report_html(portfolio)
    for rec in portfolio.recommendations:
        assert rec.evidence_hashes
