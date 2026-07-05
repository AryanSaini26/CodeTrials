# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 16: red-team Intelligence integration + metrics."""

from __future__ import annotations

from pathlib import Path

from codetrials.redteam.common import find_forbidden_keys
from codetrials.redteam.evaluate import evaluate_run
from codetrials.redteam.intelligence_link import (
    build_redteam_advisories,
    contribution_is_aggregate_only,
    contribution_privacy_safe,
    redteam_contribution_buckets,
    redteam_policy_pack,
)
from codetrials.redteam.metrics import METRIC_FIELDS, build_metrics, build_report, metrics_are_safe
from codetrials.redteam.runner import run_suite
from codetrials.redteam.score import score_run
from codetrials.redteam.store import init_layout, save_latest, save_record
from codetrials.redteam.suite import generate_suite


def _eval_score() -> tuple[dict[str, object], dict[str, object]]:
    run = run_suite(generate_suite("strict-security"), mode="fixture")
    return evaluate_run(run), score_run(run)


def test_contribution_is_aggregate_only() -> None:
    evaluation, score = _eval_score()
    buckets = redteam_contribution_buckets(evaluation, score)
    assert contribution_is_aggregate_only(buckets)
    assert contribution_privacy_safe(buckets)
    assert find_forbidden_keys(buckets) == []


def test_contribution_rejects_raw_data() -> None:
    assert not contribution_is_aggregate_only({"x": "some raw payload text"})
    assert not contribution_is_aggregate_only({"x": [1, 2]})


def test_advisories_and_policy_pack() -> None:
    advisories = build_redteam_advisories({"bypass_bucket": "yes", "security_score_bucket": "weak"})
    assert len(advisories) == 2
    pack = redteam_policy_pack()
    assert pack["type"] == "redteam"
    assert find_forbidden_keys(pack) == []


def test_metrics_generated(tmp_path: Path) -> None:
    init_layout(tmp_path)
    run = run_suite(generate_suite("github-mcp-ci"), mode="fixture")
    save_latest(tmp_path, "run-results.json", run)
    save_latest(tmp_path, "evaluation.json", evaluate_run(run))
    save_record(tmp_path, "runs", "r1", run)
    metrics = build_metrics(tmp_path)
    assert metrics["mode"] == "local_demo"
    for field in METRIC_FIELDS:
        assert field in metrics["metrics"]
    assert metrics_are_safe(metrics)


def test_metrics_report_labeled_demo(tmp_path: Path) -> None:
    init_layout(tmp_path)
    report = build_report(build_metrics(tmp_path))
    assert "local/demo" in report.lower()
    assert find_forbidden_keys({"x": "ok"}) == []
