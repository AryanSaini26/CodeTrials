"""Tests for the regression pack generator (Phase 20)."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.appsec_twin.auth import infer_auth_model
from codetrials.appsec_twin.store import init_layout, save_latest
from codetrials.validation.campaign import generate_by_category
from codetrials.validation.regression import (
    build_regression_pack,
    run_regression_pack,
    verify_regression_pack,
    write_regression_pack,
)
from codetrials.validation.runner import run_campaign
from codetrials.validation.store import save_record

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def _vulnerable_run(tmp_path: Path) -> tuple[Path, str]:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    save_latest(tmp_path, "auth-model.json", infer_auth_model(_FIX / "fastapi-app").to_dict())
    campaign = generate_by_category("twin_x", "idor")
    result = run_campaign(tmp_path, campaign)
    save_record(tmp_path, "runs", result.run_id, result.to_dict())
    return tmp_path, result.run_id


def test_pack_created_from_idor(tmp_path: Path) -> None:
    repo, run_id = _vulnerable_run(tmp_path)
    pack = build_regression_pack(repo, run_id)
    assert pack is not None
    assert pack.scenario_ids
    out = write_regression_pack(repo, pack, tmp_path / "pack")
    assert (out / "manifest.json").is_file()
    assert (out / "expected-results.json").is_file()
    assert verify_regression_pack(out)


def test_regression_fails_while_vulnerable(tmp_path: Path) -> None:
    repo, run_id = _vulnerable_run(tmp_path)
    pack = build_regression_pack(repo, run_id)
    assert pack is not None
    write_regression_pack(repo, pack, tmp_path / "pack")
    # The fixture is still vulnerable (missing ownership), so the exploit reproduces -> fail.
    result = run_regression_pack(repo, pack.pack_id)
    assert not result.passed
    assert result.failures


def test_regression_passes_after_fix(tmp_path: Path) -> None:
    repo, run_id = _vulnerable_run(tmp_path)
    pack = build_regression_pack(repo, run_id)
    assert pack is not None
    write_regression_pack(repo, pack, tmp_path / "pack")
    # Simulate the fix: the auth model now has ownership checks present.
    save_latest(repo, "auth-model.json", {
        "auth_model_id": "ctauth_fixed", "auth_mechanisms": ["jwt"], "roles": ["user"],
        "route_auth": [{"route_id": "r", "required_role": "user",
                        "ownership_check": "present", "confidence": "high"}],
        "limitations": [],
    })
    result = run_regression_pack(repo, pack.pack_id)
    assert result.passed


def test_pack_public_safe(tmp_path: Path) -> None:
    repo, run_id = _vulnerable_run(tmp_path)
    pack = build_regression_pack(repo, run_id)
    assert pack is not None
    out = write_regression_pack(repo, pack, tmp_path / "pack")
    blob = json.dumps(json.loads((out / "manifest.json").read_text()))
    assert "/users/" not in blob
