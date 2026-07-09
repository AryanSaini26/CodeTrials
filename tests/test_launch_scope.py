# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit pilot scope generator tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.scope import (
    SCOPE_PROFILE_ORDER,
    SCOPE_SECTIONS,
    generate_scope,
    list_scope_profiles,
    scope_report_html,
    validate_scope_text,
    write_scope,
    write_scope_report,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_scope_profiles_generate_and_validate() -> None:
    assert list_scope_profiles() == SCOPE_PROFILE_ORDER
    forbidden = ("http://", "https://", "www.", "@")

    for profile in SCOPE_PROFILE_ORDER:
        text = generate_scope(profile)
        result = validate_scope_text(text)

        assert result.valid, result.issues
        assert result.profile == profile
        assert result.privacy_boundaries_present
        assert result.source_free
        assert "privacy boundaries" in text
        assert "source-free by default" in text
        for section in SCOPE_SECTIONS:
            assert f"## {section}" in text
        assert not any(term in text.lower() for term in forbidden)


def test_launch_scope_unknown_profile_and_invalid_text() -> None:
    try:
        generate_scope("unknown")
    except ValueError as error:
        assert "unknown scope profile" in str(error)
    else:  # pragma: no cover - defensive assertion
        raise AssertionError("expected unknown profile to fail")

    result = validate_scope_text("# Pilot Scope\n\nContact test@example.com\n")

    assert not result.valid
    assert "missing profile" in result.issues
    assert "contains email-like value" in result.issues
    assert "missing section: privacy boundaries" in result.issues


def test_launch_scope_write_and_report(tmp_path: Path) -> None:
    scope_path = write_scope(tmp_path / "pilot-scope.md", "github-mcp-ci")
    report_path = write_scope_report(tmp_path / "pilot-scope.html", scope_path)
    html = scope_report_html(scope_path)

    assert validate_scope_text(scope_path.read_text(encoding="utf-8")).valid
    assert "CodeTrials Pilot Scope Report" in html
    assert "github-mcp-ci" in report_path.read_text(encoding="utf-8")
    assert "<td>privacy boundaries</td><td>yes</td>" in html


def test_launch_scope_cli_generate_validate_and_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    for profile in ("github-mcp-ci", "github-only", "mcp-security"):
        out = Path(f"{profile}-pilot-scope.md")
        generated = runner.invoke(
            app,
            ["launch", "scope", "generate", "--profile", profile, "--out", str(out)],
        )
        assert generated.exit_code == 0, generated.output
        assert profile in (root / out).read_text(encoding="utf-8")

        validated = runner.invoke(app, ["launch", "scope", "validate", str(out)])
        assert validated.exit_code == 0, validated.output
        assert "Pilot scope valid" in validated.output

    report = runner.invoke(
        app,
        [
            "launch",
            "scope",
            "report",
            "--scope",
            "github-mcp-ci-pilot-scope.md",
            "--out",
            "pilot-scope.html",
        ],
    )
    assert report.exit_code == 0, report.output
    assert "CodeTrials Pilot Scope Report" in (root / "pilot-scope.html").read_text(
        encoding="utf-8"
    )

    bad = runner.invoke(app, ["launch", "scope", "generate", "--profile", "unknown"])
    assert bad.exit_code == 2
    assert "unknown scope profile" in bad.output
