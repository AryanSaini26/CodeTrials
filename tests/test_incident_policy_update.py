from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    IncidentPolicyUpdate,
    IncidentPolicyUpdatePlan,
    apply_policy_update_plan,
    build_attribution,
    build_policy_update_plan,
    classify_incident_failure,
    generate_followups,
    incident_latest_dir,
    link_release_file,
    load_incident_signal_file,
    render_policy_update_patch,
    save_failure_classification,
    save_followups,
    save_incident_signal,
    save_policy_update_plan,
    save_release_linkage,
    validate_policy_update_plan,
)
from codetrials.incident.linkage import IncidentReleaseCandidate, IncidentReleaseLinkResult
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def test_policy_update_plan_generated_from_incident_gaps() -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    attribution = build_attribution(signal, linkage)
    gap_linkage = IncidentReleaseLinkResult(
        incident_id=signal.incident_id,
        status="insufficient_evidence",
        linked_release_id=None,
        candidates=(
            IncidentReleaseCandidate(
                "ctrel_gap",
                1,
                25,
                "insufficient_evidence",
                (),
                ("monitor_or_telemetry", "evidence_complete"),
            ),
        ),
        explanation="gap fixture",
    )
    classification = classify_incident_failure(
        signal,
        linkage=gap_linkage,
        attribution=attribution,
    )
    followups = generate_followups(signal, classification=classification, attribution=attribution)
    plan = build_policy_update_plan(
        signal,
        classification=classification,
        followups=followups,
    )
    targets = {update.target for update in plan.updates}

    assert "validation_campaign_policy" in targets
    assert "monitor_pack_policy" in targets
    assert "agent_routing_policy" in targets
    assert validate_policy_update_plan(plan) == []
    assert "raw" not in render_policy_update_patch(plan).lower()


def test_policy_update_apply_dry_run_confirm_and_invalid_rejected(tmp_path: Path) -> None:
    signal = load_incident_signal_file(INCIDENTS / "custom-json-signal.json")
    plan = build_policy_update_plan(signal)
    artifact = tmp_path / "policy-update.patch"

    dry = apply_policy_update_plan(plan, confirm=False, artifact_path=artifact)
    invalid = IncidentPolicyUpdatePlan(
        policy_update_plan_id="broken",
        incident_id=signal.incident_id,
        updates=(
            IncidentPolicyUpdate(
                update_id="broken",
                target="unknown_policy",
                action="",
                patch="",
                reason_codes=(),
            ),
        ),
        limitations=(),
    )

    assert dry.dry_run is True
    assert dry.applied is False
    assert not artifact.exists()
    applied = apply_policy_update_plan(plan, confirm=True, artifact_path=artifact)
    assert applied.applied is True
    assert artifact.is_file()
    assert validate_policy_update_plan(invalid)
    with pytest.raises(ValueError):
        apply_policy_update_plan(invalid, confirm=True, artifact_path=artifact)


def test_incident_policy_update_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    classification = classify_incident_failure(signal, linkage=linkage)
    followups = generate_followups(signal, classification=classification)
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    save_failure_classification(root, classification)
    save_followups(root, followups)
    out = tmp_path / "policy-update-plan.json"

    result = runner.invoke(app, ["incident", "policy-update", "latest", "--out", str(out)])
    explain = runner.invoke(app, ["incident", "policy-update", "explain", "latest"])
    dry_run = runner.invoke(app, ["incident", "policy-update", "apply", "--dry-run"])
    confirm = runner.invoke(app, ["incident", "policy-update", "apply", "--confirm"])

    assert result.exit_code == 0
    assert explain.exit_code == 0
    assert "Incident policy update plan" in explain.output
    assert dry_run.exit_code == 0
    assert "Dry run only" in dry_run.output
    assert confirm.exit_code == 0
    assert "artifact written" in confirm.output
    assert out.is_file()
    latest = json.loads((incident_latest_dir(root) / "policy-update-plan.json").read_text())
    assert latest["updates"]
    assert (incident_latest_dir(root) / "policy-update-application.patch").is_file()


def test_policy_update_cli_uses_existing_plan(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = load_incident_signal_file(INCIDENTS / "custom-json-signal.json")
    save_incident_signal(root, signal)
    plan = build_policy_update_plan(signal)
    save_policy_update_plan(root, plan)

    dry_run = runner.invoke(app, ["incident", "policy-update", "apply", "--dry-run"])

    assert dry_run.exit_code == 0
    assert "CodeTrials incident policy update patch" in dry_run.output
