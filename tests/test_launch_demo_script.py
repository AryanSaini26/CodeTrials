# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit demo script tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.demo_script import (
    DEMO_FLOW,
    DEMO_SCRIPT_LENGTHS,
    FORBIDDEN_DEMO_CLAIMS,
    generate_demo_script,
    list_demo_script_lengths,
    validate_demo_script_text,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_demo_script_generates_every_length() -> None:
    assert list_demo_script_lengths() == DEMO_SCRIPT_LENGTHS

    scripts = {length: generate_demo_script(length).markdown() for length in DEMO_SCRIPT_LENGTHS}
    assert tuple(scripts) == ("3min", "10min", "30min")
    assert len(set(scripts.values())) == 3

    for length, script in scripts.items():
        assert f"CodeTrials Launch Demo Script ({length})" in script
        assert "Label: local_demo" in script
        assert "AI Coding Agent Security Assessment" in script
        for section in DEMO_FLOW:
            assert f"## {section}" in script
        assert validate_demo_script_text(script) == ()


def test_launch_demo_scripts_avoid_module_overload() -> None:
    three = generate_demo_script("3min").markdown()
    ten = generate_demo_script("10min").markdown()
    thirty = generate_demo_script("30min").markdown()

    assert len(three.split()) < 520
    assert len(ten.split()) < 820
    assert len(thirty.split()) < 1250
    for script in (three, ten, thirty):
        assert script.count("CodeTrials") < 8
        assert "do not claim" in script
        assert "not a compliance certification" in script or "not certification" in script


def test_launch_demo_script_rejects_unknown_length() -> None:
    with pytest.raises(ValueError, match="unknown demo script length"):
        generate_demo_script("90min")


def test_launch_demo_script_privacy_validator_flags_bad_claims() -> None:
    issues = validate_demo_script_text("customer approved\nraw logs\n")

    assert "customer approved" in issues
    assert "raw logs" in issues
    assert "missing section: problem" in issues

    for claim in FORBIDDEN_DEMO_CLAIMS:
        assert claim not in generate_demo_script("10min").markdown().lower()


def test_launch_demo_script_cli_generates_requested_examples(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    for length, filename in (
        ("3min", "demo-script-3min.md"),
        ("10min", "demo-script-10min.md"),
        ("30min", "demo-script-30min.md"),
    ):
        result = runner.invoke(
            app,
            ["launch", "demo-script", "generate", "--length", length, "--out", filename],
        )
        assert result.exit_code == 0, result.output
        text = (root / filename).read_text(encoding="utf-8")
        assert f"CodeTrials Launch Demo Script ({length})" in text
        assert "## problem" in text
        assert "## next steps" in text
