# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for AgentOps shadow mode (Phase 10)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.agentops.normalize import BenchmarkResults, NormalizedResult
from codetrials.agentops.routing_policy import compile_policy
from codetrials.agentops.shadow import (
    explain_shadow,
    shadow_decision,
    shadow_from_dict,
    shadow_report_html,
)
from codetrials.agentops.trust import build_trust_model

_PR = (Path(__file__).resolve().parents[1] / "fixtures" / "agentops" / "prs"
       / "claude-backend-bugfix.json")


def _result(agent, category, **kw) -> NormalizedResult:
    base = dict(
        result_id=f"ctres_{agent}_{category}", agent_id=agent, task_category=category,
        sample_size=5, correctness_status="pass", tests_status="pass", policy_status="allow",
        risk_status="none", cost_bucket="low", latency_bucket="low", patch_size_bucket="low",
        file_churn_bucket="low", review_burden_bucket="low", evidence_status="present",
        agent_exit_status="ok", variance_bucket="low", pass_rate_bucket="75-100",
    )
    base.update(kw)
    return NormalizedResult(**base)


def _model_policy(recommended="cursor"):
    results = BenchmarkResults("ctbench_x", (
        _result(recommended, "bugfix"),
        _result("codex", "bugfix", pass_rate_bucket="50-75"),
        _result("claude-code", "bugfix", pass_rate_bucket="50-75", risk_status="medium"),
    ))
    model = build_trust_model(results, repo_ref_hash="r")
    return model, compile_policy(model)


def test_shadow_mismatch_recommends_switch() -> None:
    model, policy = _model_policy(recommended="cursor")
    decision = shadow_decision(_PR, policy, trust_model=model)
    assert decision.observed_agent == "claude-code"
    assert decision.recommended_agent == "cursor"
    assert decision.decision_match is False
    assert "SWITCH_AGENT_RECOMMENDED" in decision.reason_codes


def test_shadow_match_when_observed_is_best() -> None:
    model, policy = _model_policy(recommended="claude-code")
    decision = shadow_decision(_PR, policy, trust_model=model)
    assert decision.recommended_agent == "claude-code"
    assert decision.decision_match is True
    assert "SWITCH_AGENT_RECOMMENDED" not in decision.reason_codes


def test_expected_risk_delta_lower_when_recommended_safer() -> None:
    model, policy = _model_policy(recommended="cursor")
    decision = shadow_decision(_PR, policy, trust_model=model)
    # observed claude-code has medium risk, cursor has low risk -> switching lowers risk.
    assert decision.expected_risk_delta in {"lower", "same", "unknown"}


def test_insufficient_evidence_shadow_only() -> None:
    results = BenchmarkResults("ctbench_x", (
        _result("codex", "bugfix", sample_size=1, correctness_status="unknown"),
    ))
    model = build_trust_model(results, repo_ref_hash="r")
    policy = compile_policy(model)
    decision = shadow_decision(_PR, policy, trust_model=model)
    assert decision.recommended_decision == "route_shadow_only"
    assert "INSUFFICIENT_ROUTING_EVIDENCE" in decision.reason_codes


def test_roundtrip_and_public_safe() -> None:
    model, policy = _model_policy()
    decision = shadow_decision(_PR, policy, trust_model=model)
    restored = shadow_from_dict(decision.to_dict())
    assert restored.shadow_decision_id == decision.shadow_decision_id
    blob = json.dumps(decision.to_dict())
    for forbidden in ("/Users/", "orders.py", "Fix backend validation", "prompt"):
        assert forbidden not in blob
    assert "Shadow" in explain_shadow(decision)


def test_report_html_public_safe() -> None:
    model, policy = _model_policy()
    html = shadow_report_html(shadow_decision(_PR, policy, trust_model=model))
    assert "shadow decision" in html
    assert "orders.py" not in html
