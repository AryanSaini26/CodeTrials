# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface checklist tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.launch_checklist import (
    MANUAL_CHECKLIST_SECTIONS,
    PUBLIC_LAUNCH_CHECKLIST_SECTIONS,
    render_public_launch_checklist,
    validate_public_launch_checklist,
    validate_public_launch_checklist_text,
    write_public_launch_checklist,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_launch_checklist_contains_required_sections_and_manual_gates(
    tmp_path: Path,
) -> None:
    text = render_public_launch_checklist()

    assert "local_demo / sample" in text
    assert "Source-free operator checklist" in text
    for section in PUBLIC_LAUNCH_CHECKLIST_SECTIONS:
        assert f"`{section}`" in text
    for section in MANUAL_CHECKLIST_SECTIONS:
        line = next(line for line in text.splitlines() if f"`{section}`" in line)
        assert "(manual)" in line

    path = write_public_launch_checklist(tmp_path / "public-launch-checklist.md")
    assert validate_public_launch_checklist(path) == []


def test_market_launch_checklist_validation_rejects_missing_manual_and_private_text() -> None:
    text = render_public_launch_checklist()
    missing = text.replace("`landing_page_ready`", "`landing_page_missing`")
    assert "missing checklist section landing_page_ready" in validate_public_launch_checklist_text(
        missing
    )

    no_manual = text.replace("`demo_video_pending_manual` (manual)", "`demo_video_pending_manual`")
    assert (
        "manual item missing manual label: demo_video_pending_manual"
        in validate_public_launch_checklist_text(no_manual)
    )

    unsafe = text + "\nAKIA1234567890ABCDEF buyer@example.invalid"
    issues = validate_public_launch_checklist_text(unsafe)
    assert "contains private-contact text" in issues
    assert "contains secret-like text" in issues


def test_market_launch_checklist_cli_generate_validate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "launch-checklist", "--help"])
    assert help_result.exit_code == 0, help_result.output
    assert "validate" in help_result.output

    generate = runner.invoke(
        app,
        ["market", "launch-checklist", "--out", "public-launch-checklist.md"],
    )
    assert generate.exit_code == 0, generate.output
    assert (root / "public-launch-checklist.md").is_file()

    validate = runner.invoke(
        app,
        ["market", "launch-checklist", "validate", "public-launch-checklist.md"],
    )
    assert validate.exit_code == 0, validate.output

    bad_path = root / "bad.md"
    bad_path.write_text("local_demo source-free", encoding="utf-8")
    bad = runner.invoke(app, ["market", "launch-checklist", "validate", "bad.md"])
    assert bad.exit_code == 1
    assert "missing checklist section landing_page_ready" in bad.output
