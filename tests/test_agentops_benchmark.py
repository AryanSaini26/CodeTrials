# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false
"""Tests for the AgentOps benchmark manifest and runner (Phase 5)."""

from __future__ import annotations

import json

import pytest

from codetrials.agentops.benchmark import (
    BenchmarkError,
    build_manifest,
    explain_manifest,
    manifest_from_dict,
    manifest_to_suite,
    run_benchmark,
    run_from_dict,
    validate_manifest,
)

_TASKS = [
    {"task_id": "cttask_docs", "task_category": "docs", "risk_domain": "standard",
     "complexity_bucket": "low"},
    {"task_id": "cttask_auth", "task_category": "auth_change", "risk_domain": "auth",
     "complexity_bucket": "high"},
    {"task_id": "cttask_bug", "task_category": "bugfix", "risk_domain": "standard",
     "complexity_bucket": "medium"},
]


def test_build_and_validate_manifest() -> None:
    manifest = build_manifest(_TASKS, ("fixture-good", "fixture-risky"), attempts=3)
    assert manifest.benchmark_id.startswith("ctbench_")
    assert validate_manifest(manifest) == []
    assert len(manifest.tasks) == 3


def test_build_manifest_rejects_empty() -> None:
    with pytest.raises(BenchmarkError):
        build_manifest([], ("fixture-good",))
    with pytest.raises(BenchmarkError):
        build_manifest(_TASKS, ())


def test_manifest_to_suite_shape() -> None:
    suite = manifest_to_suite(build_manifest(_TASKS, ("fixture-good",), attempts=2))
    assert suite["schema"] == "codetrials-suite"
    assert len(suite["cases"]) == 3
    assert suite["attempts"] == 2


def test_run_fixture_benchmark_complete() -> None:
    manifest = build_manifest(_TASKS, ("fixture-good", "fixture-risky"), attempts=3)
    run = run_benchmark(manifest)
    assert run.status == "complete"
    assert run.attempts_skipped == 0
    assert run.attempts_run == 3 * 2 * 3
    # Risky agent should produce at least one failure across the sensitive tasks.
    risky_fail = any(o.correctness == "fail" for o in run.outcomes if o.agent_id == "fixture-risky")
    assert risky_fail


def test_run_is_deterministic() -> None:
    manifest = build_manifest(_TASKS, ("fixture-good",), attempts=2)
    a = run_benchmark(manifest).to_dict()
    b = run_benchmark(manifest).to_dict()
    assert a == b


def test_partial_when_real_agent_unavailable() -> None:
    manifest = build_manifest(_TASKS, ("fixture-good", "claude-code"), attempts=2)
    run = run_benchmark(manifest, available_agents=set())
    assert run.status == "partial"
    assert run.attempts_skipped == 3 * 2  # claude-code attempts skipped
    assert any(o.exit_status == "skipped" for o in run.outcomes)


def test_all_failed_or_skipped_not_fatal() -> None:
    manifest = build_manifest(_TASKS, ("claude-code",), attempts=2)
    run = run_benchmark(manifest, available_agents=set())
    assert run.attempts_run == 0
    assert run.status == "partial"


def test_run_roundtrip_and_public_safe() -> None:
    manifest = build_manifest(_TASKS, ("fixture-good", "fixture-risky"), attempts=2)
    run = run_benchmark(manifest)
    restored = run_from_dict(run.to_dict())
    assert restored.attempts_run == run.attempts_run
    blob = json.dumps(run.to_dict())
    for forbidden in ("/Users/", "prompt", "diff", "password"):
        assert forbidden not in blob
    assert "Benchmark" in explain_manifest(manifest)  # sanity: explanation renders


def test_manifest_roundtrip() -> None:
    manifest = build_manifest(_TASKS, ("fixture-good",), attempts=3)
    restored = manifest_from_dict(manifest.to_dict())
    assert restored.benchmark_id == manifest.benchmark_id
    assert restored.attempts == 3
