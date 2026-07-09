# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit assessment package tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.assessment import (
    ASSESSMENT_REQUIRED_FILES,
    assessment_executive_summary,
    build_assessment_package,
    validate_assessment_package,
    write_executive_summary,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _write_artifact(root: Path, name: str, text: str = "source-free artifact\n") -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_launch_assessment_builds_full_package(tmp_path: Path) -> None:
    source = tmp_path / ".codetrials"
    for name in (
        "console/report.md",
        "sensor/report.md",
        "adr/report.md",
        "trust/report.md",
        "pilot/security-review/package.md",
        "proof/proof.json",
        "privacy/summary.md",
        "risk/findings.md",
        "governance/gaps.md",
        "remediation/summary.md",
        "limitations.md",
    ):
        _write_artifact(source, name)

    package = build_assessment_package(source, tmp_path / "assessment")

    assert not package.warnings
    assert all(section.status == "present" for section in package.sections)
    for filename in ASSESSMENT_REQUIRED_FILES:
        assert (tmp_path / "assessment" / filename).is_file()
    assert validate_assessment_package(tmp_path / "assessment") == ()


def test_launch_assessment_partial_and_missing_are_warnings(tmp_path: Path) -> None:
    source = tmp_path / ".codetrials"
    _write_artifact(source, "console/report.md")
    _write_artifact(source, "privacy/summary.md")

    package = build_assessment_package(source, tmp_path / "assessment")
    manifest = json.loads((tmp_path / "assessment" / "manifest.json").read_text(encoding="utf-8"))

    assert package.warnings
    assert any("missing optional artifact category" in warning for warning in package.warnings)
    assert manifest["warnings"]
    assert validate_assessment_package(tmp_path / "assessment") == ()

    summary = assessment_executive_summary(tmp_path / "assessment")
    assert "Sections with evidence" in summary
    assert "Package warnings" in summary


def test_launch_assessment_missing_source_fails(tmp_path: Path) -> None:
    try:
        build_assessment_package(tmp_path / "missing", tmp_path / "assessment")
    except ValueError as error:
        assert "artifact source does not exist" in str(error)
    else:  # pragma: no cover - defensive assertion
        raise AssertionError("expected missing source to fail")


def test_launch_assessment_privacy_patterns_do_not_escape(tmp_path: Path) -> None:
    source = tmp_path / ".codetrials"
    _write_artifact(source, "console/report.md", "contact test@example.com token=super-secret\n")
    _write_artifact(source, "privacy/summary.md", "privacy ok\n")

    package = build_assessment_package(source, tmp_path / "assessment")
    package_text = (tmp_path / "assessment" / "assessment-package.md").read_text(encoding="utf-8")

    assert any("private data patterns detected" in warning for warning in package.warnings)
    assert "test@example.com" not in package_text
    assert "super-secret" not in package_text
    assert "email" in package_text
    assert "secret_assignment" in package_text
    assert validate_assessment_package(tmp_path / "assessment") == ()


def test_launch_assessment_cli_build_validate_summary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _write_artifact(root / ".codetrials", "console/report.md")
    _write_artifact(root / ".codetrials", "privacy/summary.md")

    built = runner.invoke(
        app,
        ["launch", "assessment", "build", "--from", ".codetrials", "--out", "assessment"],
    )
    assert built.exit_code == 0, built.output
    assert (root / "assessment" / "manifest.json").is_file()

    validated = runner.invoke(app, ["launch", "assessment", "validate", "assessment"])
    assert validated.exit_code == 0, validated.output

    summarized = runner.invoke(
        app,
        [
            "launch",
            "assessment",
            "summary",
            "--from",
            "assessment",
            "--out",
            "assessment/executive-summary.md",
        ],
    )
    assert summarized.exit_code == 0, summarized.output
    assert "CodeTrials Launch Assessment Executive Summary" in (
        root / "assessment" / "executive-summary.md"
    ).read_text(encoding="utf-8")


def test_launch_assessment_summary_writer(tmp_path: Path) -> None:
    source = tmp_path / ".codetrials"
    _write_artifact(source, "console/report.md")
    build_assessment_package(source, tmp_path / "assessment")

    out = write_executive_summary(tmp_path / "assessment", tmp_path / "summary.md")

    assert out.is_file()
    assert "Recommended next step" in out.read_text(encoding="utf-8")
