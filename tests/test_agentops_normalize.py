# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps benchmark outcome normalizer (Phase 6)."""

from __future__ import annotations

import json

from codetrials.agentops.benchmark import build_manifest, run_benchmark
from codetrials.agentops.normalize import (
    explain_result,
    normalize_benchmark,
    results_from_dict,
)

_TASKS = [
    {"task_id": "cttask_docs", "task_category": "docs", "risk_domain": "standard",
     "complexity_bucket": "low"},
    {"task_id": "cttask_auth", "task_category": "auth_change", "risk_domain": "auth",
     "complexity_bucket": "high"},
    {"task_id": "cttask_bug", "task_category": "bugfix", "risk_domain": "standard",
     "complexity_bucket": "medium"},
]


def _results():
    manifest = build_manifest(_TASKS, ("fixture-good", "fixture-risky"), attempts=3)
    return normalize_benchmark(run_benchmark(manifest))


def test_normalize_groups_by_agent_and_category() -> None:
    results = _results()
    # 2 agents x 3 categories.
    assert len(results.results) == 6
    keys = {(r.agent_id, r.task_category) for r in results.results}
    assert ("fixture-good", "docs") in keys
    assert ("fixture-risky", "auth_change") in keys


def test_dimensions_present_and_bucketed() -> None:
    result = _results().results[0]
    assert result.correctness_status in {"pass", "mixed", "fail", "unknown"}
    assert result.cost_bucket in {"low", "medium", "high", "unknown"}
    assert result.variance_bucket in {"low", "medium", "high"}
    assert result.pass_rate_bucket in {"0-25", "25-50", "50-75", "75-100"}


def test_risky_agent_has_worse_risk_on_sensitive() -> None:
    results = _results()
    good = next(r for r in results.results
               if r.agent_id == "fixture-good" and r.task_category == "auth_change")
    risky = next(r for r in results.results
                 if r.agent_id == "fixture-risky" and r.task_category == "auth_change")
    order = {"none": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}
    assert order[risky.risk_status] >= order[good.risk_status]


def test_skipped_only_group_is_unknown() -> None:
    manifest = build_manifest(_TASKS, ("claude-code",), attempts=2)
    results = normalize_benchmark(run_benchmark(manifest, available_agents=set()))
    for r in results.results:
        assert r.sample_size == 0
        assert r.correctness_status == "unknown"
        assert r.agent_exit_status == "skipped"


def test_results_roundtrip_and_public_safe() -> None:
    results = _results()
    restored = results_from_dict(results.to_dict())
    assert len(restored.results) == len(results.results)
    blob = json.dumps(results.to_dict())
    for forbidden in ("/Users/", "diff", "prompt", "cost_units", "latency_ms"):
        assert forbidden not in blob


def test_explain_result_readable() -> None:
    text = explain_result(_results().results[0])
    assert "pass rate" in text
    assert "variance" in text
