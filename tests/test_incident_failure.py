from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_attribution,
    classify_incident_failure,
    incident_latest_dir,
    link_release_file,
    load_incident_signal_file,
    save_attribution,
    save_incident_signal,
    save_release_linkage,
)
from codetrials.incident.linkage import IncidentReleaseCandidate, IncidentReleaseLinkResult
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def test_payment_and_auth_regression_classified() -> None:
    payment = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    payment_linkage = link_release_file(payment, RELEASES / "incident-matching-release.json")
    payment_classification = classify_incident_failure(
        payment,
        linkage=payment_linkage,
        attribution=build_attribution(payment, payment_linkage),
    )
    assert payment_classification.primary_category == "payment_regression"

    auth = load_incident_signal_file(INCIDENTS / "critical-auth-signal.json")
    auth_classification = classify_incident_failure(auth)
    assert auth_classification.primary_category == "auth_regression"


def test_missing_monitor_validation_gap_and_unknown_classified() -> None:
    signal = load_incident_signal_file(INCIDENTS / "custom-json-signal.json")
    missing_monitor = IncidentReleaseLinkResult(
        incident_id=signal.incident_id,
        status="insufficient_evidence",
        linked_release_id=None,
        candidates=(
            IncidentReleaseCandidate(
                "ctrel_missing_monitor",
                1,
                25,
                "insufficient_evidence",
                (),
                ("monitor_or_telemetry",),
            ),
        ),
        explanation="missing monitor",
    )
    validation_gap = IncidentReleaseLinkResult(
        incident_id=signal.incident_id,
        status="insufficient_evidence",
        linked_release_id=None,
        candidates=(
            IncidentReleaseCandidate(
                "ctrel_validation_gap",
                1,
                25,
                "insufficient_evidence",
                (),
                ("evidence_complete",),
            ),
        ),
        explanation="validation gap",
    )

    assert "missing_monitor" in classify_incident_failure(
        signal,
        linkage=missing_monitor,
    ).categories
    validation_categories = classify_incident_failure(
        signal,
        linkage=validation_gap,
    ).categories
    assert "validation_gap" in validation_categories
    assert "release_gate_gap" in validation_categories
    unknown = load_incident_signal_file(INCIDENTS / "unknown-signal.json")
    unknown_classification = classify_incident_failure(unknown)
    assert unknown_classification.primary_category == "unknown"


def test_incident_classify_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    attribution = build_attribution(signal, linkage)
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    save_attribution(root, attribution)
    out = tmp_path / "failure-classification.json"

    result = runner.invoke(app, ["incident", "classify", "latest", "--out", str(out)])
    explain = runner.invoke(app, ["incident", "classify", "explain", "latest"])

    assert result.exit_code == 0
    assert "payment_regression" in result.output
    assert explain.exit_code == 0
    assert "Incident failure classification" in explain.output
    payload = json.loads((incident_latest_dir(root) / "failure-classification.json").read_text())
    assert payload["primary_category"] == "payment_regression"
    assert out.is_file()
