from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_incident_impact,
    build_recovery_plan,
    classify_incident_failure,
    generate_runbook,
    incident_latest_dir,
    link_release_file,
    load_incident_signal_file,
    plan_recovery_execution,
    save_failure_classification,
    save_impact,
    save_incident_signal,
    save_recovery_plan,
    save_recovery_verification,
    save_release_linkage,
    validate_runbook_text,
    verify_recovery,
)
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def _fixture_plan():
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
    return signal, linkage, classification, impact, plan, verification


def test_runbook_generated_with_verification_steps() -> None:
    signal, _, _, _, plan, verification = _fixture_plan()

    runbook = generate_runbook(signal, plan=plan, verification=verification)

    assert runbook.recommended_option == "rollback_release"
    assert validate_runbook_text(runbook.markdown) == []
    assert "codetrials incident verify-recovery latest" in runbook.markdown
    assert "Manual approval is required" in runbook.markdown
    assert "production" in runbook.markdown.lower()


def test_recovery_execution_is_fixture_only_and_confirm_gated() -> None:
    _, _, _, _, plan, _ = _fixture_plan()

    dry_run = plan_recovery_execution(plan)
    confirmed = plan_recovery_execution(plan, confirm=True)

    assert dry_run.mode == "dry_run"
    assert dry_run.mutation_attempted is False
    assert dry_run.fixture_only is True
    assert "dry_run_only" in dry_run.results
    assert confirmed.mode == "confirmed_fixture"
    assert confirmed.mutation_attempted is False
    assert "confirm_recorded_for_fixture_scaffold" in confirmed.results
    assert any("verify-recovery" in command for command in confirmed.rendered_commands)


def test_incident_runbook_and_recovery_execute_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal, linkage, classification, impact, plan, verification = _fixture_plan()
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    save_failure_classification(root, classification)
    save_impact(root, impact)
    save_recovery_plan(root, plan)
    save_recovery_verification(root, verification)
    out = tmp_path / "runbook.md"

    runbook_result = runner.invoke(app, ["incident", "runbook", "latest", "--out", str(out)])
    validate_result = runner.invoke(app, ["incident", "runbook", "validate", str(out)])
    dry_run_result = runner.invoke(app, ["incident", "recovery", "execute", "--dry-run"])
    confirm_result = runner.invoke(app, ["incident", "recovery", "execute", "--confirm"])

    assert runbook_result.exit_code == 0
    assert "Incident runbook" in runbook_result.output
    assert out.is_file()
    assert validate_result.exit_code == 0
    assert "valid" in validate_result.output
    assert dry_run_result.exit_code == 0
    assert "Mode: dry_run" in dry_run_result.output
    assert "Production mutation attempted: False" in dry_run_result.output
    assert confirm_result.exit_code == 0
    assert "Mode: confirmed_fixture" in confirm_result.output
    latest_runbook = incident_latest_dir(root) / "runbook.md"
    latest_execution = incident_latest_dir(root) / "recovery-execution.json"
    assert latest_runbook.is_file()
    payload = json.loads(latest_execution.read_text())
    assert payload["fixture_only"] is True
    assert payload["mutation_attempted"] is False
