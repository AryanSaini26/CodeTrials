from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_incident_impact,
    build_recovery_plan,
    classify_incident_failure,
    incident_latest_dir,
    link_release_file,
    load_incident_signal_file,
    save_failure_classification,
    save_impact,
    save_incident_signal,
    save_recovery_plan,
    save_release_linkage,
    verify_recovery,
)
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def test_recovery_verified_for_fixture() -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    classification = classify_incident_failure(signal, linkage=linkage)
    impact = build_incident_impact(signal, classification=classification)
    plan = build_recovery_plan(
        signal,
        linkage=linkage,
        classification=classification,
        impact=impact,
    )

    verification = verify_recovery(
        signal,
        plan=plan,
        linkage=linkage,
        classification=classification,
        impact=impact,
    )

    assert verification.status == "verified"
    assert verification.recovered is True
    assert verification.blocking is False
    assert "fixture_recovery_path_verified" in verification.verification_signals


def test_unverified_recovery_marked_unknown() -> None:
    signal = load_incident_signal_file(INCIDENTS / "custom-json-signal.json")
    verification = verify_recovery(signal)

    assert verification.status == "unknown"
    assert verification.recovered is False
    assert "RECOVERY_PLAN_MISSING" in verification.blocking_reasons


def test_regression_still_failing_blocks_recovered_status() -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    failing_signal = replace(
        signal,
        telemetry_buckets=(*signal.telemetry_buckets, "regression-still-failing"),
    )
    classification = classify_incident_failure(failing_signal)
    impact = build_incident_impact(failing_signal, classification=classification)
    plan = build_recovery_plan(
        failing_signal,
        classification=classification,
        impact=impact,
    )

    verification = verify_recovery(
        failing_signal,
        plan=plan,
        classification=classification,
        impact=impact,
    )

    assert verification.status == "not_verified"
    assert verification.recovered is False
    assert verification.blocking is True
    assert "REGRESSION_STILL_FAILING" in verification.blocking_reasons


def test_incident_verify_recovery_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    classification = classify_incident_failure(signal, linkage=linkage)
    impact = build_incident_impact(signal, classification=classification)
    plan = build_recovery_plan(
        signal,
        linkage=linkage,
        classification=classification,
        impact=impact,
    )
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    save_failure_classification(root, classification)
    save_impact(root, impact)
    save_recovery_plan(root, plan)
    out = tmp_path / "recovery-verification.json"

    result = runner.invoke(app, ["incident", "verify-recovery", "latest", "--out", str(out)])
    explain = runner.invoke(app, ["incident", "verify-recovery", "explain", "latest"])

    assert result.exit_code == 0
    assert "verified" in result.output
    assert explain.exit_code == 0
    assert "Incident recovery verification" in explain.output
    latest = incident_latest_dir(root) / "recovery-verification.json"
    payload = json.loads(latest.read_text())
    assert payload["status"] == "verified"
    assert payload["recovered"] is True
    assert out.is_file()
