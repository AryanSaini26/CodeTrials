# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit aggregate report tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.report import (
    LAUNCH_REPORT_SECTIONS,
    build_launch_report,
    render_launch_report,
    validate_launch_report_text,
    write_launch_report,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _write(root: Path, relative: str, text: str = "source-free\n") -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _launch_workspace(root: Path) -> Path:
    latest = root / ".codetrials" / "launch" / "latest"
    for relative in (
        "qualification-score.json",
        "pilot-scope.md",
        "mutual-action-plan.md",
        "success-criteria.json",
        "assessment/executive-summary.md",
        "launch-security-review-package/README.md",
        "proposal.md",
        "outreach/appsec-email.md",
        "pilot-summary.md",
        "case-study-draft.md",
    ):
        _write(latest, relative)
    return latest


def test_launch_report_generates_html_and_markdown(tmp_path: Path) -> None:
    latest = _launch_workspace(tmp_path)
    report = build_launch_report(latest)

    assert report.readiness == "launch_ready"
    assert report.present_count == report.total_count

    markdown = render_launch_report(latest, "markdown")
    html = render_launch_report(latest, "html")

    for section in LAUNCH_REPORT_SECTIONS:
        assert f"## {section}" in markdown
        assert f"<h2>{section}</h2>" in html
    assert "launch_ready" in markdown
    assert "<!doctype html>" in html
    assert validate_launch_report_text(markdown) == ()
    assert validate_launch_report_text(html) == ()


def test_launch_report_handles_missing_artifacts_honestly(tmp_path: Path) -> None:
    latest = tmp_path / ".codetrials" / "launch" / "latest"
    _write(latest, "qualification-score.json")

    report = build_launch_report(latest)
    markdown = report.markdown()

    assert report.readiness == "incomplete"
    assert "1/10" in markdown
    assert "Artifact category `pilot_scope` is missing." in markdown
    assert "Missing artifacts are stated honestly." in markdown


def test_launch_report_rejects_fake_claims() -> None:
    issues = validate_launch_report_text("customer approved\nguaranteed ROI\n")

    assert "customer approved" in issues
    assert "guaranteed roi" in issues
    assert "missing section: executive_summary" in issues


def test_launch_report_rejects_unknown_format(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown launch report format"):
        render_launch_report(tmp_path, "pdf")


def test_launch_report_writer_and_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    latest = _launch_workspace(root)

    out = write_launch_report(root / "launch-report.md", latest, "markdown")
    assert out.is_file()
    assert "## executive_summary" in out.read_text(encoding="utf-8")

    html_result = runner.invoke(
        app,
        ["launch", "report", "--from", str(latest), "--out", "launch-report.html"],
    )
    assert html_result.exit_code == 0, html_result.output
    assert "<!doctype html>" in (root / "launch-report.html").read_text(encoding="utf-8")

    markdown_result = runner.invoke(
        app,
        [
            "launch",
            "report",
            "--format",
            "markdown",
            "--from",
            str(latest),
            "--out",
            "launch-report.md",
        ],
    )
    assert markdown_result.exit_code == 0, markdown_result.output
    assert "## recommended_next_steps" in (root / "launch-report.md").read_text(
        encoding="utf-8"
    )
