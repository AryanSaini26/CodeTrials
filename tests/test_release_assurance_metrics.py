"""Tests for release-assurance metrics (Phase 24)."""

from __future__ import annotations

from pathlib import Path

from codetrials.release_assurance.metrics import METRICS, compute_metrics, metrics_report_html
from codetrials.release_assurance.store import init_layout, save_record


def _seed(repo: Path) -> Path:
    init_layout(repo)
    save_record(repo, "releases", "ctrel_1", {
        "release_candidate_id": "ctrel_1", "change_type": "ai_generated"})
    save_record(repo, "releases", "ctgate_1", {
        "decision": "release_allowed_with_monitoring", "reason_codes": []})
    save_record(repo, "releases", "ctrollback_1", {"rollback_plan_id": "ctrollback_1"})
    save_record(repo, "outcomes", "ctout_1", {
        "decision": "release_outcome_unsafe", "rollback_required": True,
        "reason_codes": ["POST_RELEASE_SECURITY_REGRESSION"]})
    return repo


def test_metrics_from_real_data(tmp_path: Path) -> None:
    metrics = compute_metrics(_seed(tmp_path))
    assert metrics["release_candidates_evaluated"] == 1
    assert metrics["ai_generated_releases"] == 1
    assert metrics["release_allowed_with_monitoring"] == 1
    assert metrics["rollback_plans_generated"] == 1
    assert metrics["post_release_outcomes_unsafe"] == 1
    assert metrics["security_regression_blocks"] == 1


def test_no_fabricated_production_metrics(tmp_path: Path) -> None:
    metrics = compute_metrics(_seed(tmp_path))
    assert metrics["_source"] == "real local data"
    keys = {k.lower() for k in metrics}
    for fake in ("revenue_usd", "arr", "customers_count", "production_uptime"):
        assert fake not in keys
    assert "No production, customer, or revenue metrics" in str(metrics["_note"])


def test_metric_vocabulary() -> None:
    assert "release_candidates_evaluated" in METRICS
    assert "rollback_required" in METRICS


def test_report(tmp_path: Path) -> None:
    html = metrics_report_html(compute_metrics(_seed(tmp_path)))
    assert "release-assurance metrics" in html
    assert "No production" in html
