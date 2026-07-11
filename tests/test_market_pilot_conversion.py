# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface pilot conversion tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.pilot_conversion import (
    PILOT_CONVERSION_PACKAGE_ITEMS,
    build_pilot_conversion_package,
    render_pilot_conversion_checklist,
    render_pilot_conversion_plan,
    validate_pilot_conversion_package,
    validate_pilot_conversion_text,
    write_pilot_conversion_checklist,
    write_pilot_conversion_plan,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_pilot_conversion_plan_and_checklist_are_source_free(tmp_path: Path) -> None:
    plan = render_pilot_conversion_plan()
    checklist = render_pilot_conversion_checklist()

    assert "local_demo / sample" in plan
    assert "source-free" in plan
    assert "v3.0 Launch Kit" in plan
    assert "- [ ] Call score" in checklist

    plan_path = write_pilot_conversion_plan(tmp_path / "pilot-conversion-plan.md")
    checklist_path = write_pilot_conversion_checklist(tmp_path / "pilot-conversion-checklist.md")
    assert validate_pilot_conversion_text(plan_path) == []
    assert validate_pilot_conversion_text(checklist_path) == []


def test_market_pilot_conversion_package_full_and_missing(tmp_path: Path) -> None:
    package = build_pilot_conversion_package(tmp_path / "package")

    expected_paths = {
        "pilot_scope.md",
        "mutual_action_plan.md",
        "success_criteria.json",
        "security_review_package",
        "proposal.md",
        "followup_email.md",
        "decision_checklist.md",
    }
    assert {path.name for path in package.iterdir()} >= expected_paths
    assert validate_pilot_conversion_package(package) == []
    assert set(PILOT_CONVERSION_PACKAGE_ITEMS).issuperset({"pilot_scope", "proposal"})

    missing = tmp_path / "missing"
    assert "not found" in validate_pilot_conversion_package(missing)[0]

    partial = tmp_path / "partial"
    partial.mkdir()
    (partial / "pilot_scope.md").write_text("local_demo sample source-free", encoding="utf-8")
    issues = validate_pilot_conversion_package(partial)
    assert "missing mutual_action_plan" in issues
    assert "missing proposal" in issues


def test_market_pilot_conversion_privacy_validation(tmp_path: Path) -> None:
    package = build_pilot_conversion_package(tmp_path / "package")
    unsafe = package / "followup_email.md"
    unsafe.write_text(
        "local_demo sample source-free AKIA1234567890ABCDEF buyer@example.invalid",
        encoding="utf-8",
    )
    issues = validate_pilot_conversion_package(package)
    assert any("contains secret-like text" in issue for issue in issues)
    assert any("contains private-contact text" in issue for issue in issues)


def test_market_pilot_conversion_cli_flow(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "pilot-conversion", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("plan", "checklist", "package"):
        assert command in help_result.output

    plan_result = runner.invoke(
        app,
        ["market", "pilot-conversion", "plan", "--out", "pilot-conversion-plan.md"],
    )
    assert plan_result.exit_code == 0, plan_result.output
    assert (root / "pilot-conversion-plan.md").is_file()

    checklist_result = runner.invoke(
        app,
        ["market", "pilot-conversion", "checklist", "--out", "pilot-conversion-checklist.md"],
    )
    assert checklist_result.exit_code == 0, checklist_result.output
    assert (root / "pilot-conversion-checklist.md").is_file()

    package_result = runner.invoke(
        app,
        ["market", "pilot-conversion", "package", "--out", "pilot-conversion-package"],
    )
    assert package_result.exit_code == 0, package_result.output
    assert (root / "pilot-conversion-package" / "proposal.md").is_file()
