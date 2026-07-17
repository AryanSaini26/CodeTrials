# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 1: commercial proof sprint and feature-freeze gate."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.proof_sprint import (
    CommercialStateRecord,
    FeatureFreezeRequest,
    commercial_state_order,
    commercial_validation_failure_reasons,
    evaluate_feature_request,
    feature_request_template,
    init_proof_sprint,
    load_state,
    proof_sprint_doctor,
    transition_state,
)

runner = CliRunner()
_REPO = Path(__file__).resolve().parents[1]


def test_proof_sprint_init_creates_private_workspace_and_source_free_state(tmp_path: Path) -> None:
    status = init_proof_sprint(tmp_path)

    assert status["schema_version"] == "4.4.1"
    assert status["commercially_proven"] is False
    assert (tmp_path / ".codetrials/commercial/private/target-list.csv").is_file()
    assert (tmp_path / ".codetrials/commercial/private/call-notes").is_dir()
    state = load_state(tmp_path)
    assert state.state == "technically_ready"
    assert state.evidence_kind == "technical_check"


def test_doctor_reports_initialized_layout_without_reading_private_content(tmp_path: Path) -> None:
    init_proof_sprint(tmp_path)
    checks = proof_sprint_doctor(tmp_path)

    assert checks
    assert {check.status for check in checks} == {"ok"}
    assert any(check.name == "private proposals" for check in checks)


def test_human_states_cannot_be_advanced_by_technical_checks(tmp_path: Path) -> None:
    init_proof_sprint(tmp_path)

    with pytest.raises(ValueError, match="technical checks cannot advance"):
        transition_state(
            tmp_path,
            state="outreach_in_progress",
            evidence_kind="technical_check",
            evidence_summary="templates generated",
        )

    record = transition_state(
        tmp_path,
        state="outreach_in_progress",
        evidence_kind="observed_field_evidence",
        evidence_summary="outreach started",
    )
    assert record.state == "outreach_in_progress"


def test_commercially_proven_requires_annual_contract_state(tmp_path: Path) -> None:
    init_proof_sprint(tmp_path)

    with pytest.raises(ValueError, match="annual-contract-proposed"):
        transition_state(
            tmp_path,
            state="commercially_proven",
            evidence_kind="observed_field_evidence",
            evidence_summary="annual decision recorded",
        )


def test_state_order_and_failure_reasons_include_required_states() -> None:
    assert commercial_state_order() == (
        "technically_ready",
        "launch_assets_ready",
        "outreach_in_progress",
        "qualified_problem_found",
        "paid_pilot_proposed",
        "paid_pilot_signed",
        "paid_pilot_in_progress",
        "paid_pilot_completed",
        "annual_contract_proposed",
        "commercially_proven",
        "commercial_validation_failed",
    )
    assert "no_prospect_will_sign_paid_pilot" in commercial_validation_failure_reasons()


def test_feature_freeze_blocks_without_qualified_approved_account() -> None:
    request = FeatureFreezeRequest(
        requesting_account="acct-alpha",
        current_pipeline_stage="contacted",
        blocked_pilot_step="pilot provisioning",
        contract_value_hypothesis="unknown",
        existing_workaround="manual operator review",
        reason_current_platform_cannot_solve="missing reusable adapter boundary",
        security_effect="reduces manual permit review",
        approval_status="unreviewed",
    )

    decision = evaluate_feature_request(request)

    assert decision.decision == "feature_blocked"
    assert "FEATURE_REQUIRES_QUALIFIED_OR_LATER_ACCOUNT" in decision.reason_codes
    assert "FEATURE_REQUIRES_APPROVAL" in decision.reason_codes


def test_feature_freeze_allows_approved_qualified_security_relevant_exception() -> None:
    request = FeatureFreezeRequest(
        requesting_account="acct-alpha",
        current_pipeline_stage="pilot_candidate",
        blocked_pilot_step="signal receiver onboarding",
        contract_value_hypothesis="design_partner_band",
        existing_workaround="manual operator review",
        reason_current_platform_cannot_solve="missing reusable adapter boundary",
        security_effect="reduces manual permit review",
        approval_status="approved",
    )

    decision = evaluate_feature_request(request)

    assert decision.decision == "feature_allowed"
    assert decision.reason_codes == ["FEATURE_FREEZE_EXCEPTION_APPROVED"]


def test_feature_request_template_is_public_safe() -> None:
    template = feature_request_template()

    assert template["requesting_account"] == "acct-example"
    assert template["approval_status"] == "unreviewed"
    assert "real names" in str(template["note"])


def test_public_state_rejects_private_shape() -> None:
    with pytest.raises(ValueError, match="source-free"):
        CommercialStateRecord(
            evidence_summary="email owner@example.com",
        )


def test_cli_proof_sprint_and_feature_freeze(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(_REPO)

    init_result = runner.invoke(app, ["commercial", "proof-sprint", "init"])
    assert init_result.exit_code == 0, init_result.output
    assert "technically_ready" in init_result.output

    doctor = runner.invoke(app, ["commercial", "proof-sprint", "doctor"])
    assert doctor.exit_code == 0, doctor.output
    assert "Commercial proof-sprint doctor" in doctor.output

    status = runner.invoke(app, ["commercial", "proof-sprint", "status"])
    assert status.exit_code == 0, status.output
    assert "commercially_proven" in status.output

    request_path = tmp_path / "feature-request.json"
    template = runner.invoke(
        app,
        ["commercial", "feature-freeze", "template", "--out", str(request_path)],
    )
    assert template.exit_code == 0, template.output
    payload = json.loads(request_path.read_text(encoding="utf-8"))
    payload["approval_status"] = "approved"
    request_path.write_text(json.dumps(payload), encoding="utf-8")

    allowed = runner.invoke(app, ["commercial", "feature-freeze", "check", str(request_path)])
    assert allowed.exit_code == 0, allowed.output
    assert "feature_allowed" in allowed.output


def test_cli_feature_freeze_blocks_unapproved_request(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(_REPO)
    request_path = tmp_path / "feature-request.json"
    request_path.write_text(
        json.dumps(feature_request_template(), indent=2, sort_keys=True),
        encoding="utf-8",
    )

    result = runner.invoke(app, ["commercial", "feature-freeze", "check", str(request_path)])

    assert result.exit_code == 1
    assert "feature_blocked" in result.output
