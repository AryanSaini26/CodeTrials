"""Tests for validation -> remediation integration (Phase 21)."""

from __future__ import annotations

from pathlib import Path

from codetrials.appsec_twin.auth import infer_auth_model
from codetrials.appsec_twin.compose import compose_twin
from codetrials.appsec_twin.store import init_layout, save_latest
from codetrials.validation.campaign import generate_by_category
from codetrials.validation.remediation_link import (
    run_validation_remediation,
    validated_finding,
    validation_proof_link,
)
from codetrials.validation.runner import run_campaign
from codetrials.validation.store import save_record

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "appsec"


def _repo_with_validated_run(tmp_path: Path) -> Path:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    save_latest(tmp_path, "auth-model.json", infer_auth_model(_FIX / "fastapi-app").to_dict())
    compose_twin(tmp_path)
    campaign = generate_by_category("twin_x", "idor")
    save_record(tmp_path, "campaigns", campaign.campaign_id, campaign.to_dict())
    result = run_campaign(tmp_path, campaign)
    save_record(tmp_path, "runs", result.run_id, result.to_dict())
    return tmp_path


def test_validated_finding_created(tmp_path: Path) -> None:
    repo = _repo_with_validated_run(tmp_path)
    finding = validated_finding(repo)
    assert finding is not None
    assert finding.category == "auth"  # IDOR -> auth remediation


def test_remediation_runs_from_validation(tmp_path: Path) -> None:
    repo = _repo_with_validated_run(tmp_path)
    outcome = run_validation_remediation(repo)
    assert outcome is not None
    _, result = outcome
    assert result.decision in ("verified_fix", "requires_approval", "not_fixed")


def test_proof_link(tmp_path: Path) -> None:
    repo = _repo_with_validated_run(tmp_path)
    link = validation_proof_link(repo)
    assert link["validation_proof_hash"]
    assert link["decision"] == "validated_exploitable"


def test_no_validated_findings(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    init_layout(tmp_path)
    save_latest(tmp_path, "auth-model.json", {
        "auth_model_id": "ctauth_s", "auth_mechanisms": ["jwt"], "roles": ["user"],
        "route_auth": [{"route_id": "r", "required_role": "user",
                        "ownership_check": "present", "confidence": "high"}],
        "limitations": [],
    })
    campaign = generate_by_category("twin_x", "idor")
    result = run_campaign(tmp_path, campaign)
    save_record(tmp_path, "runs", result.run_id, result.to_dict())
    assert validated_finding(tmp_path) is None
