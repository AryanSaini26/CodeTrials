# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Phase 5: repository impact analysis."""

from __future__ import annotations

from codetrials.workgraph.common import find_forbidden_keys
from codetrials.workgraph.impact import analyze_impact, impact_from_dict, impact_report_html
from codetrials.workgraph.requirement import build_requirement
from tests.workgraph_fixtures import requirement_text


def _impact(kind: str):
    return analyze_impact(build_requirement(requirement_text(kind), source="fixture"))


def test_sensitive_impact_requires_approvals() -> None:
    impact = _impact("payment")
    assert impact.sensitive_domains
    assert impact.required_approvals
    assert "human_required" in impact.required_guardrails or impact.required_guardrails


def test_docs_impact_is_narrow() -> None:
    impact = _impact("docs")
    assert impact.affected_domains == ("docs",)


def test_public_safe_and_roundtrip() -> None:
    impact = _impact("feature")
    assert find_forbidden_keys(impact.to_dict()) == []
    assert impact_from_dict(impact.to_dict()).impact_id == impact.impact_id
    assert "<ul>" in impact_report_html(impact)
