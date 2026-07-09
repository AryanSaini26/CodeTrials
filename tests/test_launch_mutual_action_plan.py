# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit mutual action plan tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.mutual_action_plan import (
    MAP_PROFILE_ORDER,
    MAP_SECTIONS,
    generate_map,
    list_map_profiles,
    map_report_html,
    validate_map_text,
    write_map,
    write_map_report,
)
from codetrials.launch.scope import write_scope
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_map_profiles_generate_clear_timelines() -> None:
    assert list_map_profiles() == MAP_PROFILE_ORDER
    expected_final_windows = {"7-day": "Day 7", "14-day": "Day 14", "30-day": "Day 26-30"}

    for profile in MAP_PROFILE_ORDER:
        text = generate_map(profile=profile)
        result = validate_map_text(text)

        assert result.valid, result.issues
        assert result.profile == profile
        assert result.timeline_clear
        assert result.buyer_responsibilities_present
        assert result.codetrials_responsibilities_present
        assert expected_final_windows[profile] in text
        assert "paid pilot / assessment decision" in text
        for section in MAP_SECTIONS:
            assert f"## {section}" in text
        assert "## buyer responsibilities" in text
        assert "## CodeTrials responsibilities" in text
        assert "http://" not in text.lower()
        assert "https://" not in text.lower()
        assert "@" not in text


def test_launch_map_scope_reference_and_report(tmp_path: Path) -> None:
    scope_path = write_scope(tmp_path / "pilot-scope.md", "github-mcp-ci")
    map_path = write_map(tmp_path / "mutual-action-plan.md", scope_path=scope_path)
    report_path = write_map_report(tmp_path / "mutual-action-plan.html", map_path)
    html = map_report_html(map_path)

    text = map_path.read_text(encoding="utf-8")
    assert "pilot-scope.md" in text
    assert "github-mcp-ci" in text
    assert validate_map_text(text).valid
    assert "CodeTrials Mutual Action Plan Report" in html
    assert "Timeline clear: yes" in report_path.read_text(encoding="utf-8")


def test_launch_map_rejects_unknown_profile_and_invalid_scope(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unknown MAP profile"):
        generate_map(profile="90-day")

    invalid_scope = tmp_path / "bad-scope.md"
    invalid_scope.write_text("# Pilot Scope\n\nNo sections.\n", encoding="utf-8")

    with pytest.raises(ValueError, match="scope file is invalid"):
        generate_map(scope_path=invalid_scope)

    invalid_map = validate_map_text("# Mutual Action Plan\n\nContact test@example.com\n")
    assert not invalid_map.valid
    assert "contains email-like value" in invalid_map.issues
    assert "timeline table missing" in invalid_map.issues


def test_launch_map_cli_generate_from_scope_and_profile(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    scope = runner.invoke(
        app,
        ["launch", "scope", "generate", "--profile", "github-mcp-ci", "--out", "pilot-scope.md"],
    )
    assert scope.exit_code == 0, scope.output

    from_scope = runner.invoke(
        app,
        [
            "launch",
            "map",
            "generate",
            "--scope",
            "pilot-scope.md",
            "--out",
            "mutual-action-plan.md",
        ],
    )
    assert from_scope.exit_code == 0, from_scope.output
    text = (root / "mutual-action-plan.md").read_text(encoding="utf-8")
    assert "Profile: `14-day`" in text
    assert "pilot-scope.md" in text

    by_profile = runner.invoke(
        app,
        [
            "launch",
            "map",
            "generate",
            "--profile",
            "30-day",
            "--out",
            "thirty-day-map.md",
        ],
    )
    assert by_profile.exit_code == 0, by_profile.output
    assert "Day 26-30" in (root / "thirty-day-map.md").read_text(encoding="utf-8")

    report = runner.invoke(
        app,
        [
            "launch",
            "map",
            "report",
            "--map",
            "mutual-action-plan.md",
            "--out",
            "mutual-action-plan.html",
        ],
    )
    assert report.exit_code == 0, report.output
    assert "CodeTrials Mutual Action Plan Report" in (
        root / "mutual-action-plan.html"
    ).read_text(encoding="utf-8")

    bad = runner.invoke(app, ["launch", "map", "generate", "--profile", "unknown"])
    assert bad.exit_code == 2
    assert "unknown MAP profile" in bad.output
