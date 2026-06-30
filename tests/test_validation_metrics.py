# pyright: reportOperatorIssue=false
"""Tests for validation metrics (Phase 26)."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.auth import infer_auth_model
from codetrials.appsec_twin.discover import discover_surface
from codetrials.appsec_twin.store import init_layout as twin_init
from codetrials.appsec_twin.store import save_latest
from codetrials.validation.campaign import generate_by_category
from codetrials.validation.metrics import METRICS, compute_metrics, metrics_report_html
from codetrials.validation.runner import run_campaign
from codetrials.validation.store import init_layout, save_record

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    twin_init(tmp_path)
    save_latest(tmp_path, "surface.json", discover_surface(_FIX / "fastapi-app").to_dict())
    save_latest(tmp_path, "auth-model.json", infer_auth_model(_FIX / "fastapi-app").to_dict())
    init_layout(tmp_path)
    campaign = generate_by_category("twin_x", "idor")
    save_record(tmp_path, "campaigns", campaign.campaign_id, campaign.to_dict())
    result = run_campaign(tmp_path, campaign)
    save_record(tmp_path, "runs", result.run_id, result.to_dict())
    return tmp_path


def test_metrics_from_real_data(tmp_path: Path) -> None:
    metrics = compute_metrics(_repo(tmp_path))
    assert metrics["twins_created"] == 1
    assert metrics["routes_discovered"] >= 1
    assert metrics["auth_boundaries_detected"] >= 1
    assert metrics["campaigns_generated"] >= 1
    assert metrics["findings_validated_exploitable"] >= 1


def test_no_fabricated_business_metrics(tmp_path: Path) -> None:
    metrics = compute_metrics(_repo(tmp_path))
    assert metrics["_source"] == "real local data"
    # No fabricated business *metric keys* (the disclaimer text may mention revenue).
    keys = {k.lower() for k in metrics}
    for fake in ("revenue_usd", "arr", "customers_count", "mrr", "users_count"):
        assert fake not in keys
    assert "No customer, user, or revenue metrics" in str(metrics["_note"])


def test_metric_vocabulary() -> None:
    assert "findings_validated_exploitable" in METRICS
    assert "security_regressions_blocked" in METRICS


def test_report(tmp_path: Path) -> None:
    html = metrics_report_html(compute_metrics(_repo(tmp_path)))
    assert "validation metrics" in html
    assert "No customer" in html
