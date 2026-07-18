# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 2: release and production-pilot hardening."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.privacy import assert_commercial_public_asset
from codetrials.commercial.production_pilot import (
    backup_and_deletion_plan,
    clean_machine_validation_plan,
    deployment_security_check,
    development_signing_check,
    fixture_signing_check,
    gcp_kms_reference_check,
    hardening_checks,
    phase2_hardening_summary,
    release_artifact_manifest,
    release_demo_package_manifest,
    release_notes,
    render_hardening_markdown,
    security_review_scope,
)

_REPO = Path(__file__).resolve().parents[1]
runner = CliRunner()


def test_release_notes_manifest_and_validation_plan_are_source_free() -> None:
    notes = release_notes()
    manifest = release_artifact_manifest(_REPO)
    validation = clean_machine_validation_plan()
    demo_manifest = release_demo_package_manifest()

    assert "Human approval required" in notes
    assert manifest["release"] == "v4.4.1"
    assets = cast("list[dict[str, object]]", manifest["assets"])
    commands = cast("list[str]", validation["commands"])
    assert all("sha256" in item or item.get("missing") is True for item in assets)
    assert validation["requires_release_artifact"] is True
    assert "uv sync --all-groups" in commands
    assert demo_manifest["contains_private_data"] is False
    assert_commercial_public_asset(manifest, source="manifest-test.json")


def test_production_mode_refuses_development_and_fixture_signers() -> None:
    development = development_signing_check()
    fixture = fixture_signing_check()

    assert development.allowed is False
    assert "PRODUCTION_REFUSES_DEVELOPMENT_SIGNER" in development.reason_codes
    assert fixture.allowed is False
    assert "PRODUCTION_REFUSES_FIXTURE_SIGNER" in fixture.reason_codes


def test_gcp_kms_reference_signs_without_exporting_private_key() -> None:
    result = gcp_kms_reference_check({"schema_version": "4.4.1", "event": "pilot_health"})

    assert result["provider"] == "google_cloud_kms"
    assert result["health"] is True
    assert result["signing_allowed"] is True
    assert result["signature_verified_offline"] is True
    assert result["private_key_exported"] is False
    public = result["public_material"]
    assert isinstance(public, dict)
    assert public["provisioning"] == "managed"
    assert public["key_version"] == "1"
    assert "public_key_hex" in public


def test_deployment_security_check_fails_closed_on_missing_requirement() -> None:
    ok = deployment_security_check()
    bad = deployment_security_check({"https_required": False})

    assert ok["status"] == "passed"
    assert bad["status"] == "failed"
    assert "https_required" in cast("list[str]", bad["failures"])
    assert "strict_transport_security" in cast("list[str]", ok["secure_headers"])


def test_backup_deletion_and_security_review_scopes() -> None:
    deletion = backup_and_deletion_plan()
    review = security_review_scope()

    assert "archive_decision_and_signal_receipts" in cast("list[str]", deletion["backup_steps"])
    assert "remove_key_references" in cast("list[str]", deletion["deletion_steps"])
    assert "managed_signing" in cast("list[str]", review["review_sections"])
    assert "Aryan obtains the real reviewer" in str(review["human_owner"])


def test_phase2_hardening_summary_and_markdown() -> None:
    summary = phase2_hardening_summary(_REPO)
    checks = hardening_checks(_REPO)
    markdown = render_hardening_markdown(_REPO)

    assert summary["development_signer_refused"] is True
    assert summary["managed_signer_ready"] is True
    assert {check.status for check in checks} == {"ok", "warn"}
    assert "not represented as certified production readiness" in markdown


def test_commercial_production_pilot_cli_commands(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(_REPO)
    manifest_out = tmp_path / "manifest.json"
    signing_out = tmp_path / "signing.json"

    manifest = runner.invoke(
        app,
        ["commercial", "production-pilot", "manifest", "--out", str(manifest_out)],
    )
    assert manifest.exit_code == 0, manifest.output
    assert manifest_out.is_file()
    assert json.loads(manifest_out.read_text(encoding="utf-8"))["release"] == "v4.4.1"

    gcp = runner.invoke(
        app,
        [
            "commercial",
            "production-pilot",
            "signing-check",
            "--mode",
            "production",
            "--provider",
            "gcp-kms",
            "--out",
            str(signing_out),
        ],
    )
    assert gcp.exit_code == 0, gcp.output
    assert json.loads(signing_out.read_text(encoding="utf-8"))["signing_allowed"] is True

    development = runner.invoke(
        app,
        [
            "commercial",
            "production-pilot",
            "signing-check",
            "--mode",
            "production",
            "--provider",
            "development",
        ],
    )
    assert development.exit_code == 1
    assert "PRODUCTION_REFUSES_DEVELOPMENT_SIGNER" in development.output

    hardening = runner.invoke(app, ["commercial", "production-pilot", "hardening"])
    assert hardening.exit_code == 0, hardening.output
    assert "production-pilot hardening" in hardening.output
