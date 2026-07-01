from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_timeline,
    incident_latest_dir,
    link_release_file,
    load_incident_signal_file,
    save_incident_signal,
    save_release_linkage,
)
from tests.git_helpers import create_repository

runner = CliRunner()
INCIDENTS = Path(__file__).parents[1] / "fixtures" / "incidents"
RELEASES = Path(__file__).parents[1] / "fixtures" / "releases"


def test_incident_timeline_builds_sorted_complete_events() -> None:
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    timeline = build_timeline(signal, linked_release=linkage)

    assert timeline.schema_version == "1.0"
    assert len(timeline.events) == 3
    assert [event.timestamp for event in timeline.events] == sorted(
        event.timestamp for event in timeline.events
    )
    assert {event.category for event in timeline.events} >= {"incident", "monitor", "release"}
    assert "ctrel_payment_ai_001" in timeline.explanation


def test_incident_timeline_handles_partial_inputs_without_linkage() -> None:
    signal = load_incident_signal_file(INCIDENTS / "degraded-payment-signal.json")
    timeline = build_timeline(signal)

    assert len(timeline.events) == 2
    assert all(event.event_id.startswith("ctevt_") for event in timeline.events)
    assert all("raw logs" not in event.public_safe_summary.lower() for event in timeline.events)


def test_incident_timeline_cli_build_show_and_explain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    signal = load_incident_signal_file(INCIDENTS / "payment-error-spike-after-ai-release.json")
    linkage = link_release_file(signal, RELEASES / "incident-matching-release.json")
    save_incident_signal(root, signal)
    save_release_linkage(root, linkage)
    out = tmp_path / "timeline.json"

    build_result = runner.invoke(app, ["incident", "timeline", "latest", "--out", str(out)])
    show_result = runner.invoke(app, ["incident", "timeline", "show", "latest"])
    explain_result = runner.invoke(app, ["incident", "timeline", "explain", "latest"])

    assert build_result.exit_code == 0
    assert "Built incident timeline" in build_result.output
    assert show_result.exit_code == 0
    assert "release_assurance" in show_result.output
    assert explain_result.exit_code == 0
    assert "Incident timeline" in explain_result.output
    assert out.is_file()
    saved = json.loads((incident_latest_dir(root) / "timeline.json").read_text(encoding="utf-8"))
    assert saved["incident_id"] == signal.incident_id
    assert len(saved["events"]) == 3
    assert all(str(event["artifact_hash"]).startswith("sha256:") for event in saved["events"][:2])
