# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 8: paid design-partner selection and close gates."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.design_partner import (
    GATE_B_REQUIREMENTS,
    PAIR_SELECTION_CRITERIA,
    SCOPING_FIELDS,
    commercial_commitment_checklist,
    design_partner_pair_template,
    market_gate_b,
    market_gate_b_template,
    phase8_summary,
    proposal_presentation_checklist,
    score_design_partner_pair,
    security_legal_review_tracker_template,
    technical_scoping_template,
    write_design_partner_pack,
)
from codetrials.commercial.privacy import CommercialHonestyError
from tests.git_helpers import create_repository

runner = CliRunner()


def _pair(*, ready: bool = True) -> dict[str, object]:
    return {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-001",
        "criteria": {criterion: ready for criterion in PAIR_SELECTION_CRITERIA},
    }


def _gate_b(*, ready: bool = True) -> dict[str, object]:
    return {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-001",
        "requirements": {requirement: ready for requirement in GATE_B_REQUIREMENTS},
    }


def test_pair_template_and_scoring() -> None:
    template = design_partner_pair_template()
    criteria = cast("dict[str, bool]", template["criteria"])
    assert set(criteria) == set(PAIR_SELECTION_CRITERIA)
    assert "agent vendor has a real enterprise prospect" in str(template["preferred_structure"])

    ready = score_design_partner_pair(_pair())
    assert ready["decision"] == "select_for_paid_proposal"
    assert ready["ready_for_paid_proposal"] is True

    blocked_payload = _pair()
    blocked_criteria = cast("dict[str, bool]", blocked_payload["criteria"])
    blocked_criteria["vendor_pays_or_copays"] = False
    blocked = score_design_partner_pair(blocked_payload)
    assert blocked["decision"] == "continue_scoping_or_discovery"
    assert "vendor_pays_or_copays" in cast("list[str]", blocked["missing"])


def test_templates_cover_phase8_human_and_technical_requirements() -> None:
    scoping = technical_scoping_template()
    freeze_fields = cast("dict[str, str]", scoping["freeze_before_proposal"])
    assert set(freeze_fields) == set(SCOPING_FIELDS)
    assert "revocation" in str(scoping["required_scenarios"])

    proposal = proposal_presentation_checklist()
    assert proposal["human_only"] is True
    assert "business problem" in str(proposal["required_sections"])
    assert "annual decision" in str(proposal["required_sections"])

    review = security_legal_review_tracker_template()
    assert "security questionnaire" in str(review["tracked_categories"])
    assert "contract comments" in str(review["tracked_categories"])

    commitment = commercial_commitment_checklist()
    assert commitment["do_not_begin_customer_specific_work"] is True
    assert "signed paid pilot" in str(commitment["acceptable_commitments"])


def test_market_gate_b_blocks_until_all_commitment_requirements_are_true() -> None:
    template = market_gate_b_template()
    assert set(cast("dict[str, bool]", template["requirements"])) == set(GATE_B_REQUIREMENTS)

    passed = market_gate_b(_gate_b())
    assert passed["passed"] is True
    assert passed["decision"] == "pilot_may_begin"

    blocked_payload = _gate_b()
    requirements = cast("dict[str, bool]", blocked_payload["requirements"])
    requirements["payment_status_recorded"] = False
    blocked = market_gate_b(blocked_payload)
    assert blocked["passed"] is False
    assert blocked["decision"] == "pilot_blocked_until_commitment"
    assert "No customer-specific implementation" in str(blocked["hard_boundary"])


def test_design_partner_inputs_reject_private_fields() -> None:
    payload = _pair()
    payload["email"] = "person@example.invalid"
    with pytest.raises(CommercialHonestyError):
        score_design_partner_pair(payload)


def test_design_partner_pack_summary_and_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    summary = phase8_summary()
    assert summary["mixed_tickets"] == ["040", "041", "045"]
    assert summary["human_tickets"] == ["042", "043", "044"]
    assert summary["pilot_cannot_begin_from_code_alone"] is True

    target = write_design_partner_pack(tmp_path / "design-partner")
    assert (target / "design-partner-pair-template.json").is_file()
    assert (target / "market-gate-b-template.json").is_file()

    for command, expected in (
        ("pair-template", "agent_vendor_has_enterprise_prospect"),
        ("scoping-template", "failure_scenarios"),
        ("proposal-checklist", "annual decision"),
        ("review-tracker", "security questionnaire"),
        ("commitment-checklist", "signed paid pilot"),
        ("gate-b-template", "success_criteria_accepted"),
    ):
        result = runner.invoke(app, ["commercial", "design-partner", command])
        assert result.exit_code == 0, result.output
        assert expected in result.output

    pair_path = root / "pair.json"
    pair_path.write_text(json.dumps(_pair()), encoding="utf-8")
    pair_result = runner.invoke(app, ["commercial", "design-partner", "score-pair", str(pair_path)])
    assert pair_result.exit_code == 0, pair_result.output
    assert "select_for_paid_proposal" in pair_result.output

    gate_path = root / "gate-b.json"
    gate_path.write_text(json.dumps(_gate_b()), encoding="utf-8")
    gate_result = runner.invoke(app, ["commercial", "design-partner", "gate-b", str(gate_path)])
    assert gate_result.exit_code == 0, gate_result.output
    assert "pilot_may_begin" in gate_result.output

    pack = runner.invoke(app, ["commercial", "design-partner", "pack", "--out", "dp-pack"])
    assert pack.exit_code == 0, pack.output
    assert (root / "dp-pack" / "phase8-summary.json").is_file()
