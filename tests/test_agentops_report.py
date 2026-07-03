# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps report generator (Phase 17)."""

from __future__ import annotations

from codetrials.agentops.proof import build_agentops_proof
from codetrials.agentops.report import (
    ReportContext,
    build_report_html,
    build_report_markdown,
)

_TRUST = {
    "trust_model_id": "cttrust_x",
    "agent_profiles": [
        {"agent_id": "cursor", "task_category": "bugfix", "trust_level": "trust_high",
         "confidence": "high", "recommended_guardrail_profile": "pr_firewall"},
        {"agent_id": "codex", "task_category": "bugfix", "trust_level": "trust_medium",
         "confidence": "medium", "recommended_guardrail_profile": "pr_firewall"},
    ],
}
_ROUTING = {"decision": "route_to_agent", "preferred_agent": "cursor", "fallback_agent": "codex",
            "confidence": "high"}
_SHADOW = {"observed_agent": "claude-code", "recommended_agent": "cursor",
           "decision_match": False, "expected_risk_delta": "lower"}
_MONITOR = {"decision": "monitor_pause", "signals": ["ci_file_touched"], "confidence": "medium",
            "reason_codes": ["EARLY_WARNING_CI_TOUCH"]}
_INTERVENTION = {"action": "pause", "requires_confirmation": True}


def _ctx(with_proof: bool = True) -> ReportContext:
    proof = build_agentops_proof(routing_decision=_ROUTING, monitor_result=_MONITOR).to_dict() \
        if with_proof else None
    return ReportContext(
        trust_model=_TRUST, routing_decision=_ROUTING, shadow_decision=_SHADOW,
        monitor_result=_MONITOR, intervention=_INTERVENTION, proof=proof)


def test_markdown_has_all_sections() -> None:
    md = build_report_markdown(_ctx())
    for heading in ("Executive summary", "Agent leaderboard", "Task-type trust matrix",
                    "Routing decision", "Shadow-mode result", "Early-warning results",
                    "Interventions", "Recommended next steps", "Limitations",
                    "Proof verification"):
        assert heading in md


def test_markdown_leaderboard_and_matrix() -> None:
    md = build_report_markdown(_ctx())
    assert "cursor" in md
    assert "codex" in md
    assert "trust_high" in md


def test_html_report_and_proof_status() -> None:
    html = build_report_html(_ctx())
    assert "CodeTrials AgentOps report" in html
    assert "Status: <strong>VALID</strong>" in html


def test_report_flags_invalid_proof() -> None:
    from dataclasses import replace

    proof = build_agentops_proof(routing_decision=_ROUTING, monitor_result=_MONITOR)
    tampered = replace(proof, monitor_result_hash="deadbeef")
    ctx = ReportContext(trust_model=_TRUST, routing_decision=_ROUTING,
                        monitor_result=_MONITOR, proof=tampered.to_dict())
    assert "INVALID" in build_report_html(ctx)
    md = build_report_markdown(ctx)
    assert "does not verify" in md


def test_report_public_safe() -> None:
    md = build_report_markdown(_ctx())
    html = build_report_html(_ctx())
    for forbidden in ("/Users/", "prompt", "orders.py", "https://"):
        assert forbidden not in md
        assert forbidden not in html


def test_report_handles_empty_context() -> None:
    md = build_report_markdown(ReportContext())
    assert "Insufficient evidence" in md
    assert "no proof generated" in md


def test_limitations_no_overclaim() -> None:
    md = build_report_markdown(_ctx())
    assert "not a global ranking" in md
    assert "does not auto-run agents" in md
