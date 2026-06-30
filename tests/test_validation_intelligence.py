# pyright: reportOperatorIssue=false
"""Tests for validation Intelligence integration (Phase 25). Privacy-focused."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.auth import infer_auth_model
from codetrials.appsec_twin.store import init_layout as twin_init
from codetrials.appsec_twin.store import save_latest
from codetrials.validation.campaign import generate_by_category
from codetrials.validation.intelligence_link import (
    AGGREGATE_FIELDS,
    build_validation_advisories,
    contribution_is_aggregate_only,
    validation_contribution_buckets,
    validation_policy_pack,
)
from codetrials.validation.runner import run_campaign
from codetrials.validation.store import init_layout, save_record

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    twin_init(tmp_path)
    save_latest(tmp_path, "auth-model.json", infer_auth_model(_FIX / "fastapi-app").to_dict())
    init_layout(tmp_path)
    result = run_campaign(tmp_path, generate_by_category("twin_x", "idor"))
    save_record(tmp_path, "runs", result.run_id, result.to_dict())
    return tmp_path


def test_buckets_aggregate_only(tmp_path: Path) -> None:
    buckets = validation_contribution_buckets(_repo(tmp_path))
    assert contribution_is_aggregate_only(buckets)
    assert buckets["validation_category_bucket"]


def test_no_raw_data_contributed(tmp_path: Path) -> None:
    blob = str(validation_contribution_buckets(_repo(tmp_path)))
    assert "/users/" not in blob
    assert "ctvalrun_" not in blob
    assert "route_" not in blob  # no route ids


def test_advisories() -> None:
    validated = build_validation_advisories([{"category": "idor", "status": "validated"}])
    assert validated and validated[0]["severity"] == "high"
    none = build_validation_advisories([{"category": "idor", "status": "not_reproduced"}])
    assert none[0]["severity"] == "info"


def test_policy_pack() -> None:
    pack = validation_policy_pack()
    assert pack["type"] == "validation"
    assert "IDOR_VALIDATED" in pack["blocks"]


def test_aggregate_fields() -> None:
    assert "validation_category_bucket" in AGGREGATE_FIELDS
    assert "regression_status_bucket" in AGGREGATE_FIELDS
