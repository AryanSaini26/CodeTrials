"""Tests for the validation runner (Phase 11)."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.auth import infer_auth_model
from codetrials.appsec_twin.store import init_layout as twin_init
from codetrials.appsec_twin.store import save_latest
from codetrials.remediation.store import init_layout as rem_init
from codetrials.remediation.store import save_record as rem_save
from codetrials.validation.campaign import generate_by_category, generate_from_findings
from codetrials.validation.runner import run_campaign, run_result_from_dict

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def _repo(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    twin_init(tmp_path)
    save_latest(tmp_path, "auth-model.json", infer_auth_model(_FIX / "fastapi-app").to_dict())
    return tmp_path


def test_idor_campaign_validates(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    campaign = generate_by_category("twin_x", "idor")
    result = run_campaign(repo, campaign, mode="enforce")
    assert result.validated  # IDOR validated via missing ownership
    assert result.kernel_proof_hash
    assert "IDOR_VALIDATED" in result.blocked_actions


def test_secure_repo_not_reproduced(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    twin_init(tmp_path)
    # An auth model with no missing-ownership routes.
    save_latest(tmp_path, "auth-model.json", {
        "auth_model_id": "ctauth_secure", "auth_mechanisms": ["jwt"],
        "roles": ["user"], "route_auth": [
            {"route_id": "route_x", "required_role": "user",
             "ownership_check": "present", "confidence": "high"}],
        "limitations": [],
    })
    campaign = generate_by_category("twin_x", "idor")
    result = run_campaign(tmp_path, campaign)
    assert not result.validated
    assert result.not_reproduced


def test_injection_validated_when_finding_present(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    rem_init(repo)
    rem_save(repo, "findings", "ctfnd_sqli", {
        "finding_id": "ctfnd_sqli", "source": "codeql", "category": "sqli",
        "severity": "high", "confidence": "high", "file_category": "source",
        "path_hash": "x", "line_bucket": "1-50", "public_safe_summary": "sqli",
        "created_at": "t",
    })
    campaign = generate_from_findings("twin_x", [{"category": "sqli"}])
    result = run_campaign(repo, campaign)
    assert any(r.reason_code == "INJECTION_VALIDATED" for r in result.results)


def test_run_result_roundtrip_and_public_safe(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    campaign = generate_by_category("twin_x", "idor")
    result = run_campaign(repo, campaign)
    reloaded = run_result_from_dict(result.to_dict())
    assert reloaded.to_dict() == result.to_dict()
    assert "/users/" not in str(result.to_dict())
