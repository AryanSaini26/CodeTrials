from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

import codetrials.cli as cli
from codetrials.cli import app
from codetrials.underwriting import (
    UNDERWRITING_DIRECTORIES,
    UNDERWRITING_PROFILES,
    UnderwritingWorkspace,
    all_reason_codes,
    check_underwriting_public_artifact_tree,
    overall_status,
    underwriting_readiness,
)


def test_underwriting_reason_codes_cover_phase_two_failures() -> None:
    codes = all_reason_codes()

    required = {
        "UNDERWRITING_INVALID_SUBMISSION",
        "UNDERWRITING_SCOPE_MISMATCH",
        "UNDERWRITING_EVIDENCE_MISSING",
        "UNDERWRITING_EVIDENCE_STALE",
        "UNDERWRITING_EVIDENCE_CONFLICTING",
        "UNDERWRITING_TEST_RECORD_INVALID",
        "UNDERWRITING_EXPOSURE_INCOMPLETE",
        "UNDERWRITING_INCIDENT_HISTORY_INCOMPLETE",
        "UNDERWRITING_DEPENDENCY_UNKNOWN",
        "UNDERWRITING_APPETITE_MISMATCH",
        "UNDERWRITING_CONDITION_REQUIRED",
        "UNDERWRITING_UNDERWRITER_REFERRAL",
        "UNDERWRITING_PORTFOLIO_CONCENTRATION",
        "UNDERWRITING_COVENANT_BREACH",
        "UNDERWRITING_RENEWAL_REEVALUATION",
        "UNDERWRITING_CONSENT_MISSING",
        "UNDERWRITING_CONTRIBUTION_BLOCKED",
        "UNDERWRITING_INSURANCE_DECISION_PROHIBITED",
    }

    assert required <= set(codes)
    assert len(codes) == len(set(codes))


def test_underwriting_workspace_init_is_idempotent_and_private_gitignored(
    tmp_path: Path,
) -> None:
    workspace = UnderwritingWorkspace(tmp_path)

    first = workspace.init(profile="fixture")
    second = workspace.init(profile="broker-review")

    assert first.initialized
    assert second.initialized
    assert second.profile == "broker-review"
    assert set(second.directories_present) == set(UNDERWRITING_DIRECTORIES)
    assert "broker-review" in UNDERWRITING_PROFILES
    assert (tmp_path / ".codetrials" / "underwriting" / "private" / ".gitignore").read_text(
        encoding="utf-8"
    ) == "*\n!.gitignore\n"
    config = json.loads(
        (
            tmp_path
            / ".codetrials"
            / "underwriting"
            / "config"
            / "underwriting-config.json"
        ).read_text(encoding="utf-8")
    )
    assert config["production_enabled"] is False


def test_underwriting_workspace_rejects_path_traversal_and_symlink_escape(
    tmp_path: Path,
) -> None:
    workspace = UnderwritingWorkspace(tmp_path)
    workspace.init()

    with pytest.raises(ValueError, match="escapes"):
        workspace.safe_child("../escape")

    symlink = tmp_path / ".codetrials" / "underwriting" / "latest" / "link"
    symlink.symlink_to(tmp_path)
    with pytest.raises(ValueError, match="symlink"):
        workspace.safe_child("latest/link/out.json")


def test_underwriting_clean_is_confirmation_bound(tmp_path: Path) -> None:
    workspace = UnderwritingWorkspace(tmp_path)
    workspace.init()
    private_marker = tmp_path / ".codetrials" / "underwriting" / "private" / "field-notes.txt"
    latest_marker = tmp_path / ".codetrials" / "underwriting" / "latest" / "summary.json"
    private_marker.write_text("private notes", encoding="utf-8")
    latest_marker.write_text("{}", encoding="utf-8")

    dry_run = workspace.clean(dry_run=True)
    skipped = workspace.clean()

    assert dry_run["decision"] == "dry_run"
    assert skipped["decision"] == "skipped"
    assert private_marker.is_file()
    assert latest_marker.is_file()

    cleaned = workspace.clean(confirm=True)
    assert cleaned["decision"] == "cleaned"
    assert not private_marker.exists()
    assert not latest_marker.exists()
    assert (tmp_path / ".codetrials" / "underwriting" / "private" / ".gitignore").is_file()


def test_retention_preview_and_confirmed_participant_deletion(tmp_path: Path) -> None:
    workspace = UnderwritingWorkspace(tmp_path)
    workspace.init()
    participant_file = workspace.safe_child("submissions/participant-anon-001.json")
    participant_dir = workspace.safe_child("private/participant-anon-001")
    participant_dir.mkdir(parents=True)
    participant_file.write_text(
        json.dumps({"schema_version": "4.7", "participant_id": "participant-anon-001"}),
        encoding="utf-8",
    )
    (participant_dir / "notes.txt").write_text("private", encoding="utf-8")

    assert workspace.retention_preview()["decision"] == "preview_only"
    skipped = workspace.delete_participant("participant-anon-001")
    assert skipped["decision"] == "skipped"
    assert participant_file.exists()

    deleted = workspace.delete_participant("participant-anon-001", confirm=True)
    assert deleted["decision"] == "deleted"
    assert not participant_file.exists()
    assert not participant_dir.exists()
    assert (workspace.root / "private" / ".gitignore").is_file()

    with pytest.raises(ValueError, match="participant"):
        workspace.delete_participant("../bad", confirm=True)


def test_underwriting_privacy_scan_ignores_private_workspace(tmp_path: Path) -> None:
    workspace = UnderwritingWorkspace(tmp_path)
    workspace.init()
    workspace.write_public_json(
        "reports/safe.json",
        {"schema_version": "4.7", "status": "refer_to_underwriter"},
    )
    (workspace.root / "private" / "notes.json").write_text(
        json.dumps({"email": "private@example.invalid"}),
        encoding="utf-8",
    )

    assert check_underwriting_public_artifact_tree(workspace.root).status == "passed"
    (workspace.root / "reports" / "bad.json").write_text(
        json.dumps({"claim": "CodeTrials can bind coverage"}),
        encoding="utf-8",
    )
    assert check_underwriting_public_artifact_tree(workspace.root).status == "failed"


def test_underwriting_readiness_keeps_human_commercial_state_separate(
    tmp_path: Path,
) -> None:
    docs = tmp_path / "docs" / "v4.7"
    docs.mkdir(parents=True)
    for name in (
        "regulated-activity-boundary.md",
        "integration-map.md",
        "product-rfc.md",
        "north-star-demo.md",
    ):
        (docs / name).write_text("CodeTrials boundary", encoding="utf-8")

    checks = underwriting_readiness(tmp_path)
    status = overall_status(tmp_path, checks)

    assert status == "technically_ready"
    assert any(check.name.startswith("commercial (human)") for check in checks)


def test_underwriting_cli_lifecycle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "_repo_root", lambda: tmp_path)
    docs = tmp_path / "docs" / "v4.7"
    docs.mkdir(parents=True)
    for name in (
        "regulated-activity-boundary.md",
        "integration-map.md",
        "product-rfc.md",
        "north-star-demo.md",
    ):
        (docs / name).write_text("CodeTrials boundary", encoding="utf-8")
    runner = CliRunner()

    init = runner.invoke(app, ["underwriting", "init", "--profile", "fixture"])
    assert init.exit_code == 0, init.output

    status = runner.invoke(app, ["underwriting", "status"])
    assert status.exit_code == 0, status.output
    assert "fixture" in status.output

    doctor = runner.invoke(app, ["underwriting", "doctor"])
    assert doctor.exit_code == 0, doctor.output

    reasons = runner.invoke(app, ["underwriting", "reasons"])
    assert reasons.exit_code == 0, reasons.output
    assert "UNDERWRITING_INVALID_SUBMISSION" in reasons.output

    boundaries = runner.invoke(app, ["underwriting", "boundaries"])
    assert boundaries.exit_code == 0, boundaries.output
    assert "quote_coverage" in boundaries.output

    privacy = runner.invoke(app, ["underwriting", "privacy-check"])
    assert privacy.exit_code == 0, privacy.output

    preview = runner.invoke(app, ["underwriting", "readiness", "preview"])
    assert preview.exit_code == 0, preview.output
    assert "Underwriting readiness preview" in preview.output

    v47 = runner.invoke(app, ["v4.7", "readiness"])
    assert v47.exit_code == 0, v47.output
    assert "CodeTrials v4.7 underwriting readiness" in v47.output

    demo = runner.invoke(
        app,
        [
            "underwriting",
            "demo",
            "run",
            "--scenario",
            "broker-evaluates-coding-agent",
        ],
    )
    assert demo.exit_code == 0, demo.output
    assert "refer_to_underwriter" in demo.output

    clean = runner.invoke(app, ["underwriting", "clean", "--dry-run"])
    assert clean.exit_code == 0, clean.output
    assert "dry_run" in clean.output
