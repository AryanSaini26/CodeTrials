# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface sales-call workflow tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.sales_call import (
    SALES_CALL_PLAN_SECTIONS,
    load_call_notes,
    render_call_plan,
    render_notes_template,
    sample_notes,
    score_call_notes,
    score_notes_file,
    validate_sales_call_text,
    write_call_plan,
    write_notes_template,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_sales_call_plan_is_persona_specific_and_source_free(tmp_path: Path) -> None:
    appsec = render_call_plan("appsec")
    platform = render_call_plan("platform")

    assert "security-review pain" in appsec
    assert "rollout guardrails" in platform
    assert "local_demo / sample" in appsec
    assert validate_sales_call_text(appsec) == []
    for section in SALES_CALL_PLAN_SECTIONS:
        assert f"## {section.replace('_', ' ').title()}" in appsec

    path = write_call_plan(tmp_path / "plan.md", persona="startup-cto")
    assert "broader agent rollout" in path.read_text(encoding="utf-8")


def test_market_sales_call_notes_template_loads_and_scores(tmp_path: Path) -> None:
    template = render_notes_template("appsec")
    assert "```json" in template
    assert "source-free" in template

    notes_path = write_notes_template(tmp_path / "call-notes.md", persona="appsec")
    notes = load_call_notes(notes_path)
    score = score_call_notes(notes)

    assert notes.persona_category == "appsec"
    assert score.qualification_bucket == "high"
    assert score.score >= 80
    assert score.source_free

    out_score = score_notes_file(notes_path, tmp_path / "call-score.json")
    payload = json.loads((tmp_path / "call-score.json").read_text(encoding="utf-8"))
    assert payload["qualification_bucket"] == out_score.qualification_bucket


def test_market_sales_call_scoring_handles_red_flags_and_invalid_notes(tmp_path: Path) -> None:
    notes = sample_notes("appsec").model_copy(
        update={"red_flags": ["no_security_owner", "wants_formal_certification"]}
    )
    score = score_call_notes(notes)
    assert score.qualification_bucket == "disqualified"
    assert score.red_flag_count == 2

    unsafe = tmp_path / "unsafe.md"
    unsafe.write_text(
        render_notes_template("appsec") + "\nAKIA1234567890ABCDEF buyer@example.invalid\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="source-free"):
        load_call_notes(unsafe)

    malformed = tmp_path / "malformed.md"
    malformed.write_text("```json\n{\n```\n", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid call notes json"):
        load_call_notes(malformed)

    with pytest.raises(ValueError, match="unsupported sales-call persona"):
        render_call_plan("everything-platform")


def test_market_sales_call_rejects_fake_claims() -> None:
    unsafe = render_call_plan("appsec").replace(
        "source-free AI Coding Agent Security Assessment",
        "all-in-one platform trusted by customers",
    )
    issues = validate_sales_call_text(unsafe)
    assert "all-in-one platform" in issues
    assert "trusted by" in issues


def test_market_sales_call_cli_flow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "sales-call", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("plan", "notes-template", "score-notes"):
        assert command in help_result.output

    plan_result = runner.invoke(
        app,
        ["market", "sales-call", "plan", "--persona", "appsec", "--out", "plan.md"],
    )
    assert plan_result.exit_code == 0, plan_result.output
    assert (root / "plan.md").is_file()

    notes_result = runner.invoke(
        app,
        ["market", "sales-call", "notes-template", "--out", "call-notes.md"],
    )
    assert notes_result.exit_code == 0, notes_result.output
    assert (root / "call-notes.md").is_file()

    score_result = runner.invoke(
        app,
        [
            "market",
            "sales-call",
            "score-notes",
            "--from",
            "call-notes.md",
            "--out",
            "call-score.json",
        ],
    )
    assert score_result.exit_code == 0, score_result.output
    assert "qualification=high" in score_result.output
    assert (root / "call-score.json").is_file()

    bad_result = runner.invoke(
        app,
        ["market", "sales-call", "plan", "--persona", "bad", "--out", "bad.md"],
    )
    assert bad_result.exit_code == 2
    assert "Cannot write sales call plan" in bad_result.output
