# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 11: annual conversion and reference creation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.annual_conversion import (
    ANNUAL_OPTIONS,
    CASE_STUDY_FIELDS,
    CONTRACT_FIELDS,
    GATE_C_REQUIREMENTS,
    STRONG_PROOF_REQUIREMENTS,
    annual_contract_tracker_template,
    annual_options_template,
    case_study_template,
    market_gate_c,
    market_gate_c_template,
    phase11_summary,
    write_annual_conversion_pack,
)
from codetrials.commercial.privacy import CommercialHonestyError
from tests.git_helpers import create_repository

runner = CliRunner()


def _gate_c(*, ready: bool = True, strong: bool = False) -> dict[str, object]:
    return {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-001",
        "requirements": {requirement: ready for requirement in GATE_C_REQUIREMENTS},
        "strong_proof_requirements": {
            requirement: strong for requirement in STRONG_PROOF_REQUIREMENTS
        },
    }


def test_annual_options_and_contract_tracker_are_source_free() -> None:
    options = annual_options_template()
    assert tuple(cast("list[str]", options["options"])) == ANNUAL_OPTIONS
    assert options["rule"] == "offer only packages supported by observed pilot value"

    tracker = annual_contract_tracker_template()
    fields = cast("dict[str, str]", tracker["fields"])
    assert set(fields) == set(CONTRACT_FIELDS)
    assert "contract text" in str(tracker["do_not_record"])
    assert ".codetrials/commercial/private/contract-status/" in str(tracker)


def test_case_study_template_requires_permission_and_blocks_fabrication() -> None:
    template = case_study_template()
    assert template["written_permission_required"] is True
    fields = cast("dict[str, str]", template["fields"])
    assert set(fields) == set(CASE_STUDY_FIELDS)
    assert "fabricated ROI" in str(template["forbidden_claims"])
    assert "fabricated incidents prevented" in str(template["forbidden_claims"])
    assert "unapproved customer quote" in str(template["forbidden_claims"])


def test_market_gate_c_separates_commercial_proof_from_strong_proof() -> None:
    template = market_gate_c_template()
    assert set(cast("dict[str, bool]", template["requirements"])) == set(GATE_C_REQUIREMENTS)
    assert set(cast("dict[str, bool]", template["strong_proof_requirements"])) == set(
        STRONG_PROOF_REQUIREMENTS
    )

    basic = market_gate_c(_gate_c(ready=True, strong=False))
    assert basic["commercial_proof"] is True
    assert basic["strong_commercial_proof"] is False
    assert basic["decision"] == "commercial_proof_recorded"
    assert set(cast("list[str]", basic["strong_missing"])) == set(STRONG_PROOF_REQUIREMENTS)

    strong = market_gate_c(_gate_c(ready=True, strong=True))
    assert strong["commercial_proof"] is True
    assert strong["strong_commercial_proof"] is True
    assert strong["strong_missing"] == []

    blocked_payload = _gate_c()
    requirements = cast("dict[str, bool]", blocked_payload["requirements"])
    requirements["annual_decision_recorded"] = False
    blocked = market_gate_c(blocked_payload)
    assert blocked["commercial_proof"] is False
    assert blocked["decision"] == "continue_or_close_pilot"
    assert blocked["missing"] == ["annual_decision_recorded"]


def test_market_gate_c_rejects_private_fields_and_invalid_booleans() -> None:
    payload = _gate_c()
    payload["email"] = "person@example.invalid"
    with pytest.raises(CommercialHonestyError):
        market_gate_c(payload)

    invalid = _gate_c()
    requirements = cast("dict[str, object]", invalid["requirements"])
    requirements["paid_pilot_completed"] = "yes"
    with pytest.raises(ValueError, match="paid_pilot_completed"):
        market_gate_c(invalid)


def test_phase11_pack_and_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    summary = phase11_summary()
    assert summary["human_tickets"] == ["056", "057"]
    assert summary["mixed_tickets"] == ["058", "059"]
    assert summary["annual_contract_not_created_by_code"] is True

    target = write_annual_conversion_pack(tmp_path / "annual-conversion")
    assert (target / "annual-options-template.json").is_file()
    assert (target / "market-gate-c-template.json").is_file()

    for command, expected in (
        ("options", "vendor_assurance_subscription"),
        ("contract-tracker", "proposed_acv_band"),
        ("case-study-template", "written_permission_required"),
        ("gate-c-template", "annual_decision_recorded"),
    ):
        result = runner.invoke(app, ["commercial", "annual-conversion", command])
        assert result.exit_code == 0, result.output
        assert expected in result.output

    gate_path = root / "gate-c.json"
    gate_path.write_text(json.dumps(_gate_c()), encoding="utf-8")
    gate = runner.invoke(app, ["commercial", "annual-conversion", "gate-c", str(gate_path)])
    assert gate.exit_code == 0, gate.output
    assert "commercial_proof_recorded" in gate.output

    pack = runner.invoke(app, ["commercial", "annual-conversion", "pack", "--out", "annual-pack"])
    assert pack.exit_code == 0, pack.output
    assert (root / "annual-pack" / "phase11-summary.json").is_file()
