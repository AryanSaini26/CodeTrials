from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    blameful_language_check,
    build_attribution,
    build_incident_impact,
    build_recovery_plan,
    classify_incident_failure,
    generate_postmortem,
    incident_latest_dir,
    link_release_file,
    load_incident_signal_file,
    privacy_check_postmortem,
    save_attribution,
    save_failure_classification,
    save_impact,
    save_incident_signal,
    save_recovery_plan,
    save_recovery_verification,
    save_release_linkage,
    validate_postmortem_text,
    verify_recovery,
)
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def test_postmortem_generated_and_valid() -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    attribution = build_attribution(signal, linkage)
    classification = classify_incident_failure(
        signal,
        linkage=linkage,
        attribution=attribution,
    )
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

    text = generate_postmortem(
        signal,
        attribution=attribution,
        classification=classification,
        impact=impact,
        recovery_plan=plan,
        recovery_verification=verification,
    )
    validation = validate_postmortem_text(text)

    assert validation.valid is True
    assert "## Summary" in text
    assert "confidence" in text.lower()
    assert "payment_regression" in text
    assert privacy_check_postmortem(text) == []


def test_postmortem_privacy_and_blameful_language_checks() -> None:
    private = "## Summary\nraw logs include customer email person@example.com"
    blameful = "## Summary\nThe engineer was negligent and at fault."

    assert privacy_check_postmortem(private)
    assert blameful_language_check(blameful)


def test_incident_postmortem_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    save_attribution(root, attribution)
    save_failure_classification(root, classification)
    save_impact(root, impact)
    save_recovery_plan(root, plan)
    save_recovery_verification(root, verification)
    out = tmp_path / "postmortem.md"

    result = runner.invoke(app, ["incident", "postmortem", "latest", "--out", str(out)])
    validate = runner.invoke(app, ["incident", "postmortem", "validate", str(out)])
    privacy = runner.invoke(app, ["incident", "postmortem", "privacy-check", str(out)])

    assert result.exit_code == 0
    assert validate.exit_code == 0
    assert privacy.exit_code == 0
    assert out.is_file()
    assert (incident_latest_dir(root) / "postmortem.md").is_file()
