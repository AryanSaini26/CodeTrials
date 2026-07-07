# pyright: reportUnknownMemberType=false

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.runtime_store import (
    PILOT_LATEST_FILES,
    clean,
    doctor,
    explain_doctor,
    init_runtime_layout,
    is_initialized,
    pilot_latest,
    status_summary,
)


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("pilot runtime\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.email=t@t",
            "-c",
            "user.name=t",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "-m",
            "init",
        ],
        cwd=path,
        check=True,
    )


def test_runtime_store_init_status_doctor_clean(tmp_path: Path) -> None:
    latest = init_runtime_layout(tmp_path)

    assert latest == pilot_latest(tmp_path)
    assert is_initialized(tmp_path)
    for name in PILOT_LATEST_FILES:
        assert (latest / name).is_file(), name
    assert (latest / "reports").is_dir()
    assert status_summary(tmp_path)["pilot_config"] == "yes"
    result = doctor(tmp_path)
    assert result["state"] == "ready"
    assert json.dumps(result)
    checks = cast("list[dict[str, object]]", result["checks"])
    check_names = {str(check["name"]) for check in checks}
    assert "GitHub App manifest present" in check_names
    assert "downstream Trust available" in check_names
    assert "All required preflight checks are ready." in explain_doctor(result)
    dry = clean(tmp_path)
    assert dry == [str(tmp_path / ".codetrials" / "pilot")]
    assert is_initialized(tmp_path)
    clean(tmp_path, confirm=True)
    assert not (tmp_path / ".codetrials" / "pilot").exists()


def test_pilot_runtime_cli_init_status_doctor_clean(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    init = runner.invoke(app, ["pilot", "init", "--out", ".codetrials/pilot/latest"])
    assert init.exit_code == 0, init.output
    assert (tmp_path / ".codetrials" / "pilot" / "latest" / "pilot-config.yaml").is_file()

    status = runner.invoke(app, ["pilot", "status"])
    assert status.exit_code == 0, status.output
    assert "Production Pilot Runtime status" in status.output

    doctor_result = runner.invoke(app, ["pilot", "doctor"])
    assert doctor_result.exit_code == 0, doctor_result.output
    assert "state: ready" in doctor_result.output

    doctor_json_path = tmp_path / "pilot-doctor.json"
    doctor_json = runner.invoke(
        app,
        ["pilot", "doctor", "--format", "json", "--out", str(doctor_json_path)],
    )
    assert doctor_json.exit_code == 0, doctor_json.output
    payload = json.loads(doctor_json_path.read_text(encoding="utf-8"))
    assert payload["state"] == "ready"

    explain = runner.invoke(app, ["pilot", "doctor", "explain", str(doctor_json_path)])
    assert explain.exit_code == 0, explain.output
    assert "All required preflight checks are ready." in explain.output

    dry_run = runner.invoke(app, ["pilot", "clean"])
    assert dry_run.exit_code == 0, dry_run.output
    assert "Dry run" in dry_run.output
    assert (tmp_path / ".codetrials" / "pilot").is_dir()

    clean_result = runner.invoke(app, ["pilot", "clean", "--confirm", "--no-dry-run"])
    assert clean_result.exit_code == 0, clean_result.output
    assert not (tmp_path / ".codetrials" / "pilot").exists()


def test_pilot_runtime_doctor_reports_missing_components(tmp_path: Path) -> None:
    result = doctor(tmp_path)

    assert result["state"] == "not_initialized"
    explanation = explain_doctor(result)
    assert "Required checks to fix:" in explanation
    assert "config present" in explanation
