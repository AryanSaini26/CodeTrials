from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_attribution,
    build_incident_impact,
    build_policy_update_plan,
    build_recovery_plan,
    classify_incident_failure,
    generate_followups,
    link_release_file,
    load_incident_signal_file,
    save_attribution,
    save_failure_classification,
    save_followups,
    save_impact,
    save_incident_signal,
    save_policy_update_plan,
    save_postmortem,
    save_recovery_plan,
    save_recovery_verification,
    save_release_linkage,
    verify_recovery,
)
from codetrials.incident.metrics import compute_incident_metrics, incident_metrics_report_html
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def _save_metric_fixture(root: Path) -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    attribution = build_attribution(signal, linkage)
    classification = classify_incident_failure(signal, linkage=linkage, attribution=attribution)
    impact = build_incident_impact(signal, classification=classification)
    plan = build_recovery_plan(
        signal,
        linkage=linkage,
        classification=classification,
        impact=impact,
        attribution=attribution,
    )
    verification = verify_recovery(
        signal,
        plan=plan,
        linkage=linkage,
        classification=classification,
        impact=impact,
    )
    followups = generate_followups(
        signal,
        classification=classification,
        recovery_plan=plan,
        recovery_verification=verification,
        attribution=attribution,
    )
    policy = build_policy_update_plan(
        signal,
        classification=classification,
        followups=followups,
        recovery_verification=verification,
    )
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    save_attribution(root, attribution)
    save_failure_classification(root, classification)
    save_impact(root, impact)
    save_recovery_plan(root, plan)
    save_recovery_verification(root, verification)
    save_followups(root, followups)
    save_policy_update_plan(root, policy)
    save_postmortem(root, signal.incident_id, "# Postmortem\n\nPublic-safe fixture postmortem.")


def test_incident_metrics_generated_from_local_data(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    _save_metric_fixture(root)

    metrics = compute_incident_metrics(root)

    assert metrics.demo_mode is False
    assert metrics.incidents_ingested == 1
    assert metrics.incidents_ai_change_likely == 1
    assert metrics.failure_modes_by_bucket["payment_regression"] == 1
    assert metrics.recovery_plans_generated == 1
    assert metrics.recovery_verified == 1
    assert metrics.postmortems_generated == 1
    assert metrics.followups_generated == 1
    assert metrics.policy_updates_generated == 1
    assert metrics.change_failure_rate_ai_bucket.endswith("_estimate")
    assert "customer or revenue" in metrics.estimates_note


def test_incident_metrics_demo_mode_and_report(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")

    metrics = compute_incident_metrics(root)
    html = incident_metrics_report_html(metrics)

    assert metrics.demo_mode is True
    assert metrics.incidents_ingested == 0
    assert "Demo mode" in html
    assert "No production, customer, or revenue metrics" in html


def test_incident_metrics_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _save_metric_fixture(root)
    out = tmp_path / "incident-metrics.html"

    show = runner.invoke(app, ["incident", "metrics"])
    report = runner.invoke(app, ["incident", "metrics", "report", "--out", str(out)])

    assert show.exit_code == 0
    assert "incidents_ingested" in show.output
    assert "Estimates" in show.output
    assert report.exit_code == 0
    assert out.is_file()
    assert "CodeTrials incident metrics" in out.read_text(encoding="utf-8")
