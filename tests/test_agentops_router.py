# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportOptionalSubscript=false
"""Tests for the AgentOps task router and guardrail planner (Phase 9)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.agentops.classify import classify_signals
from codetrials.agentops.guardrails import explain_guardrails, plan_from_dict, plan_guardrails
from codetrials.agentops.mine import task_from_issue_fixture
from codetrials.agentops.normalize import BenchmarkResults, NormalizedResult
from codetrials.agentops.router import (
    explain_routing,
    route_task,
    routing_decision_from_dict,
)
from codetrials.agentops.routing_policy import compile_policy
from codetrials.agentops.task import TaskSignals
from codetrials.agentops.trust import build_trust_model

_ISSUE = (Path(__file__).resolve().parents[1] / "fixtures" / "agentops" / "issues"
          / "backend-validation-bug.json")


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


def _model_and_policy():
    results = BenchmarkResults("ctbench_x", (
        _result("claude-code", "docs"),
        _result("codex", "docs", pass_rate_bucket="50-75"),
        _result("cursor", "backend_api"),
        _result("codex", "backend_api", pass_rate_bucket="50-75"),
        _result("codex", "test_generation"),
        _result("claude-code", "auth_change"),
    ))
    model = build_trust_model(results, repo_ref_hash="r")
    return model, compile_policy(model)


def _task(category, **signal_kw):
    signals = TaskSignals(total_files=2, **signal_kw)
    task = classify_signals("fixture", "r", f"m:{category}", signals)
    return task


def test_route_docs_to_best_agent() -> None:
    model, policy = _model_and_policy()
    task = _task("docs", touches_docs=True,
                 file_category_counts={"docs": 2})
    decision = route_task(task, policy, trust_model=model)
    assert decision.decision == "route_to_agent"
    assert decision.preferred_agent == "claude-code"
    assert "AGENT_HIGH_TRUST_FOR_TASK" in decision.reason_codes


def test_route_auth_to_human() -> None:
    model, policy = _model_and_policy()
    task = _task("auth_change", touches_auth=True, file_category_counts={"auth": 2})
    decision = route_task(task, policy, trust_model=model)
    assert decision.decision == "route_to_human"
    assert "HUMAN_REQUIRED_FOR_SENSITIVE_TASK" in decision.reason_codes


def test_route_unknown_to_shadow() -> None:
    model, policy = _model_and_policy()
    task = _task("unknown")
    decision = route_task(task, policy, trust_model=model)
    assert decision.decision == "route_shadow_only"
    assert "INSUFFICIENT_ROUTING_EVIDENCE" in decision.reason_codes


def test_route_issue_fixture_backend_bug() -> None:
    model, policy = _model_and_policy()
    task = task_from_issue_fixture(_ISSUE)
    decision = route_task(task, policy, trust_model=model)
    assert decision.task_category in {"backend_api", "bugfix"}
    assert decision.decision in {"route_to_agent", "route_to_fallback", "route_shadow_only"}
    assert "task" in decision.evidence_hashes


def test_low_trust_falls_back() -> None:
    results = BenchmarkResults("ctbench_x", (
        _result("codex", "backend_api", risk_status="critical", pass_rate_bucket="0-25",
                correctness_status="fail"),
    ))
    model = build_trust_model(results, repo_ref_hash="r")
    policy = compile_policy(model)
    task = _task("backend_api", touches_ci=False, file_category_counts={"backend": 2})
    decision = route_task(task, policy, trust_model=model)
    # backend_api with only a low-trust agent -> shadow_only at policy level.
    assert decision.decision in {"route_to_fallback", "route_shadow_only"}


def test_guardrail_plan_maps_subsystems() -> None:
    model, policy = _model_and_policy()
    task = _task("auth_change", touches_auth=True, file_category_counts={"auth": 2})
    decision = route_task(task, policy, trust_model=model)
    plan = plan_guardrails(decision)
    assert plan.guardrail_plan_id.startswith("ctguard_")
    subsystems = {step.subsystem for step in plan.steps}
    assert any("Release Assurance" in s for s in subsystems)
    assert "Human review required" in subsystems


def test_routing_roundtrip_and_public_safe() -> None:
    model, policy = _model_and_policy()
    task = task_from_issue_fixture(_ISSUE)
    decision = route_task(task, policy, trust_model=model)
    restored = routing_decision_from_dict(decision.to_dict())
    assert restored.decision == decision.decision
    blob = json.dumps(decision.to_dict())
    for forbidden in ("/Users/", "validation.py", "negative quantities", "prompt"):
        assert forbidden not in blob
    assert "route" in explain_routing(decision).lower()


def test_guardrail_roundtrip() -> None:
    model, policy = _model_and_policy()
    task = _task("docs", touches_docs=True, file_category_counts={"docs": 2})
    plan = plan_guardrails(route_task(task, policy, trust_model=model))
    restored = plan_from_dict(plan.to_dict())
    assert len(restored.steps) == len(plan.steps)
    text = explain_guardrails(plan)
    assert "Guardrail plan" in text or "No guardrails" in text
