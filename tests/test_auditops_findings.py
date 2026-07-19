from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import codetrials.cli as cli
from codetrials.auditops.findings import (
    approve_exception,
    build_remediation_plan,
    create_finding,
    material_risk_signals,
    verify_remediation_evidence,
)
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.auditops.review import build_default_reviewer_roster, sign_reviewer_judgment
from codetrials.cli import app


def _finding() -> dict[str, object]:
    return create_finding(
        control_id="ctl-secrets",
        test_id="test-secrets",
        evidence_hash="hash-fixture-evidence",
        severity="high",
        due_date="2026-01-01",
    ).to_public_dict()


def test_create_finding_is_explainable_and_source_free() -> None:
    finding = create_finding(
        control_id="ctl-mcp",
        test_id="test-mcp",
        evidence_hash="hash-fixture-evidence",
        severity="medium",
        due_date="2030-01-01",
    )

    assert finding.status == "open"
    assert finding.severity_reason
    assert finding.finding_hash
    assert "AUDITOPS_FINDING_OPEN" in finding.reason_codes
    assert_auditops_public_artifact(finding.to_public_dict(), source="finding.json")


def test_exception_requires_signed_approve_exception_judgment() -> None:
    assignment = build_default_reviewer_roster().assignments[2]
    bad = sign_reviewer_judgment(
        assignment=assignment,
        judgment="accept_test_result",
        target_ref="finding-fixture",
    )
    good = sign_reviewer_judgment(
        assignment=assignment,
        judgment="approve_exception",
        target_ref="finding-fixture",
    )

    with pytest.raises(ValueError, match="approve_exception reviewer judgment"):
        approve_exception(
            _finding(),
            reviewer_judgment=bad,
            business_justification_category="time_bound_business_need",
            risk_owner_ref="risk-owner-fixture",
            compensating_control_category="manual_review",
            expiry_date="2030-01-01",
        )

    exception = approve_exception(
        _finding(),
        reviewer_judgment=good,
        business_justification_category="time_bound_business_need",
        risk_owner_ref="risk-owner-fixture",
        compensating_control_category="manual_review",
        expiry_date="2030-01-01",
    )
    assert exception.status == "approved"
    assert exception.buyer_visible is True
    assert exception.re_test_required is True
    assert_auditops_public_artifact(exception.to_public_dict(), source="exception.json")


def test_remediation_evidence_cannot_close_on_text_claim_only() -> None:
    plan = build_remediation_plan(_finding(), target_date="2030-01-01")

    rejected = verify_remediation_evidence(plan, evidence_hash=None, text_claim_only=True)
    verified = verify_remediation_evidence(plan, evidence_hash="hash-remediation-evidence")

    assert rejected.verification_status == "rejected_text_only"
    assert rejected.closure_allowed is False
    assert verified.verification_status == "verified"
    assert verified.closure_allowed is True
    assert plan.re_test_ids == ["test-secrets"]


def test_material_risk_signals_include_overdue_and_high_risk() -> None:
    signals = material_risk_signals([_finding()], today="2026-07-18")
    categories = {signal.signal_category for signal in signals}

    assert categories == {"material_risk", "overdue"}
    assert all("affected_buyers" in signal.recipient_categories for signal in signals)


def test_auditops_findings_cli_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    runner = CliRunner()

    finding = runner.invoke(
        app,
        [
            "auditops",
            "finding",
            "create",
            "--control",
            "ctl-secrets",
            "--test",
            "test-secrets",
            "--evidence-hash",
            "hash-fixture-evidence",
            "--severity",
            "high",
            "--due-date",
            "2026-01-01",
        ],
    )
    roster = runner.invoke(app, ["auditops", "review", "assign"])
    judgment = runner.invoke(
        app,
        [
            "auditops",
            "review",
            "judge",
            "--judgment",
            "approve_exception",
            "--target",
            "finding-fixture",
        ],
    )
    exception = runner.invoke(app, ["auditops", "exception", "approve"])
    remediation = runner.invoke(app, ["auditops", "remediation", "plan"])
    text_only = runner.invoke(
        app,
        ["auditops", "remediation", "verify", "--text-claim-only"],
    )
    verified = runner.invoke(
        app,
        [
            "auditops",
            "remediation",
            "verify",
            "--evidence-hash",
            "hash-remediation-evidence",
        ],
    )
    signals = runner.invoke(app, ["auditops", "finding", "signals", "--today", "2026-07-18"])

    assert finding.exit_code == 0, finding.output
    assert roster.exit_code == 0, roster.output
    assert judgment.exit_code == 0, judgment.output
    assert exception.exit_code == 0, exception.output
    assert remediation.exit_code == 0, remediation.output
    assert text_only.exit_code == 0, text_only.output
    assert verified.exit_code == 0, verified.output
    assert signals.exit_code == 0, signals.output

    verification = json.loads(
        (
            tmp_path
            / ".codetrials"
            / "auditops"
            / "latest"
            / "remediation-verification.json"
        ).read_text(encoding="utf-8")
    )
    signal_payload = json.loads(
        (
            tmp_path
            / ".codetrials"
            / "auditops"
            / "latest"
            / "finding-signals.json"
        ).read_text(encoding="utf-8")
    )
    assert verification["closure_allowed"] is True
    assert {signal["signal_category"] for signal in signal_payload} == {
        "material_risk",
        "overdue",
    }
