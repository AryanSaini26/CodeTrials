# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 6: founder-led outreach messaging."""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.founder_outreach import (
    enterprise_outreach,
    five_touch_sequence,
    outreach_execution_checklist,
    partner_outreach,
    phase6_summary,
    vendor_outreach,
    write_outreach_pack,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def test_vendor_enterprise_and_partner_outreach_are_narrow() -> None:
    vendor = vendor_outreach()
    enterprise = enterprise_outreach()
    partner = partner_outreach()

    assert vendor["persona"] == "agent_vendor"
    assert "enterprise deployments slow down" in str(vendor["message"])
    assert "source-free Assurance Passport" in str(vendor["message"])
    assert "every technical capability" in str(vendor["do_not_lead_with"])

    assert enterprise["persona"] == "enterprise_security"
    assert "local policy control" in str(enterprise["message"])
    assert "sandbox-evaluation" in str(enterprise["message"])

    assert partner["persona"] == "channel_partner"
    assert "technical assurance layer" in str(partner["positioning"])
    assert "MCP implementation partners" in str(partner["target_partners"])


def test_five_touch_sequence_and_human_boundary() -> None:
    sequence = five_touch_sequence()
    assert len(cast("list[object]", sequence["touches"])) == 5
    assert sequence["automation_boundary"] == (
        "CodeTrials generates templates only; Aryan sends messages manually."
    )
    targets = sequence["human_execution_target"]
    assert isinstance(targets, dict)
    assert targets["personalized_messages_per_weekday"] == 10

    checklist = outreach_execution_checklist()
    assert checklist["human_only"] is True
    assert "do not fabricate pipeline" in str(checklist["items"])


def test_outreach_pack_and_summary(tmp_path: Path) -> None:
    summary = phase6_summary()
    assert summary["code_tickets"] == ["030", "031", "032", "033"]
    assert summary["human_tickets"] == ["034"]
    assert summary["human_outreach_not_sent_by_code"] is True

    target = write_outreach_pack(tmp_path / "outreach")
    assert (target / "vendor-outreach.json").is_file()
    assert (target / "enterprise-outreach.json").is_file()
    assert (target / "partner-outreach.json").is_file()
    assert (target / "five-touch-sequence.json").is_file()


def test_founder_outreach_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    for command, expected in (
        ("vendor", "enterprise deployments slow down"),
        ("enterprise", "local policy control"),
        ("partner", "technical assurance layer"),
        ("sequence", "relevant_observation"),
        ("checklist", "human_only"),
    ):
        result = runner.invoke(app, ["commercial", "founder-outreach", command])
        assert result.exit_code == 0, result.output
        assert expected in result.output

    pack = runner.invoke(app, ["commercial", "founder-outreach", "pack", "--out", "outreach"])
    assert pack.exit_code == 0, pack.output
    assert (root / "outreach" / "phase6-summary.json").is_file()
