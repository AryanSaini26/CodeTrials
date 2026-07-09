# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit discovery question generator tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.discovery import (
    QUESTION_CATEGORIES,
    discovery_guide,
    discovery_questions,
    write_guide,
    write_questions,
)
from codetrials.launch.personas import PERSONA_ORDER
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_discovery_questions_cover_every_persona() -> None:
    forbidden = ("http://", "https://", "www.", "@")
    manipulative = ("guarantee", "fear", "must buy", "only solution")

    for persona_id in PERSONA_ORDER:
        text = discovery_questions(persona_id)
        assert f"--persona {persona_id}" not in text
        assert "Source-free guidance" in text
        assert "neutral discovery prompts" in text
        assert persona_id.replace("_", " ") in text.lower() or persona_id in text
        for category, _question in QUESTION_CATEGORIES:
            assert category in text
        assert not any(term in text.lower() for term in forbidden)
        assert not any(term in text.lower() for term in manipulative)


def test_launch_discovery_guide_and_writes(tmp_path: Path) -> None:
    guide = discovery_guide()
    questions_path = write_questions(tmp_path / "questions.md", "platform-lead")
    guide_path = write_guide(tmp_path / "guide.md")

    assert "CodeTrials Launch Discovery Guide" in guide
    assert "platform_lead" in questions_path.read_text(encoding="utf-8")
    assert "Core question categories" in guide_path.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="unknown persona"):
        discovery_questions("unknown")


def test_launch_discovery_cli_questions_and_guide(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    questions = runner.invoke(
        app,
        [
            "launch",
            "discovery",
            "questions",
            "--persona",
            "appsec",
            "--out",
            "discovery-questions.md",
        ],
    )
    assert questions.exit_code == 0, questions.output
    assert "Application Security" in (root / "discovery-questions.md").read_text(encoding="utf-8")

    guide = runner.invoke(
        app,
        ["launch", "discovery", "guide", "--out", "discovery-guide.md"],
    )
    assert guide.exit_code == 0, guide.output
    assert "CodeTrials Launch Discovery Guide" in (
        root / "discovery-guide.md"
    ).read_text(encoding="utf-8")

    bad = runner.invoke(app, ["launch", "discovery", "questions", "--persona", "unknown"])
    assert bad.exit_code == 2
    assert "unknown persona" in bad.output
