# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit outreach tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.outreach import (
    FOLLOWUP_STAGES,
    FORBIDDEN_OUTREACH_CLAIMS,
    generate_all_emails,
    generate_all_followups,
    generate_all_linkedin,
    generate_email,
    generate_followup,
    validate_outreach_text,
)
from codetrials.launch.personas import PERSONA_ORDER, get_persona
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_outreach_generates_email_for_every_persona() -> None:
    emails = generate_all_emails()

    assert tuple(email.persona_id for email in emails) == PERSONA_ORDER
    for email in emails:
        markdown = email.markdown()
        assert "20-minute feedback call" in markdown
        assert "not a sales pitch" in markdown
        assert validate_outreach_text(markdown) == ()
        assert len(markdown.split()) < 170


def test_launch_outreach_is_persona_specific() -> None:
    appsec = generate_email("appsec").markdown()
    platform = generate_email("platform-lead").markdown()
    startup = generate_email("startup-cto").markdown()

    assert get_persona("appsec").title in appsec
    assert get_persona("platform_lead").title in platform
    assert get_persona("startup_cto").title in startup
    assert appsec != platform
    assert platform != startup


def test_launch_outreach_generates_linkedin_for_every_persona() -> None:
    messages = generate_all_linkedin()

    assert tuple(message.key for message in messages) == PERSONA_ORDER
    for message in messages:
        markdown = message.markdown()
        assert "20-minute feedback call" in markdown
        assert "not a pitch" in markdown
        assert len(markdown.split()) < 85
        assert validate_outreach_text(markdown) == ()


def test_launch_outreach_generates_followups_for_every_stage() -> None:
    followups = generate_all_followups()

    assert tuple(message.key for message in followups) == FOLLOWUP_STAGES
    for message in followups:
        markdown = message.markdown()
        assert "20-minute feedback call" in markdown
        assert len(markdown.split()) < 95
        assert validate_outreach_text(markdown) == ()


def test_launch_outreach_has_no_spammy_or_fake_traction_claims() -> None:
    combined = "\n".join(
        message.markdown().lower()
        for message in (
            *generate_all_emails(),
            *generate_all_linkedin(),
            *generate_all_followups(),
        )
    )

    for claim in FORBIDDEN_OUTREACH_CLAIMS:
        assert claim not in combined
    assert "logo" not in combined


def test_launch_outreach_rejects_unknown_persona() -> None:
    with pytest.raises(ValueError, match="unknown persona"):
        generate_email("fake-buyer")


def test_launch_outreach_rejects_unknown_followup_stage() -> None:
    with pytest.raises(ValueError, match="unknown follow-up stage"):
        generate_followup("after-funding")


def test_launch_outreach_cli_generates_requested_examples(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    for persona, filename in (
        ("appsec", "appsec-email.md"),
        ("platform-lead", "platform-email.md"),
        ("startup-cto", "cto-email.md"),
    ):
        result = runner.invoke(
            app,
            ["launch", "outreach", "email", "--persona", persona, "--out", filename],
        )
        assert result.exit_code == 0, result.output
        text = (root / filename).read_text(encoding="utf-8")
        assert "20-minute feedback call" in text
        assert get_persona(persona).title in text


def test_launch_outreach_cli_generates_linkedin_and_followups(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    linkedin = runner.invoke(
        app,
        ["launch", "outreach", "linkedin", "--persona", "appsec", "--out", "appsec-linkedin.md"],
    )
    assert linkedin.exit_code == 0, linkedin.output
    assert "Application Security" in (root / "appsec-linkedin.md").read_text(
        encoding="utf-8"
    )

    for stage, filename in (
        ("post-demo", "followup-post-demo.md"),
        ("no-response", "followup-no-response.md"),
        ("pilot-proposal", "followup-pilot-proposal.md"),
    ):
        result = runner.invoke(
            app,
            ["launch", "outreach", "followup", "--stage", stage, "--out", filename],
        )
        assert result.exit_code == 0, result.output
        text = (root / filename).read_text(encoding="utf-8")
        assert "20-minute feedback call" in text
        assert stage in text
