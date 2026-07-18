# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 7: discovery and market validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.discovery_validation import (
    SCORE_DIMENSIONS,
    discovery_scorecard_template,
    enterprise_discovery_guide,
    interview_execution_checklist,
    market_gate_a,
    phase7_summary,
    score_discovery_call,
    vendor_discovery_guide,
    write_discovery_pack,
)
from codetrials.commercial.privacy import CommercialHonestyError
from tests.git_helpers import create_repository

runner = CliRunner()


def _scorecard(
    *,
    persona: str = "agent_vendor",
    strong: bool = True,
    followup: bool = True,
    named: bool = True,
    budget: bool = True,
) -> dict[str, object]:
    value = 5 if strong else 2
    return {
        "schema_version": "4.4.1",
        "anonymous_interview_id": "anon-interview-001",
        "persona": persona,
        "qualified_buyer_profile": True,
        "scores": {dimension: value for dimension in SCORE_DIMENSIONS},
        "evidence_flags": {
            "meaningful_current_problem": strong,
            "technical_followup_requested": followup,
            "named_deployment_or_deal": named,
            "credible_budget_path": budget,
        },
    }


def test_vendor_and_enterprise_guides_cover_required_discovery_questions() -> None:
    vendor = vendor_discovery_guide()
    vendor_questions = " ".join(cast("list[str]", vendor["questions"]))
    assert "most recent enterprise security objection" in vendor_questions
    assert "category of deal or deployment" in vendor_questions
    assert "evidence" in vendor_questions
    assert "integrations" in vendor_questions
    assert "workaround" in vendor_questions
    assert "security concern" in vendor_questions
    assert "budget" in vendor_questions
    assert "calendar time" in vendor_questions
    assert "revenue-band or strategic consequence" in vendor_questions
    assert "introduce the enterprise security owner" in vendor_questions
    assert "pay or co-pay" in vendor_questions

    enterprise = enterprise_discovery_guide()
    enterprise_questions = " ".join(cast("list[str]", enterprise["questions"]))
    assert "agents are currently enabled or evaluated" in enterprise_questions
    assert "protected resources" in enterprise_questions
    assert "agent approval" in enterprise_questions
    assert "identity controls" in enterprise_questions
    assert "security evidence" in enterprise_questions
    assert "GitHub, IAM, MCP, or platform controls" in enterprise_questions
    assert "evidence gaps" in enterprise_questions
    assert "incident categories" in enterprise_questions
    assert "operate a relying-party policy" in enterprise_questions
    assert "budget" in enterprise_questions
    assert "sandbox pilot" in enterprise_questions


def test_scorecard_template_and_interview_checklist_preserve_human_boundary() -> None:
    template = discovery_scorecard_template()
    assert template["private_storage"] == ".codetrials/commercial/private/call-notes/"
    assert set(cast("dict[str, object]", template["scores"])) == set(SCORE_DIMENSIONS)
    assert "public scorecards store categories" in str(template["privacy"])

    checklist = interview_execution_checklist()
    assert checklist["human_only"] is True
    assert checklist["minimum_qualified_interviews"] == 20
    required_mix = cast("dict[str, int]", checklist["required_mix"])
    assert required_mix["agent_vendor"] == 10
    assert required_mix["enterprise_or_security_expert"] == 10


def test_score_discovery_call_qualifies_and_rejects_private_fields() -> None:
    result = score_discovery_call(_scorecard())
    assert result["total_score"] == 50
    assert result["score_percent"] == 100.0
    assert result["qualification"] == "strong_pilot_candidate"
    assert result["recommended_next_step"] == "technical_followup_and_paid_scope"

    bad = _scorecard()
    bad["email"] = "person@example.invalid"
    with pytest.raises(CommercialHonestyError):
        score_discovery_call(bad)


def test_market_gate_a_thresholds_and_failure_guidance() -> None:
    passing_cards = [
        _scorecard(persona="agent_vendor") for _ in range(10)
    ] + [_scorecard(persona="enterprise_security") for _ in range(10)]
    passing = market_gate_a(passing_cards)
    assert passing["passed"] is True
    assert passing["decision"] == "continue_to_design_partner_selection"
    assert passing["qualified_interviews"] == 20
    assert passing["interview_mix_complete"] is True

    weak_cards = [
        _scorecard(strong=False, followup=False, named=False, budget=False) for _ in range(20)
    ]
    weak = market_gate_a(weak_cards)
    assert weak["passed"] is False
    assert weak["decision"] == "revise_icp_message_or_offer"
    assert "do_not_build_more_product" in str(weak["failure_guidance"])


def test_discovery_pack_summary_and_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    summary = phase7_summary()
    assert summary["code_tickets"] == ["035", "036"]
    assert summary["mixed_tickets"] == ["038", "039"]
    assert summary["human_tickets"] == ["037"]

    target = write_discovery_pack(tmp_path / "discovery")
    assert (target / "vendor-discovery-guide.json").is_file()
    assert (target / "enterprise-discovery-guide.json").is_file()
    assert (target / "discovery-scorecard-template.json").is_file()

    for command, expected in (
        ("vendor-guide", "enterprise security objection"),
        ("enterprise-guide", "sandbox pilot"),
        ("score-template", "pain_severity"),
        ("interview-checklist", "minimum_qualified_interviews"),
    ):
        result = runner.invoke(app, ["commercial", "discovery", command])
        assert result.exit_code == 0, result.output
        assert expected in result.output

    score_path = root / "scorecard.json"
    score_path.write_text(json.dumps(_scorecard()), encoding="utf-8")
    scored = runner.invoke(app, ["commercial", "discovery", "score", str(score_path)])
    assert scored.exit_code == 0, scored.output
    assert "strong_pilot_candidate" in scored.output

    gate_path = root / "scorecards.json"
    gate_path.write_text(json.dumps([_scorecard() for _ in range(5)]), encoding="utf-8")
    gate = runner.invoke(app, ["commercial", "discovery", "gate-a", str(gate_path)])
    assert gate.exit_code == 0, gate.output
    assert "continue_to_design_partner_selection" in gate.output

    pack = runner.invoke(app, ["commercial", "discovery", "pack", "--out", "discovery-pack"])
    assert pack.exit_code == 0, pack.output
    assert (root / "discovery-pack" / "phase7-summary.json").is_file()
