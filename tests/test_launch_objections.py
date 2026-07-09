# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit objection handling tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.objections import (
    OBJECTION_ORDER,
    get_objection,
    list_objections,
    objection_markdown,
    validate_objection_library,
    write_objection_markdown,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_objection_library_is_complete_honest_and_evidence_backed() -> None:
    answers = list_objections()
    assert tuple(answer.id for answer in answers) == OBJECTION_ORDER
    assert validate_objection_library() == ()

    forbidden = ("guaranteed", "guarantee", "zero risk", "fully compliant", "certified")
    for answer in answers:
        assert answer.short_answer
        assert answer.evidence
        assert answer.limitations
        assert answer.buyer_next_step
        text = " ".join(
            [answer.short_answer, *answer.evidence, *answer.limitations, answer.buyer_next_step]
        ).lower()
        assert not any(term in text for term in forbidden)


def test_launch_objection_show_and_markdown(tmp_path: Path) -> None:
    answer = get_objection("data-privacy")
    markdown = objection_markdown("appsec")
    path = write_objection_markdown(tmp_path / "objection-handling.md", "platform-lead")

    assert answer.id == "data_privacy"
    assert "Application Security" in markdown
    assert "Data privacy" in markdown
    assert "Objection id: `data_privacy`" in markdown
    assert "Platform Engineering" in path.read_text(encoding="utf-8")

    with pytest.raises(ValueError, match="unknown objection"):
        get_objection("unknown")
    with pytest.raises(ValueError, match="unknown persona"):
        objection_markdown("unknown")


def test_launch_objections_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    listed = runner.invoke(app, ["launch", "objections", "list"])
    assert listed.exit_code == 0, listed.output
    assert "data_privacy" in listed.output
    assert "build_vs_buy" in listed.output

    shown = runner.invoke(app, ["launch", "objections", "show", "data-privacy"])
    assert shown.exit_code == 0, shown.output
    assert "Data privacy" in shown.output

    generated = runner.invoke(
        app,
        [
            "launch",
            "objections",
            "generate",
            "--persona",
            "appsec",
            "--out",
            "objection-handling.md",
        ],
    )
    assert generated.exit_code == 0, generated.output
    text = (root / "objection-handling.md").read_text(encoding="utf-8")
    assert "Launch Objection Handling: Application Security" in text
    assert "unsupported" not in text.lower()

    bad = runner.invoke(app, ["launch", "objections", "show", "unknown"])
    assert bad.exit_code == 2
    assert "unknown objection" in bad.output
