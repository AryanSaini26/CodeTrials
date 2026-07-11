# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface outreach sequence tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.outreach_sequence import (
    OUTREACH_SEQUENCE_STAGES,
    generate_outreach_sequence,
    validate_outreach_sequence,
    validate_outreach_sequence_text,
    write_outreach_sequence,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_outreach_sequence_generates_all_required_stages_for_personas(
    tmp_path: Path,
) -> None:
    appsec = generate_outreach_sequence("appsec")
    platform = generate_outreach_sequence("platform-lead")

    assert appsec.persona_category == "appsec"
    assert platform.persona_category == "platform_lead"
    assert tuple(message.stage for message in appsec.messages) == OUTREACH_SEQUENCE_STAGES
    assert tuple(message.stage for message in platform.messages) == OUTREACH_SEQUENCE_STAGES

    markdown = write_outreach_sequence(tmp_path / "outreach-sequence-appsec.md", persona="appsec")
    text = markdown.read_text(encoding="utf-8")
    assert "manually reviewed before use" in text
    assert "Do not automate sending" in text
    assert validate_outreach_sequence(markdown) == []


def test_market_outreach_sequence_is_concise_honest_and_source_free() -> None:
    text = generate_outreach_sequence("startup-cto").markdown()

    assert "trusted by" not in text.lower()
    assert "customer logos" not in text.lower()
    assert "email blast" not in text.lower()
    assert "source-free" in text
    assert "local_demo" in text
    assert validate_outreach_sequence_text(text) == []


def test_market_outreach_sequence_validation_rejects_missing_private_secret_and_automation(
    tmp_path: Path,
) -> None:
    valid = generate_outreach_sequence("appsec").markdown()
    missing_stage = valid.replace("## Stage: followup_2", "## Stage: removed")
    assert "missing stage followup_2" in validate_outreach_sequence_text(missing_stage)

    unsafe = tmp_path / "unsafe.md"
    unsafe.write_text(
        valid
        + "\nSend this as a bulk email blast through https://example.invalid and include "
        + "buyer@example.invalid plus AKIA1234567890ABCDEF.\n",
        encoding="utf-8",
    )
    issues = validate_outreach_sequence(unsafe)
    assert "contains automated-sending language" in issues
    assert "contains private-contact or external-link text" in issues
    assert "contains secret-like text" in issues


def test_market_outreach_sequence_rejects_invalid_persona() -> None:
    with pytest.raises(ValueError, match="unsupported outreach-sequence persona"):
        generate_outreach_sequence("enterprise-buyer")


def test_market_outreach_sequence_cli_generate_and_validate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "outreach-sequence", "--help"])
    assert help_result.exit_code == 0, help_result.output
    assert "generate" in help_result.output
    assert "validate" in help_result.output

    generate_result = runner.invoke(
        app,
        [
            "market",
            "outreach-sequence",
            "generate",
            "--persona",
            "platform-lead",
            "--out",
            "outreach-sequence-platform.md",
        ],
    )
    assert generate_result.exit_code == 0, generate_result.output

    validate_result = runner.invoke(
        app,
        ["market", "outreach-sequence", "validate", "outreach-sequence-platform.md"],
    )
    assert validate_result.exit_code == 0, validate_result.output

    (root / "bad.md").write_text("local_demo source-free", encoding="utf-8")
    bad_result = runner.invoke(app, ["market", "outreach-sequence", "validate", "bad.md"])
    assert bad_result.exit_code == 1
    assert "missing stage initial" in bad_result.output
