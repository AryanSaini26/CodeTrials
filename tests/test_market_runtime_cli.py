# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface storage and CLI smoke tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.runtime_store import (
    MARKET_LATEST_FILES,
    clean,
    doctor,
    init_market_layout,
    is_initialized,
    market_latest,
    status_summary,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_runtime_store_init_status_doctor_clean(tmp_path: Path) -> None:
    latest = init_market_layout(tmp_path)

    assert latest == market_latest(tmp_path)
    assert is_initialized(tmp_path)
    for name in MARKET_LATEST_FILES:
        assert (latest / name).is_file(), name
    assert (latest / "reports").is_dir()
    assert status_summary(tmp_path)["market_config"] == "yes"

    result = doctor(tmp_path)
    assert result["state"] == "market_ready"
    assert json.dumps(result)
    assert clean(tmp_path) == [str(tmp_path / ".codetrials" / "market")]
    assert is_initialized(tmp_path)
    clean(tmp_path, confirm=True)
    assert not (tmp_path / ".codetrials" / "market").exists()


def test_market_runtime_doctor_reports_missing_layout(tmp_path: Path) -> None:
    result = doctor(tmp_path)

    assert result["state"] == "market_config_invalid"
    assert "market layout" in cast(list[str], result["blocking"])


def test_market_cli_init_status_doctor_clean(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "--help"])
    assert help_result.exit_code == 0
    for command in ("init", "status", "doctor", "clean"):
        assert command in help_result.stdout

    init = runner.invoke(app, ["market", "init", "--out", ".codetrials/market/latest"])
    assert init.exit_code == 0, init.output
    assert (root / ".codetrials" / "market" / "latest" / "market-config.yaml").is_file()

    status = runner.invoke(app, ["market", "status"])
    assert status.exit_code == 0, status.output
    assert "CodeTrials Public Launch Surface status" in status.output

    doctor_result = runner.invoke(app, ["market", "doctor", "--out", "market-doctor.json"])
    assert doctor_result.exit_code == 0, doctor_result.output
    assert "state: market_ready" in doctor_result.output
    payload = json.loads((root / "market-doctor.json").read_text(encoding="utf-8"))
    assert payload["state"] == "market_ready"

    dry_run = runner.invoke(app, ["market", "clean"])
    assert dry_run.exit_code == 0, dry_run.output
    assert "Dry run" in dry_run.output
    assert (root / ".codetrials" / "market").is_dir()

    clean_result = runner.invoke(app, ["market", "clean", "--confirm", "--no-dry-run"])
    assert clean_result.exit_code == 0, clean_result.output
    assert not (root / ".codetrials" / "market").exists()
