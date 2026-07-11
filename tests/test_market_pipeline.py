# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface pipeline tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.pipeline import (
    PIPELINE_STAGES,
    add_lead,
    create_pipeline,
    load_pipeline,
    move_lead,
    pipeline_summary_markdown,
    validate_pipeline,
    validate_pipeline_summary_text,
    write_pipeline,
    write_pipeline_summary,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_pipeline_init_validate_and_privacy_model(tmp_path: Path) -> None:
    path = write_pipeline(tmp_path / "pipeline.json", create_pipeline())
    pipeline = load_pipeline(path)

    assert pipeline.schema_version == "1.0"
    assert pipeline.label == "local_demo / sample"
    assert pipeline.leads == []
    assert validate_pipeline(path) == []
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert not {"name", "email", "company_name", "url"}.intersection(payload)


def test_market_pipeline_add_and_move_lead(tmp_path: Path) -> None:
    path = write_pipeline(tmp_path / "pipeline.json")
    lead = add_lead(path, persona="appsec", stage="target", source="warm_intro")

    assert lead.lead_id == "lead-0001"
    assert lead.persona_category == "appsec"
    assert lead.stage == "target"

    moved = move_lead(path, lead.lead_id, stage="discovery")
    assert moved.stage == "discovery"
    assert load_pipeline(path).leads[0].stage == "discovery"


def test_market_pipeline_rejects_invalid_stage_private_links_and_missing_lead(
    tmp_path: Path,
) -> None:
    path = write_pipeline(tmp_path / "pipeline.json")
    with pytest.raises(ValueError, match="literal_error"):
        add_lead(path, persona="appsec", stage="invalid", source="warm_intro")
    with pytest.raises(ValueError, match="source-free"):
        add_lead(
            path,
            persona="appsec",
            stage="target",
            source="warm_intro",
            artifact_links=["https://example.invalid/report"],
        )
    with pytest.raises(ValueError, match="lead not found"):
        move_lead(path, "lead-9999", stage="demo")


def test_market_pipeline_summary_is_source_free(tmp_path: Path) -> None:
    path = write_pipeline(tmp_path / "pipeline.json")
    add_lead(path, persona="appsec", stage="target", source="warm_intro")
    add_lead(path, persona="platform_lead", stage="demo", source="inbound")

    summary = pipeline_summary_markdown(load_pipeline(path))
    assert "Total leads: 2" in summary
    assert "- target: 1" in summary
    assert "- demo: 1" in summary
    assert "local_demo / sample" in summary
    assert validate_pipeline_summary_text(summary) == []

    out = write_pipeline_summary(path, tmp_path / "pipeline-summary.md")
    assert out.read_text(encoding="utf-8") == summary

    unsafe = summary + "\nAKIA1234567890ABCDEF buyer@example.invalid\n"
    issues = validate_pipeline_summary_text(unsafe)
    assert "contains secret-like text" in issues
    assert "contains private-contact text" in issues


def test_market_pipeline_cli_flow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "pipeline", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("init", "validate", "add-lead", "move-lead", "summary"):
        assert command in help_result.output

    init_result = runner.invoke(app, ["market", "pipeline", "init", "--out", "pipeline.json"])
    assert init_result.exit_code == 0, init_result.output

    add_result = runner.invoke(
        app,
        [
            "market",
            "pipeline",
            "add-lead",
            "--persona",
            "appsec",
            "--stage",
            "target",
            "--source",
            "warm_intro",
            "--out",
            "pipeline.json",
        ],
    )
    assert add_result.exit_code == 0, add_result.output
    assert "lead-0001" in add_result.output

    move_result = runner.invoke(
        app,
        ["market", "pipeline", "move-lead", "lead-0001", "--stage", "discovery"],
    )
    assert move_result.exit_code == 0, move_result.output

    validate_result = runner.invoke(app, ["market", "pipeline", "validate", "pipeline.json"])
    assert validate_result.exit_code == 0, validate_result.output
    assert "leads=1" in validate_result.output

    summary_result = runner.invoke(
        app,
        ["market", "pipeline", "summary", "--out", "pipeline-summary.md"],
    )
    assert summary_result.exit_code == 0, summary_result.output
    assert (root / "pipeline-summary.md").is_file()

    bad_stage = runner.invoke(
        app,
        [
            "market",
            "pipeline",
            "add-lead",
            "--persona",
            "appsec",
            "--stage",
            "bad",
            "--source",
            "warm_intro",
        ],
    )
    assert bad_stage.exit_code == 2
    assert "Cannot add lead" in bad_stage.output
    assert PIPELINE_STAGES[0] == "target"
