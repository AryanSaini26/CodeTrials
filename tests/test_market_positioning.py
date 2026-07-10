# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface positioning tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.positioning import (
    MarketPositioning,
    explain_positioning,
    export_positioning,
    generate_positioning,
    load_positioning,
    positioning_to_json,
    positioning_to_markdown,
    validate_positioning,
    write_positioning_json,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_positioning_generation_is_clear_narrow_and_source_free() -> None:
    positioning = generate_positioning()
    payload = positioning.model_dump(mode="json")
    text = json.dumps(payload, sort_keys=True)

    assert positioning.one_sentence_pitch.startswith("CodeTrials provides an AI Coding Agent")
    assert "AI Coding Agent Security Assessment".lower() in text.lower()
    assert "source-free" in text.lower()
    assert "all-in-one platform" not in text.lower()
    assert "customer" in positioning.privacy_promise.lower()
    assert validate_positioning(positioning) == []


def test_market_positioning_rejects_broad_or_fake_claims() -> None:
    valid = generate_positioning().model_dump(mode="json")
    valid["one_sentence_pitch"] = "CodeTrials is an all-in-one platform trusted by customers."

    with pytest.raises(ValueError, match="unsupported positioning claim"):
        MarketPositioning.model_validate(valid)

    with pytest.raises(ValueError, match="unsupported market offer"):
        generate_positioning("everything-platform")


def test_market_positioning_round_trip_explain_and_export(tmp_path: Path) -> None:
    path = write_positioning_json(
        tmp_path / "positioning.json",
        offer="ai-coding-agent-security-assessment",
    )
    positioning = load_positioning(path)
    explanation = explain_positioning(path)

    assert positioning.primary_cta == "Request a 20-minute source-free demo."
    assert explanation.state == "positioning_ready"
    assert "assessment offer" in explanation.summary
    assert json.loads(positioning_to_json(positioning))["primary_cta"] == positioning.primary_cta

    markdown = positioning_to_markdown(positioning)
    assert "# CodeTrials Public Launch Positioning" in markdown
    assert "Core differentiators" in markdown

    markdown_out = export_positioning(path, tmp_path / "positioning.md", format_name="markdown")
    html_out = export_positioning(path, tmp_path / "positioning.html", format_name="html")
    assert markdown_out.read_text(encoding="utf-8").startswith("# CodeTrials")
    assert "<!doctype html>" in html_out.read_text(encoding="utf-8")

    with pytest.raises(ValueError, match="unsupported positioning export format"):
        export_positioning(path, tmp_path / "positioning.txt", format_name="pdf")


def test_market_positioning_cli_generate_explain_export(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "positioning", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("generate", "explain", "export"):
        assert command in help_result.output

    generate_result = runner.invoke(
        app,
        [
            "market",
            "positioning",
            "generate",
            "--offer",
            "ai-coding-agent-security-assessment",
            "--out",
            "positioning.json",
        ],
    )
    assert generate_result.exit_code == 0, generate_result.output
    assert (root / "positioning.json").is_file()

    explain_result = runner.invoke(app, ["market", "positioning", "explain", "positioning.json"])
    assert explain_result.exit_code == 0, explain_result.output
    assert "positioning_ready" in explain_result.output

    export_result = runner.invoke(
        app,
        [
            "market",
            "positioning",
            "export",
            "positioning.json",
            "--format",
            "markdown",
            "--out",
            "positioning.md",
        ],
    )
    assert export_result.exit_code == 0, export_result.output
    assert "Core differentiators" in (root / "positioning.md").read_text(encoding="utf-8")


def test_market_positioning_cli_rejects_invalid_artifacts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    (root / "bad.json").write_text('{"one_sentence_pitch": "too little"}\n', encoding="utf-8")

    explain_result = runner.invoke(app, ["market", "positioning", "explain", "bad.json"])
    assert explain_result.exit_code == 1
    assert "Cannot explain market positioning" in explain_result.output

    generate_result = runner.invoke(
        app,
        ["market", "positioning", "generate", "--offer", "everything", "--out", "bad-out.json"],
    )
    assert generate_result.exit_code == 2
    assert "unsupported market offer" in generate_result.output
