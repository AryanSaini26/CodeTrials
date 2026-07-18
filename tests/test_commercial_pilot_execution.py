# pyright: reportUnknownMemberType=false
"""v4.4.1 Phase 10: continuous-assurance pilot execution."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.commercial.pilot_execution import (
    BASELINE_CHECKS,
    DEGRADATION_SCENARIOS,
    ENFORCEMENT_SCENARIOS,
    FACT_TYPES,
    MONITORING_METRICS,
    degradation_scenario_plan,
    enforcement_scenario_plan,
    evaluate_monitoring_period,
    evaluate_trusted_baseline,
    executive_readout_template,
    monitoring_period_template,
    phase10_summary,
    trusted_baseline_template,
    validate_weekly_pilot_report,
    weekly_pilot_report_template,
    write_pilot_execution_pack,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _baseline(*, ready: bool = True) -> dict[str, object]:
    return {"checks": {check: ready for check in BASELINE_CHECKS}}


def _monitoring(*, ready: bool = True) -> dict[str, object]:
    return {"metrics": {metric: "met" if ready else "unknown" for metric in MONITORING_METRICS}}


def test_trusted_baseline_template_and_evaluator() -> None:
    template = trusted_baseline_template()
    assert set(cast("dict[str, bool]", template["checks"])) == set(BASELINE_CHECKS)
    assert "signed_decision_receipt" in str(template["output"])

    ready = evaluate_trusted_baseline(_baseline())
    assert ready["state"] == "baseline_established"
    assert ready["passed"] is True

    incomplete = evaluate_trusted_baseline(_baseline(ready=False))
    assert incomplete["state"] == "baseline_incomplete"
    assert set(cast("list[str]", incomplete["missing"])) == set(BASELINE_CHECKS)


def test_required_degradation_and_enforcement_scenarios() -> None:
    degradation = degradation_scenario_plan()
    assert tuple(cast("list[str]", degradation["scenarios"])) == DEGRADATION_SCENARIOS
    assert "issuer_key_compromised" in str(degradation)

    enforcement = enforcement_scenario_plan()
    assert tuple(cast("list[str]", enforcement["scenarios"])) == ENFORCEMENT_SCENARIOS
    assert "wrong_resource_refusal" in str(enforcement)


def test_monitoring_and_weekly_report_fact_typing() -> None:
    monitoring = monitoring_period_template()
    assert set(cast("dict[str, str]", monitoring["metrics"])) == set(MONITORING_METRICS)
    assert monitoring["recommended_duration_days"] == [14, 30]

    ready = evaluate_monitoring_period(_monitoring())
    assert ready["state"] == "monitoring_evidence_ready"

    incomplete = evaluate_monitoring_period(_monitoring(ready=False))
    assert incomplete["state"] == "monitoring_incomplete"
    assert incomplete["unknown_count"] == len(MONITORING_METRICS)

    weekly = weekly_pilot_report_template()
    assert set(cast("list[str]", weekly["allowed_fact_types"])) == set(FACT_TYPES)
    validation = validate_weekly_pilot_report(weekly)
    assert validation["valid"] is True


def test_executive_readout_summary_pack_and_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    readout = executive_readout_template()
    assert readout["human_only"] is True
    assert "production recommendation" in str(readout["sections"])

    summary = phase10_summary()
    assert summary["mixed_tickets"] == ["050", "051", "052", "053", "055"]
    assert summary["code_tickets"] == ["054"]

    target = write_pilot_execution_pack(tmp_path / "pilot-execution")
    assert (target / "weekly-pilot-report-template.json").is_file()
    assert (target / "phase10-summary.json").is_file()

    for command, expected in (
        ("baseline-template", "valid_identity"),
        ("degradation-plan", "evidence_stale"),
        ("enforcement-plan", "replay_refusal"),
        ("monitoring-template", "decision_latency_bucket"),
        ("weekly-template", "observed_fact"),
        ("executive-readout", "annual proposal"),
    ):
        result = runner.invoke(app, ["commercial", "pilot-execution", command])
        assert result.exit_code == 0, result.output
        assert expected in result.output

    baseline_path = root / "baseline.json"
    baseline_path.write_text(json.dumps(_baseline()), encoding="utf-8")
    baseline = runner.invoke(
        app, ["commercial", "pilot-execution", "baseline-check", str(baseline_path)]
    )
    assert baseline.exit_code == 0, baseline.output
    assert "baseline_established" in baseline.output

    monitoring_path = root / "monitoring.json"
    monitoring_path.write_text(json.dumps(_monitoring()), encoding="utf-8")
    monitored = runner.invoke(
        app, ["commercial", "pilot-execution", "monitoring-check", str(monitoring_path)]
    )
    assert monitored.exit_code == 0, monitored.output
    assert "monitoring_evidence_ready" in monitored.output
