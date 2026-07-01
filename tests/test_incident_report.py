from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.incident import (
    build_incident_proof,
    render_incident_report_html,
    render_incident_report_markdown,
    save_incident_proof,
)
from tests.git_helpers import create_repository
from tests.test_incident_proof import full_incident_fixture

runner = CliRunner()


def test_incident_report_markdown_contains_required_sections(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    full_incident_fixture(root)
    save_incident_proof(root, build_incident_proof(root))

    markdown = render_incident_report_markdown(root)

    for heading in (
        "Incident summary",
        "Severity and impact buckets",
        "Linked release",
        "AI-change attribution",
        "Timeline",
        "Causal graph summary",
        "Failure classification",
        "Recovery plan",
        "Recovery verification",
        "Follow-up actions",
        "Policy update plan",
        "Proof verification",
        "Limitations",
    ):
        assert f"## {heading}" in markdown
    assert "Confidence:" in markdown
    assert "Signature and hashes: verified" in markdown
    assert "ctrel_payment_ai_001" in markdown


def test_incident_report_html_generated_and_public_safe(tmp_path: Path) -> None:
    root = create_repository(tmp_path / "repo")
    full_incident_fixture(root)
    save_incident_proof(root, build_incident_proof(root))

    html = render_incident_report_html(root)
    lowered = html.lower()

    assert html.startswith("<!doctype html>")
    assert "CodeTrials Incident Forensics Report" in html
    assert "raw logs" not in lowered
    assert "person@example.com" not in lowered
    assert "sk-live-" not in lowered
    assert "fixture://" not in lowered


def test_incident_report_cli_writes_html_and_markdown(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    full_incident_fixture(root)
    save_incident_proof(root, build_incident_proof(root))
    html_out = tmp_path / "incident-forensics-report.html"
    md_out = tmp_path / "incident-forensics-report.md"

    html_result = runner.invoke(app, ["incident", "report", "latest", "--out", str(html_out)])
    md_result = runner.invoke(
        app,
        [
            "incident",
            "report",
            "latest",
            "--format",
            "markdown",
            "--out",
            str(md_out),
        ],
    )

    assert html_result.exit_code == 0
    assert md_result.exit_code == 0
    assert html_out.read_text(encoding="utf-8").startswith("<!doctype html>")
    assert md_out.read_text(encoding="utf-8").startswith("# CodeTrials Incident")
