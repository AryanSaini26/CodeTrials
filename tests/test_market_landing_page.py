# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface landing page tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.landing_page import (
    LANDING_PAGE_SECTIONS,
    PRIMARY_CTA,
    render_landing_page_html,
    render_landing_page_markdown,
    validate_landing_page,
    validate_landing_page_text,
    write_landing_page,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_landing_page_markdown_has_required_sections_and_one_cta() -> None:
    markdown = render_landing_page_markdown()
    lowered = markdown.lower()

    assert markdown.startswith("# CodeTrials AI Coding Agent Security Assessment")
    for section in LANDING_PAGE_SECTIONS:
        if section == "hero":
            continue
        assert f"## {section.replace('_', ' ').title()}".lower() in lowered
    assert markdown.count(PRIMARY_CTA) == 2
    assert "## Privacy Model" in markdown
    assert "## Sample Outputs" in markdown
    assert validate_landing_page_text(markdown) == []


def test_market_landing_page_html_and_validation(tmp_path: Path) -> None:
    html = render_landing_page_html()
    assert html.startswith("<!doctype html>")
    assert "CodeTrials AI Coding Agent Security Assessment" in html

    markdown_path = write_landing_page(tmp_path / "landing-page.md")
    html_path = write_landing_page(tmp_path / "landing-page.html", format_name="html")
    assert validate_landing_page(markdown_path) == []
    assert html_path.read_text(encoding="utf-8").startswith("<!doctype html>")

    missing = tmp_path / "missing.md"
    assert "not found" in validate_landing_page(missing)[0]


def test_market_landing_page_rejects_fake_claims_and_bad_profile(tmp_path: Path) -> None:
    bad = render_landing_page_markdown().replace(
        "source-free telemetry",
        "all-in-one platform trusted by customers",
    )
    issues = validate_landing_page_text(bad)
    assert "all-in-one platform" in issues
    assert "trusted by" in issues

    with pytest.raises(ValueError, match="unsupported landing page profile"):
        render_landing_page_markdown("enterprise-everything")
    with pytest.raises(ValueError, match="unsupported landing page format"):
        write_landing_page(tmp_path / "landing-page.pdf", format_name="pdf")


def test_market_landing_page_cli_generate_validate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "landing-page", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("generate", "validate"):
        assert command in help_result.output

    markdown_result = runner.invoke(app, ["market", "landing-page", "generate", "--out", "page.md"])
    assert markdown_result.exit_code == 0, markdown_result.output
    assert (root / "page.md").is_file()

    validate_result = runner.invoke(app, ["market", "landing-page", "validate", "page.md"])
    assert validate_result.exit_code == 0, validate_result.output
    assert "Landing page valid" in validate_result.output

    html_result = runner.invoke(
        app,
        ["market", "landing-page", "generate", "--format", "html", "--out", "page.html"],
    )
    assert html_result.exit_code == 0, html_result.output
    assert "<!doctype html>" in (root / "page.html").read_text(encoding="utf-8")

    bad_path = root / "bad.md"
    bad_path.write_text("# CodeTrials AI Coding Agent Security Assessment\n", encoding="utf-8")
    bad_result = runner.invoke(app, ["market", "landing-page", "validate", "bad.md"])
    assert bad_result.exit_code == 1
    assert "Invalid landing page" in bad_result.output
