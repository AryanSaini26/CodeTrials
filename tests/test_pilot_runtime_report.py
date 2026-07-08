# pyright: reportUnknownMemberType=false

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.pilot.runtime_report import (
    FORBIDDEN_REPORT_TERMS,
    REPORT_SECTIONS,
    build_runtime_report,
    render_runtime_report_html,
    render_runtime_report_markdown,
    write_runtime_report,
)
from codetrials.pilot.runtime_store import init_runtime_layout
from codetrials.pilot.telemetry_normalizer import normalize_event


def _git_init(path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    (path / "README.md").write_text("pilot runtime report\n", encoding="utf-8")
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


def _seed_normalized(path: Path) -> None:
    latest = init_runtime_layout(path)
    events = [
        normalize_event(
            "agent",
            {"agent_category": "codex", "outcome": "success", "tool_category": "repo"},
            0,
        ),
        normalize_event(
            "mcp",
            {
                "tool_category": "repo",
                "permission_category": "file_read",
                "input_label": "repo_internal",
                "decision_category": "allowed",
            },
            1,
        ),
        normalize_event(
            "ci",
            {"status": "success", "workflow_bucket": "tests", "tool_category": "ci"},
            2,
        ),
    ]
    document: dict[str, object] = {
        "schema_version": "1.0",
        "event_count": len(events),
        "source_counts": {"agent": 1, "ci": 1, "mcp": 1},
        "events": events,
        "privacy": "source-free; categories, buckets, hashes, labels, decisions, and risk only",
    }
    (latest / "normalized-telemetry.json").write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def test_runtime_report_has_required_sections(tmp_path: Path) -> None:
    _seed_normalized(tmp_path)

    report = build_runtime_report(tmp_path)

    assert tuple(report.sections) == REPORT_SECTIONS
    assert "recommended_next_steps" in report.sections
    assert "proof_verification" in report.sections
    assert "3 normalized event(s)" in report.sections["telemetry_summary"]


def test_runtime_report_renders_html_and_markdown(tmp_path: Path) -> None:
    _seed_normalized(tmp_path)
    report = build_runtime_report(tmp_path)

    html = render_runtime_report_html(report)
    markdown = render_runtime_report_markdown(report)

    assert "<h2 id='proof_verification'>Proof Verification</h2>" in html
    assert "## Recommended Next Steps" in markdown
    assert "## Proof Verification" in markdown
    for section in REPORT_SECTIONS:
        assert section.replace("_", " ").title() in markdown


def test_runtime_report_writes_outputs_and_excludes_forbidden_terms(tmp_path: Path) -> None:
    _seed_normalized(tmp_path)
    html_path = tmp_path / "pilot-report.html"
    markdown_path = tmp_path / "pilot-report.md"

    write_runtime_report(tmp_path, html_path, fmt="html")
    write_runtime_report(tmp_path, markdown_path, fmt="markdown")

    combined = (
        html_path.read_text(encoding="utf-8").lower()
        + markdown_path.read_text(encoding="utf-8").lower()
    )
    for term in FORBIDDEN_REPORT_TERMS:
        assert term not in combined
    assert "not a certification" in combined
    assert "proof" in combined


def test_runtime_report_cli_without_pilot_id(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _git_init(tmp_path)
    _seed_normalized(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()

    html_result = runner.invoke(app, ["pilot", "report", "--out", "pilot-report.html"])
    assert html_result.exit_code == 0, html_result.output
    assert (tmp_path / "pilot-report.html").is_file()
    assert "Proof Verification" in (tmp_path / "pilot-report.html").read_text(encoding="utf-8")

    markdown_result = runner.invoke(
        app,
        ["pilot", "report", "--format", "markdown", "--out", "pilot-report.md"],
    )
    assert markdown_result.exit_code == 0, markdown_result.output
    assert (tmp_path / "pilot-report.md").is_file()
    assert "## Recommended Next Steps" in (tmp_path / "pilot-report.md").read_text(
        encoding="utf-8"
    )
