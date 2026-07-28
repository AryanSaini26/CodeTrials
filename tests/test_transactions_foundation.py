from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.transactions.config import PROFILES
from codetrials.transactions.models import (
    StepState,
    TransactionState,
    transition_step,
    transition_transaction,
)
from codetrials.transactions.privacy import assert_public_artifact, check_public_tree
from codetrials.transactions.reasons import all_reason_codes
from codetrials.transactions.storage import DIRECTORIES, TransactionWorkspace


def test_workspace_lifecycle_profiles_and_atomic_config(tmp_path: Path) -> None:
    workspace = TransactionWorkspace(tmp_path)
    status = workspace.init("local-native")
    assert status["initialized"] is True
    assert set(cast("list[str]", status["directories_present"])) == set(DIRECTORIES)
    config = json.loads((workspace.root / "config/transactions.json").read_text())
    assert config["profile"] == "local-native"
    assert config["external_mutations_enabled"] is False
    assert config["irreversible_fixture_actions_simulated"] is True
    assert all(check["status"] == "ok" for check in workspace.doctor())
    assert "production-disabled-by-default" in PROFILES


def test_paths_outputs_cleanup_and_symlinks_fail_closed(tmp_path: Path) -> None:
    workspace = TransactionWorkspace(tmp_path)
    workspace.init()
    with pytest.raises(ValueError, match="escapes"):
        workspace.safe_child("../../outside")
    with pytest.raises(ValueError, match="inside"):
        workspace.resolve_output(tmp_path / "outside")
    marker = workspace.root / "private/marker"
    marker.write_text("private", encoding="utf-8")
    assert workspace.clean()["decision"] == "skipped"
    assert marker.exists()
    assert workspace.clean(dry_run=True)["decision"] == "dry_run"
    assert workspace.clean(confirm=True)["decision"] == "cleaned"
    assert not marker.exists()
    (workspace.root / "latest").rmdir()
    (workspace.root / "latest").symlink_to(tmp_path)
    with pytest.raises(ValueError, match="symlink"):
        workspace.clean(confirm=True)


def test_state_machines_reject_invalid_and_uncertain_success() -> None:
    assert transition_transaction("draft", "planning") is TransactionState.PLANNING
    assert transition_step("executing", "outcome_unknown") is StepState.OUTCOME_UNKNOWN
    assert (
        transition_transaction("outcome_uncertain", "reconciling")
        is TransactionState.RECONCILING
    )
    with pytest.raises(ValueError, match="invalid transaction transition"):
        transition_transaction("outcome_uncertain", "committed")
    with pytest.raises(ValueError, match="invalid step transition"):
        transition_step("outcome_unknown", "executing")


def test_public_privacy_and_reason_registry() -> None:
    with pytest.raises(ValueError, match="private fields"):
        assert_public_artifact({"raw_http_body": "hidden"}, source="test")
    with pytest.raises(ValueError, match="private fields"):
        assert_public_artifact({"exact_financial_value": 123}, source="test")
    codes = all_reason_codes()
    assert "TRANSACTION_EFFECT_OUTCOME_UNKNOWN" in codes
    assert "TRANSACTION_MANUAL_RECOVERY_REQUIRED" in codes
    assert len(codes) == len(set(codes))


def test_public_tree_ignores_private_and_rejects_public_symlink(tmp_path: Path) -> None:
    workspace = TransactionWorkspace(tmp_path)
    workspace.init()
    (workspace.root / "private/opaque.bin").write_bytes(b"private")
    assert check_public_tree(workspace.root).status == "passed"
    (workspace.root / "reports/link").symlink_to(tmp_path)
    result = check_public_tree(workspace.root)
    assert result.status == "failed"
    assert any("symlink" in item for item in result.violations)


def test_transactions_cli_help() -> None:
    result = CliRunner().invoke(app, ["transactions", "--help"])
    assert result.exit_code == 0
    assert "privacy-check" in result.stdout
    assert "doctor" in result.stdout
    assert "clean" in result.stdout
