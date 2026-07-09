# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit source-free intake tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.intake import (
    create_intake,
    explain_intake,
    load_intake,
    write_intake,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_intake_create_appsec_platform_and_startup_cto(tmp_path: Path) -> None:
    appsec = create_intake("appsec")
    platform = create_intake("platform-lead")
    startup = create_intake("startup_cto")

    assert appsec.persona_category == "appsec"
    assert appsec.security_owner == "appsec"
    assert platform.persona_category == "platform_lead"
    assert platform.security_owner == "platform"
    assert startup.persona_category == "startup_cto"
    assert startup.security_owner == "cto"
    assert appsec.company_size_bucket == "unknown"
    assert "source_free" in appsec.privacy_requirements

    path = write_intake(tmp_path / "intake.json", appsec)
    assert load_intake(path) == appsec
    assert "source-free" in explain_intake(appsec)


def test_launch_intake_rejects_missing_malformed_and_private_values(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not found"):
        load_intake(tmp_path / "missing.json")

    malformed = tmp_path / "malformed.json"
    malformed.write_text("{", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid intake json"):
        load_intake(malformed)

    raw = create_intake("appsec").model_dump(mode="json")
    del raw["github_usage"]
    missing = tmp_path / "missing-field.json"
    missing.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError, match="github_usage"):
        load_intake(missing)

    private = create_intake("appsec").model_dump(mode="json")
    private["success_goal"] = "Review https://example.invalid for team@example.invalid"
    private_path = tmp_path / "private.json"
    private_path.write_text(json.dumps(private), encoding="utf-8")
    with pytest.raises(ValueError, match="source-free"):
        load_intake(private_path)


def test_launch_intake_cli_create_validate_explain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    create_result = runner.invoke(
        app,
        ["launch", "intake", "create", "--profile", "appsec", "--out", "intake.json"],
    )
    assert create_result.exit_code == 0, create_result.output

    validate_result = runner.invoke(app, ["launch", "intake", "validate", "intake.json"])
    assert validate_result.exit_code == 0, validate_result.output
    assert "Launch intake valid" in validate_result.output

    explain_result = runner.invoke(app, ["launch", "intake", "explain", "intake.json"])
    assert explain_result.exit_code == 0, explain_result.output
    assert "Launch Intake Explanation" in explain_result.output
    assert "source-free" in explain_result.output

    exported = json.loads((root / "intake.json").read_text(encoding="utf-8"))
    forbidden_keys = {"name", "email", "company_name", "url", "repo_url"}
    assert not forbidden_keys.intersection(exported)


def test_launch_intake_cli_missing_and_malformed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    (root / "bad.json").write_text("{", encoding="utf-8")

    missing_result = runner.invoke(app, ["launch", "intake", "validate", "missing.json"])
    assert missing_result.exit_code == 1
    assert "not found" in missing_result.output

    malformed_result = runner.invoke(app, ["launch", "intake", "validate", "bad.json"])
    assert malformed_result.exit_code == 1
    assert "invalid intake json" in malformed_result.output
