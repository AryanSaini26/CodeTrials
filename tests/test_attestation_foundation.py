from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.attestation.privacy import assert_public_artifact, check_public_tree
from codetrials.attestation.reasons import all_reason_codes
from codetrials.attestation.storage import DIRECTORIES, AttestationWorkspace
from codetrials.cli import app


def test_workspace_lifecycle_and_atomic_config(tmp_path: Path) -> None:
    workspace = AttestationWorkspace(tmp_path)
    status = workspace.init("software-emulated")
    assert status["initialized"] is True
    assert set(cast("list[str]", status["directories_present"])) == set(DIRECTORIES)
    config = json.loads((workspace.root / "config/attestation.json").read_text())
    assert config["profile"] == "software-emulated"
    assert config["hardware_backed_claim_allowed"] is False
    assert all(check["status"] == "ok" for check in workspace.doctor())


def test_paths_and_cleanup_fail_closed(tmp_path: Path) -> None:
    workspace = AttestationWorkspace(tmp_path)
    workspace.init()
    with pytest.raises(ValueError, match="escapes"):
        workspace.safe_child("../../outside")
    marker = workspace.root / "private/marker"
    marker.write_text("private", encoding="utf-8")
    assert workspace.clean()["decision"] == "skipped"
    assert marker.exists()
    assert workspace.clean(confirm=True)["decision"] == "cleaned"
    assert not marker.exists()


def test_public_privacy_rejects_private_fields_and_ignores_private_tree(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="private fields"):
        assert_public_artifact({"raw_attestation_evidence": "opaque"}, source="test")
    workspace = AttestationWorkspace(tmp_path)
    workspace.init()
    (workspace.root / "private/evidence.bin").write_bytes(b"private")
    assert check_public_tree(workspace.root).status == "passed"


def test_reason_registry_contains_required_failures() -> None:
    codes = all_reason_codes()
    assert "ATTESTATION_NONCE_MISMATCH" in codes
    assert "ATTESTATION_DEBUG_MODE_DETECTED" in codes
    assert "ATTESTATION_COMPOSITE_EVIDENCE_INCOMPLETE" in codes


def test_attestation_cli_help() -> None:
    result = CliRunner().invoke(app, ["attestation", "--help"])
    assert result.exit_code == 0
    assert "privacy-check" in result.stdout
    assert "doctor" in result.stdout
