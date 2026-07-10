# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit pilot summary tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.assessment import build_assessment_package
from codetrials.launch.pilot_summary import (
    PILOT_SUMMARY_SECTIONS,
    generate_pilot_summary,
    validate_pilot_summary_text,
    write_pilot_summary,
    write_pilot_summary_report,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _write_artifact(root: Path, name: str, text: str = "source-free artifact\n") -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _full_source(root: Path) -> Path:
    source = root / ".codetrials"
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
    return source


def test_launch_pilot_summary_generates_strong_summary(tmp_path: Path) -> None:
    build_assessment_package(_full_source(tmp_path), tmp_path / "assessment")

    summary = generate_pilot_summary(tmp_path / "assessment")
    markdown = summary.markdown()

    assert summary.strength == "strong"
    assert "Evidence strength: `strong`" in markdown
    for section in PILOT_SUMMARY_SECTIONS:
        assert f"## {section}" in markdown
    assert "Recommend a paid-assessment or paid-pilot conversation" in markdown
    assert validate_pilot_summary_text(markdown) == ()


def test_launch_pilot_summary_handles_partial_weak_and_missing(tmp_path: Path) -> None:
    partial_source = tmp_path / "partial" / ".codetrials"
    for name in (
        "console/report.md",
        "sensor/report.md",
        "adr/report.md",
        "privacy/summary.md",
    ):
        _write_artifact(partial_source, name)
    build_assessment_package(partial_source, tmp_path / "partial-assessment")
    partial = generate_pilot_summary(tmp_path / "partial-assessment")
    assert partial.strength == "partial"
    assert "Defer paid conversion" in partial.markdown()

    weak_source = tmp_path / "weak" / ".codetrials"
    _write_artifact(weak_source, "console/report.md")
    build_assessment_package(weak_source, tmp_path / "weak-assessment")
    weak = generate_pilot_summary(tmp_path / "weak-assessment")
    assert weak.strength == "weak"
    assert "Do not recommend a paid pilot yet" in weak.markdown()

    missing = generate_pilot_summary(tmp_path / "missing-assessment")
    assert missing.strength == "missing"
    assert "No paid pilot recommendation" in missing.markdown()
    assert "No assessment manifest was found" in missing.markdown()


def test_launch_pilot_summary_does_not_fake_outcomes(tmp_path: Path) -> None:
    source = tmp_path / ".codetrials"
    _write_artifact(source, "console/report.md", "contact test@example.com token=secret\n")
    build_assessment_package(source, tmp_path / "assessment")

    out = write_pilot_summary(tmp_path / "assessment", tmp_path / "pilot-summary.md")
    text = out.read_text(encoding="utf-8").lower()

    assert "test@example.com" not in text
    assert "token=secret" not in text
    assert "customer approved" not in text
    assert "guaranteed revenue" not in text
    assert "compliance certified" not in text
    assert validate_pilot_summary_text(out.read_text(encoding="utf-8")) == ()


def test_launch_pilot_summary_report_generates_html(tmp_path: Path) -> None:
    build_assessment_package(_full_source(tmp_path), tmp_path / "assessment")
    summary_path = write_pilot_summary(tmp_path / "assessment", tmp_path / "pilot-summary.md")

    out = write_pilot_summary_report(tmp_path / "pilot-summary.html", summary_path)
    html = out.read_text(encoding="utf-8")

    assert html.startswith("<!doctype html>")
    assert "<h1>CodeTrials Launch Pilot Summary</h1>" in html
    assert "<h2>what_was_connected</h2>" in html
    assert "raw logs" not in html.lower()


def test_launch_pilot_summary_validator_flags_bad_claims() -> None:
    issues = validate_pilot_summary_text("customer approved\nraw logs\n")

    assert "customer approved" in issues
    assert "raw logs" in issues
    assert "missing section: what_was_connected" in issues


def test_launch_pilot_summary_cli_generate_and_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    build_assessment_package(_full_source(root), root / "assessment")

    generated = runner.invoke(
        app,
        [
            "launch",
            "pilot-summary",
            "generate",
            "--from",
            "assessment",
            "--out",
            "pilot-summary.md",
        ],
    )
    assert generated.exit_code == 0, generated.output
    assert "Evidence strength: `strong`" in (root / "pilot-summary.md").read_text(
        encoding="utf-8"
    )

    reported = runner.invoke(
        app,
        [
            "launch",
            "pilot-summary",
            "report",
            "--summary",
            "pilot-summary.md",
            "--out",
            "pilot-summary.html",
        ],
    )
    assert reported.exit_code == 0, reported.output
    assert "<!doctype html>" in (root / "pilot-summary.html").read_text(encoding="utf-8")
