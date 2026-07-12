# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""Batch 9: v3.4 live health doctor and pilot package."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.live.health import build_health_report
from codetrials.live.pilot_package import build_pilot_package, render_pilot_report
from codetrials.risk import scan_and_redact
from tests.git_helpers import create_repository

runner = CliRunner()


def test_live_health_report_separates_blocking_and_advisory(
    tmp_path: Path,
) -> None:
    root = create_repository(tmp_path / "repo")
    report = build_health_report(root, environ={})
    checks = cast("list[dict[str, object]]", report["checks"])

    assert report["state"] == "live_ready"
    assert report["blocking_count"] == 0
    assert int(cast("int", report["advisory_count"])) >= 1
    assert any(check["severity"] == "advisory" for check in checks)
    assert any(check["name"] == "check dry-run works" for check in checks)
    assert not scan_and_redact(json.dumps(report, sort_keys=True), "health.json").matches


def test_live_health_report_respects_scopes_and_env_names(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    report = build_health_report(root, scopes={"core", "github"}, environ={})
    checks = cast("list[dict[str, object]]", report["checks"])

    assert set(cast("list[str]", report["scopes"])) == {"core", "github"}
    assert {str(check["scope"]) for check in checks} <= {"core", "github"}
    text = json.dumps(report, sort_keys=True)
    assert "CODETRIALS_GITHUB_WEBHOOK_SECRET" in text
    assert "codetrials-live-fixture-secret" not in text


def test_live_health_and_doctor_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["live", "init"])

    health = runner.invoke(app, ["live", "health", "--out", str(root / "live-health.json")])
    doctor = runner.invoke(app, ["live", "doctor", "--github", "--ci"])

    assert health.exit_code == 0, health.output
    assert doctor.exit_code == 0, doctor.output
    assert "Live health" in health.output
    assert "github" in doctor.output
    assert "ci" in doctor.output
    assert (root / ".codetrials/live/latest/live-health.json").is_file()


def test_live_pilot_package_is_source_free_and_complete(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    out = root / "live-pilot-package"
    manifest = build_pilot_package(root, out)

    expected = {
        "README.md",
        "github-app-manifest.json",
        "github-permissions.md",
        "github-config.example.yaml",
        "codetrials-assurance.yml",
        "webhook-setup.md",
        "privacy-boundaries.md",
        "security-review.md",
        "demo-fixtures/source-free-event.json",
        "sample-assurance-run.json",
        "sample-check-preview.json",
        "sample-pr-comment-preview.md",
        "sample-proof.json",
        "live-pilot-report.html",
        "troubleshooting.md",
        "package-manifest.json",
    }
    assert manifest["state"] == "pilot_package_ready"
    for relative in expected:
        assert (out / relative).is_file(), relative

    combined = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(out.rglob("*"))
        if path.is_file()
    )
    assert "codetrials-live-fixture-secret" not in combined
    assert "raw_diff" not in combined
    assert "source_code" not in combined
    for fake_claim in ("customer", "revenue", "production usage", "compliance certified"):
        assert fake_claim not in combined.lower()
    assert not scan_and_redact(combined, "live-pilot-package").matches


def test_live_pilot_report_and_cli(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    runner.invoke(app, ["live", "init"])
    report = render_pilot_report(root)

    assert "CodeTrials Live Pilot Report" in report
    assert "pilot_candidate" in report

    package = runner.invoke(
        app,
        ["live", "pilot", "package", "--out", str(root / "handoff")],
    )
    report_cli = runner.invoke(
        app,
        ["live", "pilot", "report", "--out", str(root / "live-pilot-report.html")],
    )

    assert package.exit_code == 0, package.output
    assert report_cli.exit_code == 0, report_cli.output
    assert (root / "handoff/package-manifest.json").is_file()
    assert (root / "live-pilot-report.html").is_file()
    assert (root / ".codetrials/live/latest/live-pilot-report.html").is_file()
    assert (root / ".codetrials/live/latest/live-pilot-package-manifest.json").is_file()
