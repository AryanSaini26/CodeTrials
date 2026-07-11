# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface demo microsite tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.demo_site import (
    DEMO_SITE_PAGES,
    generate_demo_site,
    render_demo_index,
    render_demo_page,
    validate_demo_site,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_market_demo_site_rendered_pages_are_source_free_and_link_reports() -> None:
    index = render_demo_index()

    assert index.startswith("<!doctype html>")
    assert "local_demo" in index
    assert "../reports/index.html" in index
    assert "production adoption" in index
    for page in DEMO_SITE_PAGES:
        html = render_demo_page(page)
        assert f"{page}.html" in html
        assert "source-free" in html
        assert "../reports/index.html" in html
        assert "local_demo" in html


def test_market_demo_site_generate_and_validate(tmp_path: Path) -> None:
    out = generate_demo_site(
        tmp_path / "site" / "demo",
        scenario="ai-coding-agent-security-assessment",
    )

    assert (out / "index.html").is_file()
    for page in DEMO_SITE_PAGES:
        assert (out / f"{page}.html").is_file()
    assert validate_demo_site(out) == []


def test_market_demo_site_validation_rejects_missing_or_unsafe(tmp_path: Path) -> None:
    assert "not found" in validate_demo_site(tmp_path / "missing")[0]

    out = generate_demo_site(tmp_path / "demo")
    (out / "overview.html").write_text("<html>unsafe</html>", encoding="utf-8")
    issues = validate_demo_site(out)
    assert "overview.html missing local_demo/sample label" in issues
    assert "overview.html missing sample report link" in issues
    assert "overview.html missing source-free language" in issues

    with pytest.raises(ValueError, match="unsupported demo site scenario"):
        generate_demo_site(tmp_path / "bad", scenario="everything-platform")
    with pytest.raises(ValueError, match="unsupported demo site page"):
        render_demo_page("unknown")


def test_market_demo_site_cli_generate_validate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "demo-site", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("generate", "validate"):
        assert command in help_result.output

    generate_result = runner.invoke(
        app,
        [
            "market",
            "demo-site",
            "generate",
            "--scenario",
            "ai-coding-agent-security-assessment",
            "--out",
            "site/demo",
        ],
    )
    assert generate_result.exit_code == 0, generate_result.output
    assert (root / "site" / "demo" / "index.html").is_file()

    validate_result = runner.invoke(app, ["market", "demo-site", "validate", "site/demo"])
    assert validate_result.exit_code == 0, validate_result.output
    assert "Demo microsite valid" in validate_result.output

    bad_result = runner.invoke(app, ["market", "demo-site", "validate", "missing"])
    assert bad_result.exit_code == 1
    assert "not found" in bad_result.output
