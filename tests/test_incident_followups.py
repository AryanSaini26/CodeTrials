from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_attribution,
    build_incident_impact,
    build_recovery_plan,
    classify_incident_failure,
    generate_followups,
    incident_latest_dir,
    link_release_file,
    load_incident_signal_file,
    render_followups_markdown,
    save_attribution,
    save_failure_classification,
    save_followups,
    save_incident_signal,
    save_recovery_plan,
    save_recovery_verification,
    save_release_linkage,
    verify_recovery,
)
from codetrials.incident.linkage import IncidentReleaseCandidate, IncidentReleaseLinkResult
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def test_followups_generated_from_validation_gap_missing_monitor_and_agent_risk() -> None:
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
    categories = {task.category for task in followups.tasks}

    assert "add_validation_scenario" in categories
    assert "add_regression_pack" in categories
    assert "add_monitor" in categories
    assert "fix_observability_gap" in categories
    assert "downgrade_agent_trust" in categories
    assert {task.owner_route for task in followups.tasks} == {"payments"}


def test_followups_generated_from_blocking_recovery_and_markdown_rendered() -> None:
    signal = load_incident_signal_file(INCIDENTS / "unknown-signal.json")
    plan = build_recovery_plan(signal)
    verification = verify_recovery(signal, plan=plan)
    followups = generate_followups(
        signal,
        recovery_plan=plan,
        recovery_verification=verification,
    )
    markdown = render_followups_markdown(followups)

    assert any(task.category == "improve_rollback_plan" for task in followups.tasks)
    assert "Incident follow-up tasks" in markdown
    assert "update_runbook" in markdown


def test_incident_followups_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
    followups = generate_followups(
        signal,
        classification=classification,
        recovery_plan=plan,
        recovery_verification=verification,
        attribution=attribution,
    )
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    save_attribution(root, attribution)
    save_failure_classification(root, classification)
    save_recovery_plan(root, plan)
    save_recovery_verification(root, verification)
    save_followups(root, followups)
    out = tmp_path / "followups.json"
    rendered = tmp_path / "followups.md"

    result = runner.invoke(app, ["incident", "followups", "latest", "--out", str(out)])
    render = runner.invoke(
        app,
        ["incident", "followups", "render", "latest", "--out", str(rendered)],
    )

    assert result.exit_code == 0
    assert render.exit_code == 0
    assert out.is_file()
    assert rendered.is_file()
    payload = json.loads((incident_latest_dir(root) / "followups.json").read_text())
    assert payload["tasks"]
