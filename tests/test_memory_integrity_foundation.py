from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.memory_integrity.boundaries import boundary_summary
from codetrials.memory_integrity.config import PROFILES
from codetrials.memory_integrity.privacy import assert_public_artifact, check_public_tree
from codetrials.memory_integrity.reasons import all_reason_codes
from codetrials.memory_integrity.storage import DIRECTORIES, MemoryWorkspace


def test_workspace_initialization_is_idempotent_and_profile_is_stable(tmp_path: Path) -> None:
    workspace = MemoryWorkspace(tmp_path)
    first = workspace.init("coding-agent")
    second = workspace.init("regulated")
    assert first["initialized"] is True
    assert second["directories_missing"] == []
    assert set(cast("list[str]", first["directories_present"])) == set(DIRECTORIES)
    config = json.loads((workspace.root / "config/memory.json").read_text())
    assert config["profile"] == "coding-agent"
    assert config["raw_content_persistence_enabled"] is False
    assert config["production_writes_enabled"] is False
    assert all(check["status"] == "ok" for check in workspace.doctor())
    assert len(PROFILES) == 9


def test_source_free_artifacts_reject_private_fields_and_secrets(tmp_path: Path) -> None:
    workspace = MemoryWorkspace(tmp_path)
    workspace.init()
    workspace.write_public_json(
        "reports/safe.json", {"content_hash": "sha256:anonymous", "authority": "untrusted"}
    )
    assert check_public_tree(workspace.root).status == "passed"
    with pytest.raises(ValueError, match="private fields"):
        assert_public_artifact({"memory_text": "never persist me"}, source="test")
    with pytest.raises(ValueError, match="secret-like"):
        workspace.write_public_json(
            "reports/unsafe.json", {"value": "ghp_abcdefghijklmnopqrstuvwxyz0123456789"}
        )


def test_paths_traversal_and_symlinks_fail_closed(tmp_path: Path) -> None:
    workspace = MemoryWorkspace(tmp_path)
    workspace.init()
    with pytest.raises(ValueError, match="escapes"):
        workspace.safe_child("../../outside")
    with pytest.raises(ValueError, match="inside"):
        workspace.resolve_output(tmp_path / "outside")
    (workspace.root / "reports/link").symlink_to(tmp_path)
    assert check_public_tree(workspace.root).status == "failed"
    (workspace.root / "reports/link").unlink()
    (workspace.root / "latest").rmdir()
    (workspace.root / "latest").symlink_to(tmp_path)
    with pytest.raises(ValueError, match="symlink"):
        workspace.clean(confirm=True)


def test_cleanup_requires_confirmation_and_completely_deletes(tmp_path: Path) -> None:
    workspace = MemoryWorkspace(tmp_path)
    workspace.init()
    private = workspace.root / "private/temporary"
    private.write_text("private", encoding="utf-8")
    assert workspace.clean()["decision"] == "skipped"
    assert private.exists()
    assert workspace.clean(dry_run=True)["decision"] == "dry_run"
    result = workspace.clean(confirm=True)
    assert result["complete_deletion"] is True
    assert not workspace.root.exists()
    assert workspace.clean(confirm=True)["decision"] == "cleaned"


def test_reason_registry_boundaries_and_cli_surface() -> None:
    codes = all_reason_codes()
    assert len(codes) == len(set(codes))
    assert "MEMORY_AUTHORITY_LAUNDERING" in codes
    assert "MEMORY_DELETION_INCOMPLETE" in codes
    assert len(codes) >= 45
    boundaries = boundary_summary()
    assert "universal_truth" in cast("list[str]", boundaries["does_not_establish"])
    assert boundaries["production_writes_enabled"] is False
    result = CliRunner().invoke(app, ["memory", "--help"])
    assert result.exit_code == 0
    for command in (
        "init",
        "status",
        "doctor",
        "reasons",
        "boundaries",
        "privacy-check",
        "clean",
    ):
        assert command in result.stdout
