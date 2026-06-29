"""Tests for auth/IDOR validation (Phase 12)."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.auth import infer_auth_model
from codetrials.appsec_twin.store import init_layout, save_latest
from codetrials.validation.category_run import category_report_html, run_category

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def _repo(tmp_path: Path, app: str = "fastapi-app") -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    save_latest(tmp_path, "auth-model.json", infer_auth_model(_FIX / app).to_dict())
    return tmp_path


def test_idor_validated_for_vulnerable_fixture(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    result = run_category(repo, "broken_access_control")
    assert result.validated
    assert any(r.reason_code == "IDOR_VALIDATED" for r in result.results)


def test_admin_route_access_validated(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    result = run_category(repo, "broken_access_control")
    # The flask/fastapi fixtures expose admin and unknown-role routes -> AUTH_BYPASS.
    assert any(r.reason_code in ("AUTH_BYPASS_VALIDATED", "IDOR_VALIDATED")
               for r in result.results)


def test_secure_fixture_not_reproduced(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    save_latest(tmp_path, "auth-model.json", {
        "auth_model_id": "ctauth_s", "auth_mechanisms": ["jwt"], "roles": ["user"],
        "route_auth": [{"route_id": "r", "required_role": "user",
                        "ownership_check": "present", "confidence": "high"}],
        "limitations": [],
    })
    result = run_category(tmp_path, "idor")
    assert not result.validated


def test_report_generated_and_safe(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    result = run_category(repo, "broken_access_control")
    html = category_report_html("broken_access_control", result)
    assert "Broken access control" in html
    assert "/admin/" not in html
    assert "Local-twin-only" in html
