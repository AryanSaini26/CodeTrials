# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 5: recommended actions, linked proofs, health, and console report."""

from __future__ import annotations

from codetrials.console.actions import recommend_actions
from codetrials.console.common import find_forbidden_keys
from codetrials.console.report import (
    REPORT_SECTIONS,
    build_health,
    render_html,
    render_markdown,
)


def _state(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "schema_version": "1.0",
        "mode": "local_demo",
        "setup": {"overall_status": "console_setup_ready", "missing_count": 0},
        "sessions": [],
        "incidents": [],
        "trust": {"trust_score_bucket": "high", "gap_count": 0, "critical_gap_count": 0,
                  "overall_status": "console_trust_ready"},
        "evidence": {"replay_status": "complete"},
        "proofs": {"state": "console_proofs_valid", "valid_count": 1, "invalid_count": 0},
        "privacy": {"warnings": []},
        "recommended_next_actions": [],
    }
    base.update(overrides)
    return base


def test_actions_prioritize_critical() -> None:
    state = _state(
        proofs={"state": "console_proofs_invalid", "valid_count": 0, "invalid_count": 1},
        sessions=[{"session_hash": "s", "risk_bucket": "high", "privacy_decision": "accepted"}],
        setup={"overall_status": "console_setup_incomplete", "missing_count": 3})
    actions = recommend_actions(state)
    categories = [a["action_category"] for a in actions]
    assert categories[0] == "verify_proof"  # critical first
    assert "review_high_risk_session" in categories
    assert "complete_setup" in categories
    assert find_forbidden_keys(actions) == []
    for action in actions:
        assert action["reason_code"]


def test_actions_healthy_prepares_demo() -> None:
    actions = recommend_actions(_state())
    assert actions[0]["action_category"] == "prepare_demo"


def test_privacy_rejection_action() -> None:
    state = _state(
        sessions=[{"session_hash": "s", "risk_bucket": "low", "privacy_decision": "rejected"}])
    categories = [a["action_category"] for a in recommend_actions(state)]
    assert "fix_privacy_rejection" in categories


def test_health_summary() -> None:
    health = build_health(_state(sessions=[{"risk_bucket": "low"}]))
    assert health["session_count"] == 1
    assert health["proofs_state"] == "console_proofs_valid"
    assert health["state"] == "console_ready"
    assert find_forbidden_keys(health) == []


def test_report_html_and_markdown() -> None:
    state = _state(
        sessions=[{"session_hash": "s", "risk_bucket": "high"}],
        incidents=[{"incident_id": "i", "severity_bucket": "critical"}])
    md = render_markdown(state)
    html = render_html(state)
    assert "console report" in md.lower()
    assert "CodeTrials console report" in html
    assert "Recommended next actions" in md
    assert set(REPORT_SECTIONS).issuperset({"executive_summary", "proof_verification"})
    assert find_forbidden_keys(state) == []
    assert "Source-free" in html


def test_report_declares_limitations() -> None:
    md = render_markdown(_state())
    assert "Local demo" in md
    assert "does not detect" in md
