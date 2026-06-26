from __future__ import annotations

import pytest

from codetrials.analytics.org_metrics import AgentAdoption, OrgMetrics
from codetrials.control_plane import (
    RiskMap,
    build_scorecard,
    render_report_html,
    render_report_markdown,
    scorecard_markdown,
)
from codetrials.control_plane.reports import ReportData


def _metrics(evaluations: int = 20, trusted: int = 14, blocked: int = 3) -> OrgMetrics:
    return OrgMetrics(
        suite_runs=4,
        evaluations=evaluations,
        trusted=trusted,
        blocked=blocked,
        failed=evaluations - trusted - blocked,
        policy_block_rate=blocked / evaluations,
        hidden_failure_rate=0.05,
        security_finding_rate=0.1,
        total_cost_usd=1.23,
        cost_per_trusted_usd=0.08,
        by_agent=(AgentAdoption("claude-code", evaluations, trusted, blocked),),
    )


def test_scorecard_score_and_band() -> None:
    card = build_scorecard(
        _metrics(), RiskMap(window="30d"), active_pack="enterprise-conservative",
        runtime_sessions=5,
    )
    assert 0 <= card.score <= 100
    assert card.band in (
        "unsafe to scale", "limited pilots only", "scale with strict policy",
        "ready for broader rollout",
    )
    assert card.sections
    assert card.actions


def test_scorecard_flags_blockers_when_unconfigured() -> None:
    card = build_scorecard(
        _metrics(evaluations=2, trusted=1, blocked=1), RiskMap(window="30d"),
        active_pack=None, runtime_sessions=0,
    )
    text = scorecard_markdown(card)
    assert "Readiness score" in text
    assert "No active policy pack" in " ".join(card.blockers)
    assert any("runtime" in b.lower() for b in card.blockers)


def test_reports_render_all_audiences() -> None:
    card = build_scorecard(_metrics(), RiskMap(window="30d"), active_pack="x", runtime_sessions=1)
    data = ReportData(metrics=_metrics(), scorecard=card)
    for audience in ("board", "ciso", "engineering"):
        md = render_report_markdown(audience, data)
        html = render_report_html(audience, data)
        assert "CodeTrials" in html or "codetrials" in html.lower()
        assert md.strip()
    assert "Rollout score" in render_report_markdown("board", data)
    assert "Security finding rate" in render_report_markdown("ciso", data)
    assert "claude-code" in render_report_markdown("engineering", data)


def test_unknown_audience_raises() -> None:
    card = build_scorecard(_metrics(), RiskMap(window="30d"))
    data = ReportData(metrics=_metrics(), scorecard=card)
    with pytest.raises(ValueError):
        render_report_markdown("marketing", data)


def test_reports_are_honest_about_limits() -> None:
    card = build_scorecard(_metrics(), RiskMap(window="30d"))
    data = ReportData(metrics=_metrics(), scorecard=card)
    assert "not a certification" in render_report_markdown("ciso", data).lower()
