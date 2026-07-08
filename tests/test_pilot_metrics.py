from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.metrics import (
    METRIC_FIELDS,
    build_metrics,
    render_metrics_html,
    write_metrics_report,
)
from codetrials.pilot.runtime_store import init_runtime_layout


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("pilot metrics\n", encoding="utf-8")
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


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def test_pilot_metrics_generated_from_local_artifacts(tmp_path: Path) -> None:
    latest = init_runtime_layout(tmp_path)
    _write_json(tmp_path / "github-webhook-events.json", {"event_count": 2, "events": []})
    _write_json(latest / "mcp-events.json", {"event_count": 3, "events": []})
    _write_json(tmp_path / "ci-events.json", {"event_count": 4, "events": []})
    _write_json(latest / "agent-events.json", {"event_count": 5, "events": []})
    _write_json(tmp_path / "normalized-telemetry.json", {"event_count": 14, "events": []})
    _write_json(tmp_path / "privacy-check.json", {"valid": False, "finding_count": 2})
    _write_json(latest / "mcp-privacy-check.json", {"valid": False, "raw_inputs_present": True})
    _write_json(
        tmp_path / "refresh-result.json",
        {"state": "refresh_complete", "refreshed_count": 2},
    )
    _write_json(tmp_path / "adr-pilot-feed.json", {"kind": "adr_pilot_feed"})
    _write_json(tmp_path / "trust-pilot-feed.json", {"kind": "trust_pilot_feed"})
    (tmp_path / "pilot-report.html").write_text("<html>report</html>\n", encoding="utf-8")
    (tmp_path / "pilot-security-review-package").mkdir()
    (tmp_path / "pilot-security-review-package" / "README.md").write_text(
        "review\n",
        encoding="utf-8",
    )
    _write_json(tmp_path / "pilot-proof.json", {"artifact_count": 3})

    metrics = build_metrics(tmp_path)

    assert metrics.integrations_configured == 5
    assert metrics.webhook_events_ingested == 2
    assert metrics.mcp_events_ingested == 3
    assert metrics.ci_events_ingested == 4
    assert metrics.agent_events_ingested == 5
    assert metrics.telemetry_events_normalized == 14
    assert metrics.privacy_rejections == 3
    assert metrics.refreshes_completed == 1
    assert metrics.adr_feeds_generated == 1
    assert metrics.trust_feeds_generated == 1
    assert metrics.pilot_reports_generated >= 1
    assert metrics.security_review_packages_generated == 1
    assert metrics.proofs_generated == 1


def test_pilot_metrics_demo_mode_and_no_business_claims(tmp_path: Path) -> None:
    init_runtime_layout(tmp_path)
    metrics = build_metrics(tmp_path)
    payload = metrics.model_dump(mode="json")
    html = render_metrics_html(metrics)
    combined = (json.dumps(payload, sort_keys=True) + html).lower()

    assert metrics.mode == "local_demo"
    assert metrics.demo_mode is True
    assert set(METRIC_FIELDS) == set(metrics.metric_values())
    for forbidden in ("customer_count", "production_usage", "arr", "mrr"):
        assert forbidden not in combined
    assert "revenue metrics" in combined
    for field in payload:
        assert "revenue" not in field


def test_pilot_metrics_report_and_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    init_runtime_layout(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    metrics = runner.invoke(app, ["pilot", "metrics"])
    assert metrics.exit_code == 0, metrics.output
    assert "local demo" in metrics.output
    assert "integrations_configured" in metrics.output

    report = runner.invoke(app, ["pilot", "metrics", "report", "--out", "pilot-metrics.html"])
    assert report.exit_code == 0, report.output
    text = (tmp_path / "pilot-metrics.html").read_text(encoding="utf-8")
    assert "Production Pilot Runtime metrics" in text
    assert "not production, customer, or revenue metrics" in text

    written = write_metrics_report(tmp_path, tmp_path / "manual-metrics.html")
    assert written.mode == "local_demo"
