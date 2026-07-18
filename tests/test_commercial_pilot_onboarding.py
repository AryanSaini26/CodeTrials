# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 9: pilot provisioning and onboarding."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.pilot_onboarding import (
    ENTERPRISE_METRICS,
    ONBOARDING_CHECKS,
    VENDOR_METRICS,
    enterprise_onboarding_template,
    evaluate_onboarding_measurement,
    onboarding_doctor,
    phase9_summary,
    provision_bilateral_pilot,
    vendor_onboarding_template,
    write_pilot_onboarding_pack,
)
from codetrials.commercial.privacy import CommercialHonestyError
from tests.git_helpers import create_repository

runner = CliRunner()


def _measurement(side: str = "vendor", *, ready: bool = True) -> dict[str, object]:
    metrics = VENDOR_METRICS if side == "vendor" else ENTERPRISE_METRICS
    return {
        "schema_version": "4.4.1",
        "anonymous_pair_id": "anon-pair-001",
        "side": side,
        "metrics": {metric: "met" if ready else "unknown" for metric in metrics},
    }


def test_provision_bilateral_pilot_reuses_pilot_appliance_stores(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    summary = provision_bilateral_pilot(root)
    assert summary["profile"] == "bilateral_continuous_assurance"
    assert summary["live_actions_performed"] is False
    assert "vendor environment" in str(summary["generated_capabilities"])
    assert (root / ".codetrials" / "pilot-appliance" / "latest" / "pilot-readiness.json").is_file()
    assert (root / ".codetrials" / "assessment" / "latest" / "connection-plan.json").is_file()


def test_onboarding_doctor_and_templates() -> None:
    vendor = vendor_onboarding_template()
    assert vendor["side"] == "vendor"
    assert vendor["target_hypothesis"] == "two_business_days_or_less"
    assert set(cast("dict[str, str]", vendor["metrics"])) == set(VENDOR_METRICS)

    enterprise = enterprise_onboarding_template()
    assert enterprise["side"] == "enterprise"
    assert enterprise["target_hypothesis"] == "five_business_days_or_less"
    assert set(cast("dict[str, str]", enterprise["metrics"])) == set(ENTERPRISE_METRICS)

    assert "replay_ledger" in ONBOARDING_CHECKS


def test_onboarding_measurement_ready_incomplete_and_private_rejection() -> None:
    ready = evaluate_onboarding_measurement(_measurement("vendor"))
    assert ready["state"] == "onboarding_measurement_ready"
    assert ready["unknown_count"] == 0

    incomplete = evaluate_onboarding_measurement(_measurement("enterprise", ready=False))
    assert incomplete["state"] == "onboarding_measurement_incomplete"
    assert incomplete["unknown_count"] == len(ENTERPRISE_METRICS)

    bad = _measurement()
    bad["email"] = "person@example.invalid"
    with pytest.raises(CommercialHonestyError):
        evaluate_onboarding_measurement(bad)


def test_phase9_pack_and_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)

    summary = phase9_summary()
    assert summary["code_tickets"] == ["046", "047"]
    assert summary["mixed_tickets"] == ["048", "049"]
    assert summary["live_actions_performed"] is False

    target = write_pilot_onboarding_pack(tmp_path / "pilot-onboarding")
    assert (target / "vendor-onboarding-template.json").is_file()
    assert (target / "enterprise-onboarding-template.json").is_file()

    provision = runner.invoke(app, ["commercial", "pilot-onboarding", "provision"])
    assert provision.exit_code == 0, provision.output
    assert "bilateral_continuous_assurance" in provision.output

    doctor_payload = onboarding_doctor(root)
    assert doctor_payload["state"] in ("onboarding_ready", "onboarding_blocked")

    doctor = runner.invoke(app, ["commercial", "pilot-onboarding", "doctor"])
    assert "blocking_count" in doctor.output

    for command, expected in (
        ("vendor-template", "two_business_days_or_less"),
        ("enterprise-template", "five_business_days_or_less"),
    ):
        result = runner.invoke(app, ["commercial", "pilot-onboarding", command])
        assert result.exit_code == 0, result.output
        assert expected in result.output

    measurement_path = root / "vendor-measurement.json"
    measurement_path.write_text(json.dumps(_measurement()), encoding="utf-8")
    measured = runner.invoke(
        app, ["commercial", "pilot-onboarding", "measure", str(measurement_path)]
    )
    assert measured.exit_code == 0, measured.output
    assert "onboarding_measurement_ready" in measured.output

    pack = runner.invoke(app, ["commercial", "pilot-onboarding", "pack", "--out", "po-pack"])
    assert pack.exit_code == 0, pack.output
    assert (root / "po-pack" / "phase9-summary.json").is_file()
