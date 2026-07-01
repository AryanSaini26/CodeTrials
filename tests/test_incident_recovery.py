from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    IncidentFailureClassification,
    build_attribution,
    build_incident_impact,
    build_recovery_plan,
    classify_incident_failure,
    incident_latest_dir,
    link_release_file,
    load_incident_signal_file,
    recovery_plan_from_dict,
    save_attribution,
    save_failure_classification,
    save_impact,
    save_incident_signal,
    save_release_linkage,
    validate_recovery_plan,
)
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def test_rollback_recommended_for_unsafe_linked_release() -> None:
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

    assert plan.recommended_option == "rollback_release"
    assert "revert_pr" in plan.alternatives
    assert plan.requires_confirmation is True
    assert plan.requires_approval is True
    assert validate_recovery_plan(plan) == []


def test_feature_flag_disable_patch_forward_and_manual_escalation() -> None:
    payment = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    feature_flag = IncidentFailureClassification(
        classification_id="ctfail_feature_flag",
        incident_id=payment.incident_id,
        primary_category="feature_flag_misconfiguration",
        categories=("feature_flag_misconfiguration",),
        confidence="high",
        reason_codes=("FEATURE_FLAG_MISCONFIGURATION",),
        evidence_hashes=(),
        limitations=(),
    )
    flag_plan = build_recovery_plan(
        payment,
        classification=feature_flag,
        impact=build_incident_impact(payment, classification=feature_flag),
    )
    assert flag_plan.recommended_option == "disable_feature_flag"

    healthy = load_incident_signal_file(INCIDENTS / "healthy-signal.json")
    safe_plan = build_recovery_plan(healthy, impact=build_incident_impact(healthy))
    assert safe_plan.recommended_option == "patch_forward"

    unknown = load_incident_signal_file(INCIDENTS / "unknown-signal.json")
    manual_plan = build_recovery_plan(unknown, impact=build_incident_impact(unknown))
    assert manual_plan.recommended_option == "manual_escalation"


def test_recovery_plan_public_safe_roundtrip() -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    classification = classify_incident_failure(signal)
    plan = build_recovery_plan(
        signal,
        classification=classification,
        impact=build_incident_impact(signal, classification=classification),
    )
    payload = json.dumps(plan.to_dict())

    assert recovery_plan_from_dict(plan.to_dict()) == plan
    assert "Payment error rates spiked" not in payload
    assert "fixture://incidents" not in payload
    assert "never executes" in " ".join(plan.limitations)


def test_incident_recovery_plan_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    attribution = build_attribution(signal, linkage)
    classification = classify_incident_failure(
        signal,
        linkage=linkage,
        attribution=attribution,
    )
    impact = build_incident_impact(signal, classification=classification)
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    save_attribution(root, attribution)
    save_failure_classification(root, classification)
    save_impact(root, impact)
    out = tmp_path / "recovery-plan.json"

    result = runner.invoke(app, ["incident", "recovery-plan", "latest", "--out", str(out)])
    validate = runner.invoke(app, ["incident", "recovery-plan", "validate", str(out)])
    explain = runner.invoke(app, ["incident", "recovery-plan", "explain", str(out)])

    assert result.exit_code == 0
    assert "rollback_release" in result.output
    assert validate.exit_code == 0
    assert "valid" in validate.output
    assert explain.exit_code == 0
    assert "Incident recovery plan" in explain.output
    latest = incident_latest_dir(root) / "recovery-plan.json"
    payload = json.loads(latest.read_text())
    assert payload["recommended_option"] == "rollback_release"
    assert out.is_file()
