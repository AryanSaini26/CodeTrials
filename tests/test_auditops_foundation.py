from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

import codetrials.cli as cli
from codetrials.auditops.commercial import (
    AuditOpsCommercialEvidence,
    AuditOpsFeatureMapping,
    authority_boundary,
    evaluate_commercial_state,
    evaluate_feature_mapping,
)
from codetrials.auditops.privacy import (
    assert_auditops_public_artifact,
    check_public_artifact_tree,
)
from codetrials.auditops.reasons import all_reason_codes
from codetrials.auditops.storage import AUDITOPS_DIRECTORIES, AuditOpsWorkspace
from codetrials.cli import app
from codetrials.release.v4_6 import overall_status, v4_6_readiness


def test_reason_codes_include_required_auditops_failures() -> None:
    codes = all_reason_codes()

    assert "AUDITOPS_REVIEWER_MISSING" in codes
    assert "AUDITOPS_PRIVATE_WORKSPACE_GITIGNORED" in codes
    assert "AUDITOPS_CERTIFICATION_OVERCLAIM_REJECTED" in codes
    assert "AUDITOPS_INSURANCE_OVERCLAIM_REJECTED" in codes
    assert len(codes) == len(set(codes))


def test_authority_boundary_is_source_free_and_limited() -> None:
    boundary = authority_boundary()
    must_not_do = cast("list[str]", boundary["must_not_do"])

    assert "issue_certifications" in must_not_do
    assert "price_or_bind_insurance" in must_not_do
    assert_auditops_public_artifact(boundary, source="authority.json")


def test_workspace_init_is_idempotent_and_private_gitignored(tmp_path: Path) -> None:
    workspace = AuditOpsWorkspace(tmp_path)

    first = workspace.init(profile="fixture")
    second = workspace.init(profile="vendor-readiness")

    assert first.initialized
    assert second.initialized
    assert second.profile == "vendor-readiness"
    assert set(second.directories_present) == set(AUDITOPS_DIRECTORIES)
    assert (tmp_path / ".codetrials" / "auditops" / "private" / ".gitignore").read_text(
        encoding="utf-8"
    ) == "*\n!.gitignore\n"


def test_workspace_rejects_path_traversal_and_symlink_escape(tmp_path: Path) -> None:
    workspace = AuditOpsWorkspace(tmp_path)
    workspace.init()

    with pytest.raises(ValueError, match="escapes"):
        workspace.safe_child("../escape")

    symlink = tmp_path / ".codetrials" / "auditops" / "latest" / "link"
    symlink.symlink_to(tmp_path)

    with pytest.raises(ValueError, match="symlink"):
        workspace.safe_child("latest/link/out.json")


def test_workspace_clean_is_confirmation_bound(tmp_path: Path) -> None:
    workspace = AuditOpsWorkspace(tmp_path)
    workspace.init()
    private_marker = tmp_path / ".codetrials" / "auditops" / "private" / "field-notes.txt"
    private_marker.write_text("private notes", encoding="utf-8")

    dry_run = workspace.clean(dry_run=True)
    skipped = workspace.clean()

    assert dry_run["decision"] == "dry_run"
    assert skipped["decision"] == "skipped"
    assert private_marker.is_file()

    cleaned = workspace.clean(confirm=True)
    assert cleaned["decision"] == "cleaned"
    assert not private_marker.exists()
    assert (tmp_path / ".codetrials" / "auditops" / "private" / ".gitignore").is_file()


def test_privacy_guard_rejects_private_values_and_authority_overclaims(tmp_path: Path) -> None:
    assert_auditops_public_artifact(
        {
            "schema_version": "4.6",
            "engagement_id": "eng-001",
            "capability_category": "coding-agent",
            "result_status": "not_tested",
            "reason_codes": ["AUDITOPS_REVIEWER_MISSING"],
        },
        source="safe.json",
    )

    for payload in (
        {"email": "reviewer@example.invalid"},
        {"repo_name": "private/repo"},
        {"claim": "AIUC-1 certified"},
        {"token": "ghp_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
    ):
        with pytest.raises(ValueError):
            assert_auditops_public_artifact(payload, source="bad.json")

    public = tmp_path / "public"
    (public / "private").mkdir(parents=True)
    (public / "safe.json").write_text(json.dumps({"schema_version": "4.6"}), encoding="utf-8")
    (public / "private" / "notes.json").write_text(
        json.dumps({"email": "reviewer@example.invalid"}),
        encoding="utf-8",
    )
    assert check_public_artifact_tree(public).status == "passed"

    (public / "bad.json").write_text(
        json.dumps({"claim": "insurance accepted"}),
        encoding="utf-8",
    )
    check = check_public_artifact_tree(public)
    assert check.status == "failed"
    assert check.violations[0].reason_code == "AUDITOPS_PUBLIC_PRIVACY_VIOLATION"


def test_commercial_gate_never_advances_from_technical_completion() -> None:
    empty = evaluate_commercial_state(AuditOpsCommercialEvidence())

    assert empty.state == "fixture_research"
    assert empty.technical_completion_can_advance_state is False
    assert "five AI assurance" in empty.next_human_action

    proven = evaluate_commercial_state(
        AuditOpsCommercialEvidence(
            auditor_or_consultancy_interviews=5,
            vendor_interviews=5,
            qualified_assurance_partner=True,
            qualified_vendor=True,
            signed_readiness_assessment=True,
            payment_commitment=True,
            assessment_started=True,
            assessment_completed=True,
            retest_completed=True,
            partner_workspace_proposal=True,
            recurring_contract_decision=True,
            second_qualified_opportunity=True,
        )
    )
    assert proven.state == "commercially_proven"


def test_feature_mapping_deferred_without_reviewed_scope() -> None:
    deferred = evaluate_feature_mapping(
        AuditOpsFeatureMapping(feature_id="auditops-extra-widget", mapping_kind="none")
    )
    allowed = evaluate_feature_mapping(
        AuditOpsFeatureMapping(
            feature_id="auditops-reviewer-queue",
            mapping_kind="reviewer_workflow",
            mapped_category="review",
            approval_status="approved",
        )
    )

    assert deferred["decision"] == "deferred_by_scope"
    assert allowed["decision"] == "feature_allowed"


def test_auditops_cli_lifecycle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    runner = CliRunner()

    init = runner.invoke(app, ["auditops", "init", "--profile", "fixture"])
    assert init.exit_code == 0, init.output

    status = runner.invoke(app, ["auditops", "status"])
    assert status.exit_code == 0, status.output
    assert "fixture" in status.output

    doctor = runner.invoke(app, ["auditops", "doctor"])
    assert doctor.exit_code == 0, doctor.output

    reasons = runner.invoke(app, ["auditops", "reasons"])
    assert reasons.exit_code == 0, reasons.output
    assert "AUDITOPS_REVIEWER_MISSING" in reasons.output

    preview = runner.invoke(app, ["auditops", "readiness", "preview"])
    assert preview.exit_code == 0, preview.output
    assert "AuditOps readiness preview" in preview.output

    authority = runner.invoke(app, ["auditops", "authority"])
    assert authority.exit_code == 0, authority.output
    assert "issue_certifications" in authority.output

    clean = runner.invoke(app, ["auditops", "clean", "--dry-run"])
    assert clean.exit_code == 0, clean.output
    assert "dry_run" in clean.output


def test_v4_6_readiness_is_technical_not_commercial_proof() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    checks = v4_6_readiness(repo_root)
    summary = {
        status: sum(1 for check in checks if check.status == status)
        for status in ("ok", "warn", "fail")
    }

    assert summary["fail"] == 0
    assert summary["warn"] >= 1
    assert overall_status(repo_root, checks) == "fixture_research"
