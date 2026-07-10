# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface config validation and CLI tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.config import (
    default_config,
    load_config,
    load_config_text,
    write_default_config,
)
from codetrials.market.runtime_store import init_market_layout
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_config_default_is_source_free_and_valid(tmp_path: Path) -> None:
    path = write_default_config(tmp_path / "market-config.yaml")
    config = load_config(path)

    assert config.version == "1.0"
    assert config.offer == "ai_coding_agent_security_assessment"
    assert config.primary_cta == "request_demo"
    assert config.artifact_label == "sample"
    assert config.privacy_profile == "source_free"
    assert config.target_personas == [
        "appsec",
        "platform_lead",
        "developer_productivity",
        "ai_governance",
        "startup_cto",
    ]
    assert config.site.generate_html is True
    assert config.site.generate_markdown is True
    assert config.site.include_sample_reports is True
    assert config.site.include_demo_request_form is True
    assert config.pipeline.stages == [
        "target",
        "contacted",
        "discovery",
        "demo",
        "pilot_scoped",
        "proposal_sent",
        "pilot_active",
        "closed_won",
        "closed_lost",
    ]


def test_market_config_accepts_strict_artifact_labels() -> None:
    for label in (
        "local_demo",
        "sample",
        "design_partner_candidate",
        "pilot_candidate",
        "paid_assessment_candidate",
    ):
        config = load_config_text(
            default_config().replace("artifact_label: sample", f"artifact_label: {label}")
        )
        assert config.artifact_label == label


def test_market_config_rejects_invalid_missing_and_extra_fields() -> None:
    with pytest.raises(ValueError, match="invalid yaml"):
        load_config_text("version: [")
    with pytest.raises(ValueError, match="primary_cta"):
        load_config_text('version: "1.0"\noffer: ai_coding_agent_security_assessment\n')
    with pytest.raises(ValueError, match="extra_forbidden"):
        load_config_text(default_config() + "customer_name: example\n")
    with pytest.raises(ValueError, match="target_personas"):
        load_config_text(default_config().replace("- startup_cto\n", "- appsec\n"))
    with pytest.raises(ValueError, match="privacy_profile"):
        load_config_text(
            default_config().replace("privacy_profile: source_free", "privacy_profile: internal")
        )
    with pytest.raises(ValueError, match=r"pipeline\.stages"):
        load_config_text(default_config().replace("- closed_lost\n", "- target\n"))


def test_market_config_cli_init_validate_show(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "config", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("init", "validate", "show"):
        assert command in help_result.output

    init_result = runner.invoke(app, ["market", "config", "init", "--out", "market-config.yaml"])
    assert init_result.exit_code == 0, init_result.output
    assert (root / "market-config.yaml").is_file()
    assert runner.invoke(app, ["market", "config", "validate", "market-config.yaml"]).exit_code == 0

    init_market_layout(root)
    show_result = runner.invoke(app, ["market", "config", "show"])
    assert show_result.exit_code == 0, show_result.output
    assert "source_free" in show_result.output
    assert "request_demo" in show_result.output
    assert "developer_productivity" in show_result.output


def test_market_config_cli_invalid_and_missing_configs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    bad = root / "bad.yaml"
    bad.write_text("version: 9.9\n", encoding="utf-8")

    missing_result = runner.invoke(app, ["market", "config", "validate", "missing.yaml"])
    assert missing_result.exit_code == 1
    assert "not found" in missing_result.output

    invalid_result = runner.invoke(app, ["market", "config", "validate", "bad.yaml"])
    assert invalid_result.exit_code == 1
    assert "Invalid market config" in invalid_result.output

    show_result = runner.invoke(app, ["market", "config", "show"])
    assert show_result.exit_code == 2
    assert ".codetrials" in show_result.output
    assert "market-config" in show_result.output
    assert ".yaml" in show_result.output
