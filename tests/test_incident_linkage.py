from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    incident_latest_dir,
    ingest_incident_file,
    link_release_file,
    load_incident_signal_file,
    save_incident_signal,
)
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def _payment_signal():
    return load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")


def test_incident_links_to_matching_release_fixture() -> None:
    result = link_release_file(_payment_signal(), RELEASES / "incident-matching-release.json")
    assert result.status == "linked"
    assert result.linked_release_id == "ctrel_payment_ai_001"
    assert result.candidates[0].decision == "linked"
    assert "service_or_blast_radius_match" in result.candidates[0].evidence_signals
    assert "monitor_or_telemetry_match" in result.candidates[0].evidence_signals


def test_nonmatching_release_is_not_linked() -> None:
    result = link_release_file(_payment_signal(), RELEASES / "incident-nonmatching-release.json")
    assert result.status == "not_linked"
    assert result.linked_release_id is None
    assert result.candidates[0].decision == "not_linked"


def test_missing_release_evidence_is_insufficient() -> None:
    result = link_release_file(_payment_signal(), RELEASES / "incident-insufficient-release.json")
    assert result.status == "insufficient_evidence"
    assert result.candidates[0].decision == "insufficient_evidence"
    assert "evidence_complete" in result.candidates[0].missing_evidence


def test_multiple_candidate_releases_are_ranked() -> None:
    result = link_release_file(
        _payment_signal(),
        RELEASES / "incident-release-history.json",
        history=True,
    )
    assert result.status == "linked"
    assert result.candidates[0].release_id == "ctrel_payment_ai_001"
    assert result.candidates[0].rank == 1
    assert result.candidates[0].score > result.candidates[1].score
    assert result.candidates[-1].decision == "insufficient_evidence"


def test_incident_link_release_cli_and_explain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = ingest_incident_file(
        "fixture",
        INCIDENTS / "payment-error-spike-after-ai-release.json",
    )
    save_incident_signal(root, signal)

    link_result = runner.invoke(
        app,
        [
            "incident",
            "link-release",
            "latest",
            "--from-release-history",
            str(RELEASES / "incident-release-history.json"),
        ],
    )
    explain_result = runner.invoke(app, ["incident", "link-release", "explain", "latest"])

    assert link_result.exit_code == 0
    assert "ctrel_payment_ai_001" in link_result.output
    assert explain_result.exit_code == 0
    assert "Incident release linkage" in explain_result.output
    linked_path = incident_latest_dir(root) / "linked-release.json"
    payload = json.loads(linked_path.read_text(encoding="utf-8"))
    assert payload["status"] == "linked"
    assert payload["linked_release_id"] == "ctrel_payment_ai_001"
