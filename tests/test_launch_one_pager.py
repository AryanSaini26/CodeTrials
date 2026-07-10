# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit buyer one-pager tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.one_pager import (
    FORBIDDEN_ONE_PAGER_CLAIMS,
    ONE_PAGER_SECTIONS,
    generate_one_pager,
    render_one_pager,
    validate_one_pager_text,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_one_pager_generates_markdown_sections() -> None:
    markdown = generate_one_pager().markdown()

    assert "# CodeTrials AI Coding Agent Security Assessment" in markdown
    assert "Label: local_demo" in markdown
    for section in ONE_PAGER_SECTIONS:
        assert f"## {section}" in markdown
    assert "20-minute feedback call" in markdown
    assert validate_one_pager_text(markdown) == ()


def test_launch_one_pager_generates_html_sections() -> None:
    html = render_one_pager("html")

    assert html.startswith("<!doctype html>")
    assert "<h1>CodeTrials AI Coding Agent Security Assessment</h1>" in html
    for section in ONE_PAGER_SECTIONS:
        assert f"<h2>{section}</h2>" in html
    assert validate_one_pager_text(html) == ()


def test_launch_one_pager_is_buyer_friendly_and_private() -> None:
    text = render_one_pager("markdown").lower()

    assert "source-free" in text
    assert "privacy model" in text
    assert "what the assessment delivers" in text
    assert "buyer-facing" in text
    for claim in FORBIDDEN_ONE_PAGER_CLAIMS:
        assert claim not in text


def test_launch_one_pager_rejects_unknown_format() -> None:
    with pytest.raises(ValueError, match="unknown one-pager format"):
        render_one_pager("pdf")


def test_launch_one_pager_privacy_validator_flags_bad_claims() -> None:
    issues = validate_one_pager_text("trusted by teams\nstores raw logs\n")

    assert "trusted by" in issues
    assert "stores raw logs" in issues
    assert "missing section: headline" in issues


def test_launch_one_pager_cli_generates_markdown_and_html(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    markdown = runner.invoke(
        app,
        ["launch", "one-pager", "generate", "--out", "buyer-one-pager.md"],
    )
    assert markdown.exit_code == 0, markdown.output
    markdown_text = (root / "buyer-one-pager.md").read_text(encoding="utf-8")
    assert "## headline" in markdown_text
    assert "## call to action" in markdown_text

    html = runner.invoke(
        app,
        [
            "launch",
            "one-pager",
            "generate",
            "--format",
            "html",
            "--out",
            "buyer-one-pager.html",
        ],
    )
    assert html.exit_code == 0, html.output
    html_text = (root / "buyer-one-pager.html").read_text(encoding="utf-8")
    assert "<!doctype html>" in html_text
    assert "<h2>privacy model</h2>" in html_text
