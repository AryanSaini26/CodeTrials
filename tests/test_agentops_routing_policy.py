# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportOptionalSubscript=false, reportCallIssue=false
"""Tests for the AgentOps routing policy compiler (Phase 8)."""

from __future__ import annotations

from codetrials.agentops.normalize import BenchmarkResults, NormalizedResult
from codetrials.agentops.routing_policy import (
    compile_policy,
    explain_policy,
    load_policy,
    policy_to_yaml,
    validate_policy,
)
from codetrials.agentops.trust import build_trust_model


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


def _model():
    results = BenchmarkResults("ctbench_x", (
        _result("claude-code", "docs"),
        _result("codex", "docs", pass_rate_bucket="50-75"),
        _result("cursor", "bugfix"),
        _result("codex", "bugfix", pass_rate_bucket="50-75"),
        _result("claude-code", "auth_change"),
        _result("codex", "ci_change"),
        _result("cursor", "unknown", sample_size=1, correctness_status="unknown"),
    ))
    return build_trust_model(results, repo_ref_hash="r")


def test_compile_policy_structure() -> None:
    policy = compile_policy(_model())
    assert policy["version"] == "1.0"
    routing = policy["task_routing"]
    assert "docs" in routing
    assert "unknown" in routing


def test_docs_routes_to_best_agent() -> None:
    routing = compile_policy(_model())["task_routing"]
    docs = routing["docs"]
    assert docs["preferred_agent"] == "claude-code"
    assert docs["fallback_agent"] == "codex"
    assert docs["max_attempts"] == 2


def test_sensitive_auth_routes_to_human() -> None:
    routing = compile_policy(_model())["task_routing"]
    auth = routing["auth_change"]
    assert auth["decision"] == "human_required"
    assert "release_assurance_required" in auth["guardrails"]


def test_ci_change_routes_to_agent_with_strict_guardrails() -> None:
    routing = compile_policy(_model())["task_routing"]
    ci = routing["ci_change"]
    assert ci.get("preferred_agent") == "codex"
    assert "release_assurance_required" in ci["guardrails"]


def test_unknown_routes_shadow_only() -> None:
    routing = compile_policy(_model())["task_routing"]
    assert routing["unknown"]["decision"] == "shadow_only"


def test_yaml_roundtrip_and_validate() -> None:
    policy = compile_policy(_model())
    text = policy_to_yaml(policy)
    reloaded = load_policy(text)
    assert validate_policy(reloaded) == []
    assert "task_routing" in text


def test_validate_catches_bad_policy() -> None:
    assert validate_policy({"version": "9.9"}) != []
    assert validate_policy({"version": "1.0", "task_routing": {"docs": {}}}) != []


def test_explain_policy_public_safe() -> None:
    text = explain_policy(compile_policy(_model()))
    assert "Routing policy" in text
    for forbidden in ("/Users/", "prompt", "diff"):
        assert forbidden not in text
