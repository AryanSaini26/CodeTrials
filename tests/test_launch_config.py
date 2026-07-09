# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit config validation and CLI tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.config import (
    default_config,
    load_config,
    load_config_text,
    write_default_config,
)
from codetrials.launch.runtime_store import init_launch_layout
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_config_default_is_source_free_and_valid(tmp_path: Path) -> None:
    path = write_default_config(tmp_path / "launch-config.yaml")
    config = load_config(path)

    assert config.version == "1.0"
    assert config.offer == "ai_coding_agent_security_assessment"
    assert config.default_profile == "github-mcp-ci"
    assert config.artifact_label == "local_demo"
    assert config.privacy_profile == "source_free"
    assert config.pricing.feedback_call == "free"
    assert config.pricing.design_partner == "free_to_2k"
    assert config.pricing.early_paid_assessment == "2k_to_5k"
    assert config.pricing.serious_paid_pilot == "5k_to_15k"
    assert config.personas == [
        "appsec",
        "platform_lead",
        "dev_productivity",
        "ai_governance",
        "security_manager",
        "startup_cto",
    ]


def test_launch_config_accepts_strict_privacy() -> None:
    config = load_config_text(
        default_config().replace("privacy_profile: source_free", "privacy_profile: strict")
    )

    assert config.privacy_profile == "strict"


def test_launch_config_rejects_invalid_missing_and_extra_fields() -> None:
    with pytest.raises(ValueError, match="invalid yaml"):
        load_config_text("version: [")
    with pytest.raises(ValueError, match="pricing"):
        load_config_text('version: "1.0"\noffer: ai_coding_agent_security_assessment\n')
    with pytest.raises(ValueError, match="extra_forbidden"):
        load_config_text(default_config() + "customer_name: example\n")
    with pytest.raises(ValueError, match="personas"):
        load_config_text(default_config().replace("- startup_cto\n", "- appsec\n"))
    with pytest.raises(ValueError, match="privacy_profile"):
        load_config_text(
            default_config().replace("privacy_profile: source_free", "privacy_profile: internal")
        )


def test_launch_config_cli_init_validate_show(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["launch", "config", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("init", "validate", "show"):
        assert command in help_result.output

    init_result = runner.invoke(app, ["launch", "config", "init", "--out", "launch-config.yaml"])
    assert init_result.exit_code == 0, init_result.output
    assert (root / "launch-config.yaml").is_file()
    assert runner.invoke(app, ["launch", "config", "validate", "launch-config.yaml"]).exit_code == 0

    init_launch_layout(root)
    show_result = runner.invoke(app, ["launch", "config", "show"])
    assert show_result.exit_code == 0, show_result.output
    assert "source_free" in show_result.output
    assert "github-mcp-ci" in show_result.output


def test_launch_config_cli_invalid_and_missing_configs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    bad = root / "bad.yaml"
    bad.write_text("version: 9.9\n", encoding="utf-8")

    missing_result = runner.invoke(app, ["launch", "config", "validate", "missing.yaml"])
    assert missing_result.exit_code == 1
    assert "not found" in missing_result.output

    invalid_result = runner.invoke(app, ["launch", "config", "validate", "bad.yaml"])
    assert invalid_result.exit_code == 1
    assert "Invalid launch config" in invalid_result.output

    show_result = runner.invoke(app, ["launch", "config", "show"])
    assert show_result.exit_code == 2
    assert ".codetrials" in show_result.output
    assert "launch-config" in show_result.output
    assert ".yaml" in show_result.output
