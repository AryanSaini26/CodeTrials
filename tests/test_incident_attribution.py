from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_attribution,
    link_release_file,
    load_incident_signal_file,
    save_incident_signal,
    save_release_linkage,
)
from codetrials.incident.linkage import IncidentReleaseCandidate, IncidentReleaseLinkResult
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def _link_result(
    status: str,
    candidates: tuple[IncidentReleaseCandidate, ...],
) -> IncidentReleaseLinkResult:
    linked = next(
        (candidate.release_id for candidate in candidates if candidate.decision == "linked"),
        None,
    )
    return IncidentReleaseLinkResult(
        incident_id="ctinc_test",
        status=status,
        linked_release_id=linked,
        candidates=candidates,
        explanation="test",
    )


def test_payment_fixture_attribution_is_confirmed() -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    attribution = build_attribution(signal, linkage)
    assert attribution.classification == "confirmed_by_fixture"
    assert attribution.confidence == "confirmed_by_fixture"


def test_likely_possible_unlikely_and_insufficient_attribution() -> None:
    signal = load_incident_signal_file(INCIDENTS / "custom-json-signal.json")
    likely = _link_result(
        "linked",
        (
            IncidentReleaseCandidate(
                "ctrel_api_ai",
                1,
                95,
                "linked",
                ("release_time_window", "service_or_blast_radius_match", "ai_generated_change"),
                (),
            ),
        ),
    )
    possible = _link_result(
        "linked",
        (
            IncidentReleaseCandidate(
                "ctrel_api_possible",
                1,
                60,
                "linked",
                ("release_time_window", "ai_generated_change"),
                (),
            ),
        ),
    )
    unlikely = _link_result(
        "not_linked",
        (IncidentReleaseCandidate("ctrel_other", 1, 30, "not_linked", (), ()),),
    )
    insufficient = _link_result(
        "insufficient_evidence",
        (
            IncidentReleaseCandidate(
                "ctrel_missing",
                1,
                0,
                "insufficient_evidence",
                (),
                ("evidence_complete",),
            ),
        ),
    )

    assert build_attribution(signal, likely).classification == "likely"
    assert build_attribution(signal, possible).classification == "possible"
    assert build_attribution(signal, unlikely).classification == "unlikely"
    missing = build_attribution(signal, insufficient)
    assert missing.classification == "insufficient_evidence"
    assert missing.counter_evidence_hashes


def test_ai_change_attribution_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    out = tmp_path / "attribution.json"

    result = runner.invoke(
        app,
        ["incident", "ai-change-attribution", "latest", "--out", str(out)],
    )
    explain = runner.invoke(app, ["incident", "ai-change-attribution", "explain", "latest"])

    assert result.exit_code == 0
    assert "confirmed_by_fixture" in result.output
    assert explain.exit_code == 0
    assert "AI-change attribution" in explain.output
    assert json.loads(out.read_text(encoding="utf-8"))["classification"] == "confirmed_by_fixture"
