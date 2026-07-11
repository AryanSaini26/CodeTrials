# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.1 Public Launch Surface docs entrypoint tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.market.docs_entry import (
    DOCS_ENTRY_SECTIONS,
    render_docs_entry,
    validate_docs_entry,
    validate_docs_entry_text,
    write_docs_entry,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _create_core_docs(root: Path) -> None:
    paths = [
        root / "README.md",
        root / "docs" / "architecture.md",
        root / "docs" / "architecture" / "ai-coding-agent-security-assessment.md",
        root / "docs" / "engineering" / "v3.1-public-launch-surface-integration-map.md",
        root / "docs" / "security" / "launch-privacy-boundaries.md",
        root / "docs" / "security" / "redaction.md",
        root / "docs" / "security" / "data-handling.md",
        root / "docs" / "sales" / "pilot-scope.md",
        root / "docs" / "sales" / "paid-pilot-offer.md",
        root / "docs" / "sales" / "pilot-success-criteria.md",
    ]
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {path.stem}\n", encoding="utf-8")


def test_market_docs_entry_render_has_sections_links_and_privacy() -> None:
    text = render_docs_entry()

    assert text.startswith("# Start Here")
    assert "local_demo / sample" in text
    assert "source-free" in text
    for section in DOCS_ENTRY_SECTIONS:
        assert f"<!-- section: {section} -->" in text
    assert "../README.md" in text
    assert "architecture/ai-coding-agent-security-assessment.md" in text
    assert "../site/demo/index.html" in text
    assert "../site/reports/index.html" in text


def test_market_docs_entry_write_and_validate(tmp_path: Path) -> None:
    _create_core_docs(tmp_path)
    path = write_docs_entry(tmp_path / "docs" / "start-here.md")

    assert path.is_file()
    assert validate_docs_entry(path) == []


def test_market_docs_entry_validation_rejects_missing_broken_and_unsafe(
    tmp_path: Path,
) -> None:
    assert "not found" in validate_docs_entry(tmp_path / "missing.md")[0]

    _create_core_docs(tmp_path)
    text = render_docs_entry().replace("../README.md", "../MISSING.md")
    issues = validate_docs_entry_text(text, base_dir=tmp_path / "docs")
    assert "missing required link ../README.md" in issues
    assert "broken or unsafe link ../MISSING.md" in issues

    unsafe = render_docs_entry().replace(
        "local_demo/sample fixtures",
        "local_demo/sample fixtures trusted by customers AKIA1234567890ABCDEF",
    )
    unsafe_issues = validate_docs_entry_text(unsafe, base_dir=tmp_path / "docs")
    assert "contains secret-like text" in unsafe_issues
    assert "trusted by" in unsafe_issues


def test_market_docs_entry_rejects_absolute_urls_and_emails(tmp_path: Path) -> None:
    _create_core_docs(tmp_path)
    text = render_docs_entry() + "\nContact buyer@example.invalid or https://example.invalid\n"

    issues = validate_docs_entry_text(text, base_dir=tmp_path / "docs")
    assert "contains email-like text" in issues
    assert "contains absolute URL" in issues


def test_market_docs_entry_cli_generate_validate(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    _create_core_docs(root)
    monkeypatch.chdir(root)

    help_result = runner.invoke(app, ["market", "docs-entry", "--help"])
    assert help_result.exit_code == 0, help_result.output
    for command in ("generate", "validate"):
        assert command in help_result.output

    generate_result = runner.invoke(
        app,
        ["market", "docs-entry", "generate", "--out", "docs/start-here.md"],
    )
    assert generate_result.exit_code == 0, generate_result.output
    assert (root / "docs" / "start-here.md").is_file()

    validate_result = runner.invoke(app, ["market", "docs-entry", "validate", "docs/start-here.md"])
    assert validate_result.exit_code == 0, validate_result.output
    assert "Docs entrypoint valid" in validate_result.output

    bad_result = runner.invoke(app, ["market", "docs-entry", "validate", "missing.md"])
    assert bad_result.exit_code == 1
    assert "not found" in bad_result.output
