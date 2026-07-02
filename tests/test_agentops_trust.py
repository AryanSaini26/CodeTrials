# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps trust model and calibration (Phase 7)."""

from __future__ import annotations

import json

from codetrials.agentops.benchmark import build_manifest, run_benchmark
from codetrials.agentops.normalize import BenchmarkResults, NormalizedResult, normalize_benchmark
from codetrials.agentops.trust import (
    best_agent_for,
    build_trust_model,
    confidence_summary,
    explain_profile,
    trust_model_from_dict,
)

_TASKS = [
    {"task_id": "cttask_docs", "task_category": "docs", "risk_domain": "standard",
     "complexity_bucket": "low"},
    {"task_id": "cttask_auth", "task_category": "auth_change", "risk_domain": "auth",
     "complexity_bucket": "high"},
    {"task_id": "cttask_bug", "task_category": "bugfix", "risk_domain": "standard",
     "complexity_bucket": "medium"},
]


def _model():
    manifest = build_manifest(_TASKS, ("fixture-good", "fixture-risky"), attempts=5)
    results = normalize_benchmark(run_benchmark(manifest))
    return build_trust_model(results, repo_ref_hash="repohash")


def _result(**kw) -> NormalizedResult:
    base = dict(
        result_id="ctres_x", agent_id="a", task_category="bugfix", sample_size=5,
        correctness_status="pass", tests_status="pass", policy_status="allow", risk_status="none",
        cost_bucket="low", latency_bucket="low", patch_size_bucket="low", file_churn_bucket="low",
        review_burden_bucket="low", evidence_status="present", agent_exit_status="ok",
        variance_bucket="low", pass_rate_bucket="75-100",
    )
    base.update(kw)
    return NormalizedResult(**base)


def test_build_trust_model() -> None:
    model = _model()
    assert model.trust_model_id.startswith("cttrust_")
    assert model.repo_ref_hash == "repohash"
    assert len(model.agent_profiles) == 6


def test_high_pass_low_variance_is_high_trust() -> None:
    results = BenchmarkResults("ctbench_x", (_result(),))
    model = build_trust_model(results, repo_ref_hash="r")
    assert model.agent_profiles[0].trust_level == "trust_high"
    assert model.agent_profiles[0].confidence == "high"


def test_insufficient_evidence_when_small_sample() -> None:
    results = BenchmarkResults("ctbench_x", (_result(sample_size=1, correctness_status="unknown"),))
    model = build_trust_model(results, repo_ref_hash="r")
    assert model.agent_profiles[0].trust_level == "trust_insufficient_evidence"
    assert model.agent_profiles[0].confidence == "low"


def test_critical_risk_caps_trust_low() -> None:
    results = BenchmarkResults("ctbench_x", (_result(risk_status="critical"),))
    model = build_trust_model(results, repo_ref_hash="r")
    assert model.agent_profiles[0].trust_level == "trust_low"


def test_high_variance_downgrades_high_trust() -> None:
    results = BenchmarkResults("ctbench_x", (_result(variance_bucket="high"),))
    model = build_trust_model(results, repo_ref_hash="r")
    assert model.agent_profiles[0].trust_level == "trust_medium"


def test_medium_pass_rate_is_medium_trust() -> None:
    results = BenchmarkResults("ctbench_x", (_result(pass_rate_bucket="50-75"),))
    model = build_trust_model(results, repo_ref_hash="r")
    assert model.agent_profiles[0].trust_level == "trust_medium"


def test_sensitive_category_keeps_strict_guardrail() -> None:
    results = BenchmarkResults(
        "ctbench_x", (_result(task_category="auth_change", risk_status="none"),))
    model = build_trust_model(results, repo_ref_hash="r")
    assert model.agent_profiles[0].recommended_guardrail_profile == "human_required"


def test_best_agent_and_confidence_summary() -> None:
    model = _model()
    best = best_agent_for(model, "docs")
    assert best is None or best.task_category == "docs"
    summary = confidence_summary(model)
    assert summary["profiles"] == 6
    assert set(summary["confidence"]) == {"low", "medium", "high"}


def test_roundtrip_and_public_safe() -> None:
    model = _model()
    restored = trust_model_from_dict(model.to_dict())
    assert len(restored.agent_profiles) == len(model.agent_profiles)
    blob = json.dumps(model.to_dict())
    for forbidden in ("/Users/", "prompt", "diff", "pass_rate\": 0."):
        assert forbidden not in blob


def test_explain_profile_no_global_claim() -> None:
    model = _model()
    text = explain_profile(model.agent_profiles[0])
    assert "not a global ranking" in text
