# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit proposal tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.proposal import (
    FORBIDDEN_PROPOSAL_CLAIMS,
    PROPOSAL_SECTIONS,
    PROPOSAL_TIERS,
    generate_proposal,
    get_proposal_profile,
    validate_proposal_text,
    write_proposal,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_launch_proposal_generates_all_required_sections_for_all_tiers() -> None:
    for tier in PROPOSAL_TIERS:
        proposal = generate_proposal(tier)
        lowered = proposal.lower()

        assert get_proposal_profile(tier).pricing_band in proposal
        for section in PROPOSAL_SECTIONS:
            assert f"## {section.lower()}" in lowered
        assert "source-free" in lowered
        assert "success criteria" in lowered
        assert validate_proposal_text(proposal) == ()


def test_launch_proposal_includes_required_content() -> None:
    proposal = generate_proposal("paid-assessment").lower()

    assert "assessment package" in proposal
    assert "deliverables" in proposal
    assert "privacy boundaries" in proposal
    assert "timeline" in proposal
    assert "pricing tier" in proposal
    assert "limitations" in proposal


def test_launch_proposal_has_no_unsupported_claims() -> None:
    proposal = generate_proposal("serious-paid-pilot").lower()

    for claim in FORBIDDEN_PROPOSAL_CLAIMS:
        assert claim not in proposal
    assert "not a legal opinion" in proposal
    assert "compliance attestation" in proposal


def test_launch_proposal_rejects_unknown_tier() -> None:
    with pytest.raises(ValueError, match="unknown proposal tier"):
        generate_proposal("enterprise")


def test_launch_proposal_writer(tmp_path: Path) -> None:
    out = write_proposal(tmp_path / "proposal.md", "design-partner")

    assert out.is_file()
    assert "Design Partner" in out.read_text(encoding="utf-8")


def test_launch_proposal_cli_generates_requested_tiers(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    for tier, filename in (
        ("design-partner", "proposal.md"),
        ("paid-assessment", "paid-assessment-proposal.md"),
        ("serious-paid-pilot", "serious-paid-pilot-proposal.md"),
    ):
        result = runner.invoke(
            app,
            ["launch", "proposal", "generate", "--tier", tier, "--out", filename],
        )
        assert result.exit_code == 0, result.output
        text = (root / filename).read_text(encoding="utf-8")
        assert get_proposal_profile(tier).pricing_band in text
        assert "## deliverables" in text.lower()
