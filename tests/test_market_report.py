# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface readiness report tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.report import (
    MARKET_REPORT_SECTIONS,
    build_market_report,
    market_report_schema,
    render_market_report,
    validate_market_report_text,
    write_market_report,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _write_market_workspace(root: Path) -> Path:
    latest = root / ".codetrials" / "market" / "latest"
    (latest / "reports").mkdir(parents=True)
    for relative in (
        "positioning.json",
        "landing-page.md",
        "landing-page.html",
        "demo-request-schema.json",
        "pipeline.json",
        "discovery-call-plan.md",
        "call-notes-template.md",
        "pilot-conversion-plan.md",
        "market-analytics-schema.json",
        "market-analytics-sample.jsonl",
        "public-launch-checklist.md",
    ):
        (latest / relative).write_text(
            "local_demo sample source-free market readiness placeholder",
            encoding="utf-8",
        )
    (latest / "reports" / "index.html").write_text(
        "<html><body>local_demo sample report gallery</body></html>",
        encoding="utf-8",
    )
    (latest / "public-asset-validation.json").write_text(
        "{\n"
        '  "schema_version": "1.0",\n'
        '  "state": "public_assets_valid",\n'
        f'  "root": "{latest.as_posix()}",\n'
        '  "checked_files": ["index.html"],\n'
        '  "skipped_files": [],\n'
        '  "issues": [],\n'
        '  "summary": "Public assets valid: checked 1 text file(s)."\n'
        "}\n",
        encoding="utf-8",
    )
    return latest


def test_market_report_schema_and_renderers_are_source_free(tmp_path: Path) -> None:
    latest = _write_market_workspace(tmp_path)

    report = build_market_report(latest)
    assert report.readiness == "launch_ready"
    assert report.present_sections == report.total_sections
    assert market_report_schema()["title"] == "MarketReport"

    markdown = render_market_report(latest, "markdown")
    html = render_market_report(latest, "html")
    for section in MARKET_REPORT_SECTIONS:
        assert f"## {section}" in markdown
        assert f"<h2>{section}</h2>" in html
    assert "local_demo / sample" in markdown
    assert "founder/operator" in markdown
    assert validate_market_report_text(markdown) == ()
    assert validate_market_report_text(html) == ()


def test_market_report_tracks_missing_and_invalid_artifacts(tmp_path: Path) -> None:
    latest = tmp_path / ".codetrials" / "market" / "latest"
    latest.mkdir(parents=True)
    (latest / "positioning.json").write_text("local_demo sample", encoding="utf-8")
    (latest / "public-asset-validation.json").write_text("not-json", encoding="utf-8")

    report = build_market_report(latest)
    sections = {section.key: section for section in report.sections}
    assert report.readiness == "needs_follow_up"
    assert sections["positioning_summary"].status == "present"
    assert sections["landing_page_summary"].status == "missing"
    assert sections["public_asset_validation"].status == "invalid"


def test_market_report_validation_rejects_private_and_unsupported_claims() -> None:
    text = render_market_report(Path("missing"), "markdown")
    unsafe = (
        text
        + "\nTrusted by customer logos. Contact buyer@example.invalid with "
        "https://example.invalid and AKIA1234567890ABCDEF."
    )

    issues = validate_market_report_text(unsafe)
    assert "trusted by" in issues
    assert "contains private-contact text" in issues
    assert "contains external URL text" in issues
    assert "contains secret-like text" in issues


def test_market_report_cli_generates_html_and_markdown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _write_market_workspace(root)

    html = runner.invoke(app, ["market", "report", "--out", "market-report.html"])
    assert html.exit_code == 0, html.output
    assert (root / "market-report.html").read_text(encoding="utf-8").startswith("<!doctype html>")

    markdown = runner.invoke(
        app,
        ["market", "report", "--format", "markdown", "--out", "market-report.md"],
    )
    assert markdown.exit_code == 0, markdown.output
    text = (root / "market-report.md").read_text(encoding="utf-8")
    assert "# CodeTrials Market Readiness Report" in text
    for section in MARKET_REPORT_SECTIONS:
        assert f"## {section}" in text

    custom = write_market_report(
        root / "custom-market-report.md",
        root / ".codetrials" / "market" / "latest",
        "markdown",
    )
    assert custom.is_file()
