# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""Batch 6: v3.4 live scanner bridge and assurance runner."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.live.assurance import explain_assurance, run_assurance
from codetrials.live.events import normalize_payload
from codetrials.live.scanner import ingest_scanner_artifact, summarize_scanner_status
from codetrials.risk import scan_and_redact
from tests.git_helpers import create_repository

runner = CliRunner()


def _event(tmp_path: Path, *, event: str = "pull_request") -> Path:
    normalized = normalize_payload(
        {
            "action": "opened",
            "installation": {"id": 1001},
            "repository": {"id": 2002, "private": True},
            "pull_request": {"id": 3003},
            "sender": {"type": "Bot"},
            "changed_files": 2,
        },
        event=event,
        delivery_id=f"delivery-{event}",
    )
    path = tmp_path / "normalized-event.json"
    path.write_text(json.dumps(normalized), encoding="utf-8")
    return path


def _scanner(tmp_path: Path, *, status: str, severity: str = "low") -> Path:
    path = tmp_path / f"scanner-{status}.json"
    path.write_text(
        json.dumps({
            "scanners": [
                {
                    "scanner": "semgrep",
                    "status": status,
                    "issue_count": 0 if status == "passed" else 2,
                    "highest_severity": severity,
                    "freshness": "fresh",
                    "scope": "incremental",
                    "blocking": "blocking" if status == "failed" else "advisory",
                }
            ]
        }),
        encoding="utf-8",
    )
    return path


def test_live_scanner_ingests_status_for_supported_categories_source_free() -> None:
    raw = {
        "scanners": [
            {"scanner": "snyk", "status": "passed", "issue_count": 0, "highest_severity": "none"},
            {
                "scanner": "sonarqube",
                "status": "warning",
                "issues": 2,
                "highest_severity": "medium",
            },
            {"scanner": "semgrep", "status": "passed", "issue_count": 0, "highest_severity": "low"},
            {
                "scanner": "github_code_scanning",
                "status": "passed",
                "issue_count": 0,
                "highest_severity": "low",
            },
            {"scanner": "codeql", "status": "passed", "issue_count": 0, "highest_severity": "low"},
            {
                "scanner": "dependabot",
                "status": "passed",
                "issue_count": 0,
                "highest_severity": "low",
            },
            {
                "scanner": "gitguardian",
                "status": "passed",
                "issue_count": 0,
                "highest_severity": "low",
            },
            {"scanner": "unknown", "status": "unknown", "issue_count": "unknown"},
        ]
    }

    evidence = ingest_scanner_artifact(raw)
    summary = summarize_scanner_status(evidence)

    assert evidence["scanner_count"] == 8
    assert evidence["overall_status_bucket"] == "warning"
    assert summary["scanner_count"] == 8
    text = json.dumps(evidence, sort_keys=True)
    assert "artifactLocation" not in text
    assert not scan_and_redact(text, "scanner-evidence.json").matches


def test_live_scanner_rejects_raw_sarif_and_finding_text() -> None:
    with pytest.raises(ValueError, match="raw scanner details"):
        ingest_scanner_artifact({
            "runs": [{"results": [{"message": {"text": "raw issue text"}}]}],
        })


@pytest.mark.parametrize(
    ("status", "severity", "recommendation"),
    [
        ("passed", "low", "approve_with_evidence"),
        ("warning", "medium", "require_human_review"),
        ("failed", "high", "block_until_fixed"),
    ],
)
def test_live_assurance_runner_reuses_v3_3_policy_outcomes(
    tmp_path: Path,
    status: str,
    severity: str,
    recommendation: str,
) -> None:
    result = run_assurance(
        event_path=_event(tmp_path),
        scanner_path=_scanner(tmp_path, status=status, severity=severity),
    )

    assert result["state"] == "assurance_run_ready"
    assert result["recommendation"] == recommendation
    assert result["proof_valid"] is True
    artifacts = cast("dict[str, object]", result["artifacts"])
    assert "change-policy-decision.json" in artifacts
    assert "source-free" in str(result["privacy"])
    assert not scan_and_redact(json.dumps(result, sort_keys=True), "assurance-run.json").matches


def test_live_assurance_runner_missing_scanner_is_honest_insufficient_evidence(
    tmp_path: Path,
) -> None:
    result = run_assurance(event_path=_event(tmp_path))

    assert result["recommendation"] == "insufficient_evidence"
    warnings = cast("list[object]", result["warnings"])
    assert "scanner evidence missing" in warnings
    assert "scanner_evidence_missing" in json.dumps(result["artifacts"])
    assert "insufficient_evidence" in explain_assurance(result)


def test_live_assurance_cli_run_explain_and_scanner_status(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["live", "init"])
    event_path = _event(root)
    scanner_path = _scanner(root, status="passed", severity="low")

    ingest = runner.invoke(
        app,
        [
            "live",
            "scanner",
            "ingest-artifact",
            "--from",
            str(scanner_path),
            "--out",
            str(root / "scanner-evidence.json"),
        ],
    )
    status = runner.invoke(
        app,
        ["live", "scanner", "status", "--out", str(root / "live-scanner-status.json")],
    )
    run = runner.invoke(
        app,
        [
            "live",
            "assurance",
            "run",
            "--event",
            str(event_path),
            "--scanner",
            str(scanner_path),
            "--out",
            str(root / "assurance-run.json"),
        ],
    )
    explain = runner.invoke(app, ["live", "assurance", "explain", str(root / "assurance-run.json")])

    assert ingest.exit_code == 0, ingest.output
    assert status.exit_code == 0, status.output
    assert run.exit_code == 0, run.output
    assert explain.exit_code == 0, explain.output
    assert "approve_with_evidence" in explain.output
    latest = root / ".codetrials" / "live" / "latest"
    for name in (
        "scanner-evidence.json",
        "live-scanner-status.json",
        "assurance-run.json",
        "change-policy-decision.json",
        "change-assurance-proof.json",
    ):
        assert (latest / name).is_file()
