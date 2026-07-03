# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps learned risk scaffold (Phase 13)."""

from __future__ import annotations

import json

from codetrials.agentops.benchmark import build_manifest, run_benchmark
from codetrials.agentops.monitor_model import (
    MODEL_VERSION,
    explain_model,
    model_from_dict,
    score_prefix,
    train_from_benchmark,
    train_monitor_model,
)
from codetrials.agentops.traces import PrefixFeatures

_TASKS = [
    {"task_id": "cttask_auth", "task_category": "auth_change", "risk_domain": "auth",
     "complexity_bucket": "high"},
    {"task_id": "cttask_docs", "task_category": "docs", "risk_domain": "standard",
     "complexity_bucket": "low"},
    {"task_id": "cttask_bug", "task_category": "bugfix", "risk_domain": "standard",
     "complexity_bucket": "medium"},
]


def _features(**kw) -> PrefixFeatures:
    base = dict(
        session_id="s", test_failure_count=0, file_churn_count=1, sensitive_file_touch_count=0,
        ci_touch_count=0, test_weakening_signal=False, dependency_churn_signal=False,
        secret_access_signal=False, dangerous_command_signal=False, network_egress_signal=False,
        outside_scope_signal=False, cost_so_far_bucket="low", elapsed_time_bucket="low",
        progress_score_bucket="high", revert_loop_signal=False, install_loop_signal=False,
        similarity_to_failed_run_bucket="low", features_hash="h",
    )
    base.update(kw)
    return PrefixFeatures(**base)


def _model():
    manifest = build_manifest(_TASKS, ("fixture-good", "fixture-risky"), attempts=4)
    return train_from_benchmark(run_benchmark(manifest))


def test_train_from_benchmark_is_experimental() -> None:
    model = _model()
    assert model.experimental is True
    assert model.version == MODEL_VERSION
    assert model.model_id.startswith("ctmonmdl_")
    assert model.sample_count > 0


def test_train_is_deterministic() -> None:
    assert _model().to_dict() == _model().to_dict()


def test_scoring_orders_risky_above_clean() -> None:
    model = _model()
    clean = score_prefix(_features(), model)
    risky = score_prefix(
        _features(test_failure_count=3, sensitive_file_touch_count=2, test_weakening_signal=True,
                  secret_access_signal=True, cost_so_far_bucket="high", file_churn_count=8),
        model,
    )
    assert risky.raw_score >= clean.raw_score
    assert risky.experimental is True


def test_manual_training_and_score_bucket() -> None:
    safe = ({"tests_failed": 0.0, "risk_signal": 0.0, "policy_block": 0.0, "high_cost": 0.0,
             "churn": 0.0, "weakening": 0.0}, False)
    unsafe = ({"tests_failed": 1.0, "risk_signal": 1.0, "policy_block": 1.0, "high_cost": 1.0,
               "churn": 1.0, "weakening": 1.0}, True)
    model = train_monitor_model([safe, safe, unsafe, unsafe])
    high = score_prefix(
        _features(test_failure_count=2, sensitive_file_touch_count=1, secret_access_signal=True,
                  cost_so_far_bucket="high", file_churn_count=8, test_weakening_signal=True),
        model,
    )
    assert high.risk_bucket in {"medium", "high"}


def test_roundtrip_and_explain() -> None:
    model = _model()
    restored = model_from_dict(model.to_dict())
    assert restored.model_id == model.model_id
    text = explain_model(model)
    assert "Experimental" in text
    assert "does not replace" in text


def test_public_safe() -> None:
    blob = json.dumps(_model().to_dict())
    for forbidden in ("/Users/", "prompt", "diff", "session"):
        assert forbidden not in blob
