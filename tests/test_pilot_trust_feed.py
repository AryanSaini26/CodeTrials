from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.runtime_store import init_runtime_layout
from codetrials.pilot.trust_feed import build_trust_feed
from codetrials.trust.evidence import index_evidence
from codetrials.trust.freshness import compute_freshness


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("trust feed\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.email=t@t",
            "-c",
            "user.name=t",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "-m",
            "init",
        ],
        cwd=path,
        check=True,
    )


def _write_normalized(latest: Path) -> None:
    event = {
        "event_id": "ctpilot_trust",
        "schema_version": "1.0",
        "event_category": "mcp_tool_call",
        "source_system": "mcp",
        "agent_identity_hash": "a" * 64,
        "session_hash": "b" * 64,
        "tool_category": "network",
        "permission_category": "network_access",
        "data_labels": ["repo_internal"],
        "decision_category": "unknown",
        "risk_bucket": "low",
        "artifact_hash": "c" * 64,
        "created_at": "2026-07-08T00:00:00+00:00",
    }
    (latest / "normalized-telemetry.json").write_text(
        json.dumps({
            "schema_version": "1.0",
            "event_count": 1,
            "source_counts": {"mcp": 1},
            "events": [event],
        }),
        encoding="utf-8",
    )


def test_trust_feed_indexes_pilot_proof_report_and_telemetry(tmp_path: Path) -> None:
    latest = init_runtime_layout(tmp_path)
    _write_normalized(latest)

    feed = build_trust_feed(tmp_path, tmp_path / "trust-pilot-feed.json")

    assert feed["kind"] == "trust_pilot_feed"
    assert feed["pilot_has_proof"] is True
    assert feed["pilot_has_report"] is True
    assert feed["pilot_has_telemetry"] is True
    categories = cast(list[str], feed["pilot_evidence_categories"])
    assert "telemetry" in categories
    assert (latest / "pilot-telemetry.json").is_file()
    freshness = cast(dict[str, object], feed["freshness"])
    results = cast(list[dict[str, object]], freshness["results"])
    assert any(
        result["source_system"] == "pilot" and result["evidence_category"] == "telemetry"
        for result in results
    )


def test_trust_evidence_index_from_codetrials_sees_pilot_artifacts(tmp_path: Path) -> None:
    latest = init_runtime_layout(tmp_path)
    _write_normalized(latest)
    build_trust_feed(tmp_path, tmp_path / "trust-pilot-feed.json")

    index = index_evidence(tmp_path, tmp_path / ".codetrials")
    pilot_entries = [
        entry for entry in cast(list[dict[str, object]], index["entries"])
        if entry["source_system"] == "pilot"
    ]
    categories = {str(entry["evidence_category"]) for entry in pilot_entries}
    assert {"proof", "report", "telemetry"} <= categories

    freshness = compute_freshness(index)
    freshness_results = cast(list[dict[str, object]], freshness["results"])
    assert any(result["evidence_category"] == "telemetry" for result in freshness_results)


def test_pilot_feed_trust_cli_and_trust_index_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    latest = init_runtime_layout(tmp_path)
    _write_normalized(latest)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    feed = runner.invoke(app, ["pilot", "feed", "trust", "--out", "trust-pilot-feed.json"])
    assert feed.exit_code == 0, feed.output
    assert "Trust pilot feed" in feed.output

    index = runner.invoke(
        app,
        ["trust", "evidence", "index", "--from", ".codetrials", "--out", "evidence-index.json"],
    )
    assert index.exit_code == 0, index.output
    evidence = json.loads((tmp_path / "evidence-index.json").read_text(encoding="utf-8"))
    assert "pilot" in evidence["source_systems"]
    categories = {
        entry["evidence_category"]
        for entry in cast(list[dict[str, object]], evidence["entries"])
        if entry["source_system"] == "pilot"
    }
    assert "telemetry" in categories
