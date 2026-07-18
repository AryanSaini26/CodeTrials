# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 12: repeatability and million-dollar path."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.privacy import CommercialHonestyError
from codetrials.commercial.repeatability import (
    ARR_SCENARIOS,
    BOOTSTRAP_IF,
    CHANNEL_PARTNER_REQUIREMENTS,
    CONSIDER_RAISE_IF,
    CUSTOMERS_TWO_THREE_CHECKS,
    ENGINEERING_WORK_CATEGORIES,
    REPEATABLE_PLAYBOOK_FIELDS,
    capital_decision_framework,
    channel_partnership_checklist,
    customers_two_three_checklist,
    engineering_work_template,
    evaluate_repeatable_playbook,
    measure_customer_specific_work,
    million_arr_model,
    phase12_summary,
    repeatable_playbook_template,
    write_repeatability_pack,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _playbook(*, ready: bool = True) -> dict[str, object]:
    return {
        "schema_version": "4.4.1",
        "fields": {
            field: f"{field}_category" if ready else "unknown"
            for field in REPEATABLE_PLAYBOOK_FIELDS
        },
    }


def _work(customer_specific_hours: float) -> dict[str, object]:
    return {
        "schema_version": "4.4.1",
        "entries": [
            {"category": "core_reusable", "hours": 10},
            {"category": "configuration", "hours": 5},
            {"category": "integration_adapter", "hours": 5},
            {"category": "customer_specific", "hours": customer_specific_hours},
        ],
    }


def test_repeatable_playbook_template_and_check() -> None:
    template = repeatable_playbook_template()
    assert set(cast("dict[str, str]", template["fields"])) == set(REPEATABLE_PLAYBOOK_FIELDS)
    assert "observed evidence" in str(template["rule"])

    ready = evaluate_repeatable_playbook(_playbook())
    assert ready["ready_for_repeatable_motion"] is True
    assert ready["decision"] == "repeatable_motion_documented"

    incomplete_payload = _playbook()
    fields = cast("dict[str, object]", incomplete_payload["fields"])
    fields["lost_reasons"] = "unknown"
    incomplete = evaluate_repeatable_playbook(incomplete_payload)
    assert incomplete["ready_for_repeatable_motion"] is False
    assert incomplete["missing"] == ["lost_reasons"]


def test_human_checklists_and_capital_framework_are_explicitly_human_owned() -> None:
    customers = customers_two_three_checklist()
    assert customers["human_only"] is True
    assert set(cast("dict[str, bool]", customers["checks"])) == set(CUSTOMERS_TWO_THREE_CHECKS)
    assert "same_offer" in str(customers)

    channel = channel_partnership_checklist()
    assert channel["human_only"] is True
    assert set(cast("dict[str, bool]", channel["requirements"])) == set(
        CHANNEL_PARTNER_REQUIREMENTS
    )

    capital = capital_decision_framework()
    assert capital["human_only"] is True
    assert tuple(cast("list[str]", capital["bootstrap_if"])) == BOOTSTRAP_IF
    assert tuple(cast("list[str]", capital["consider_raise_if"])) == CONSIDER_RAISE_IF
    assert capital["decision"] == "insufficient_field_evidence"


def test_customer_specific_work_threshold() -> None:
    template = engineering_work_template()
    assert tuple(cast("list[str]", template["categories"])) == ENGINEERING_WORK_CATEGORIES

    low_custom = measure_customer_specific_work(_work(customer_specific_hours=5))
    assert low_custom["customer_specific_percentage"] == 20.0
    assert low_custom["scale_ready"] is True
    assert low_custom["decision"] == "scale_motion"

    high_custom = measure_customer_specific_work(_work(customer_specific_hours=20))
    assert high_custom["customer_specific_percentage"] == 50.0
    assert high_custom["scale_ready"] is False
    assert high_custom["decision"] == "reduce_custom_work"

    invalid = _work(customer_specific_hours=-1)
    with pytest.raises(ValueError, match="non-negative"):
        measure_customer_specific_work(invalid)


def test_million_arr_model_is_labelled_as_planning_only() -> None:
    model = million_arr_model()
    assert model["planning_only"] is True
    assert model["not_forecast"] is True
    assert model["not_achieved_revenue"] is True
    assert cast("list[object]", model["scenarios"]) == list(ARR_SCENARIOS)


def test_repeatability_rejects_private_fields() -> None:
    payload = _playbook()
    payload["email"] = "person@example.invalid"
    with pytest.raises(CommercialHonestyError):
        evaluate_repeatable_playbook(payload)


def test_phase12_pack_and_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    summary = phase12_summary()
    assert summary["code_tickets"] == ["060"]
    assert summary["mixed_tickets"] == ["062", "065"]
    assert summary["human_tickets"] == ["061", "063", "064"]

    target = write_repeatability_pack(tmp_path / "repeatability")
    assert (target / "repeatable-playbook-template.json").is_file()
    assert (target / "million-arr-model.json").is_file()

    for command, expected in (
        ("playbook-template", "time_to_value_bucket"),
        ("customers-checklist", "same_success_criteria"),
        ("work-template", "customer_specific"),
        ("channel-checklist", "joint_value_proposition"),
        ("capital-framework", "do not raise solely"),
        ("million-arr-model", "planning_only"),
    ):
        result = runner.invoke(app, ["commercial", "repeatability", command])
        assert result.exit_code == 0, result.output
        assert expected in result.output

    playbook_path = root / "playbook.json"
    playbook_path.write_text(json.dumps(_playbook()), encoding="utf-8")
    playbook = runner.invoke(
        app, ["commercial", "repeatability", "playbook-check", str(playbook_path)]
    )
    assert playbook.exit_code == 0, playbook.output
    assert "repeatable_motion_documented" in playbook.output

    work_path = root / "work.json"
    work_path.write_text(json.dumps(_work(customer_specific_hours=5)), encoding="utf-8")
    work = runner.invoke(app, ["commercial", "repeatability", "measure-work", str(work_path)])
    assert work.exit_code == 0, work.output
    assert "scale_motion" in work.output

    pack = runner.invoke(app, ["commercial", "repeatability", "pack", "--out", "repeat-pack"])
    assert pack.exit_code == 0, pack.output
    assert (root / "repeat-pack" / "phase12-summary.json").is_file()
