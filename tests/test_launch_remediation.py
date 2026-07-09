# pyright: reportMissingParameterType=false, reportUnknownMemberType=false
"""v3.0 Launch Kit remediation summary tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.launch.remediation import (
    REMEDIATION_CATEGORIES,
    remediation_summary_markdown,
    summarize_remediation,
    write_remediation_report,
    write_remediation_summary,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _write_artifact(root: Path, name: str, text: str = "source-free artifact\n") -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_launch_remediation_missing_source_lists_all_actions(tmp_path: Path) -> None:
    summary = summarize_remediation(tmp_path / "missing")
    markdown = remediation_summary_markdown(summary)

    assert len(summary.recommendations) == len(REMEDIATION_CATEGORIES)
    assert all(item.status == "needs_evidence" for item in summary.recommendations)
    assert any("artifact source does not exist" in warning for warning in summary.warnings)
    assert any("missing evidence" in warning for warning in summary.warnings)
    for category in REMEDIATION_CATEGORIES:
        assert category in markdown
    assert "Evidence hashes: unavailable" in markdown


def test_launch_remediation_partial_evidence_hashes(tmp_path: Path) -> None:
    source = tmp_path / ".codetrials"
    _write_artifact(source, "github/permissions.md", "GitHub permission review\n")
    _write_artifact(source, "privacy/summary.md", "privacy and redaction summary\n")
    _write_artifact(source, "proof/proof.json", '{"proof": "verification"}\n')

    summary = summarize_remediation(source)
    by_category = {item.category: item for item in summary.recommendations}

    for category in (
        "tighten_github_permissions",
        "enforce_privacy_policy",
        "verify_proofs",
    ):
        assert by_category[category].status == "evidence_available"
        assert by_category[category].evidence_hashes
    assert by_category["enable_mcp_auth"].status == "needs_evidence"
    assert any("missing evidence" in warning for warning in summary.warnings)

    summary_path = write_remediation_summary(source, tmp_path / "remediation-summary.md")
    report_path = write_remediation_report(tmp_path / "remediation-summary.html", summary_path)

    assert "sha256" in summary_path.read_text(encoding="utf-8")
    assert "CodeTrials Launch Remediation Summary" in report_path.read_text(encoding="utf-8")


def test_launch_remediation_critical_private_patterns_do_not_escape(tmp_path: Path) -> None:
    source = tmp_path / ".codetrials"
    _write_artifact(
        source,
        "gateway/credential-scope.md",
        "critical blocked credential secret token=super-secret\n",
    )

    summary = summarize_remediation(source)
    credential = {
        item.category: item for item in summary.recommendations
    }["tighten_credential_scope"]
    markdown = remediation_summary_markdown(summary)

    assert credential.priority == "critical"
    assert credential.evidence_hashes
    assert any("private data pattern" in warning for warning in credential.warnings)
    assert "super-secret" not in markdown
    assert "Evidence hashes:" in markdown


def test_launch_remediation_cli_summarize_and_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = create_repository(tmp_path / "repo")
    monkeypatch.chdir(root)
    _write_artifact(root / ".codetrials", "privacy/summary.md", "privacy and redaction\n")

    summarized = runner.invoke(
        app,
        [
            "launch",
            "remediation",
            "summarize",
            "--from",
            ".codetrials",
            "--out",
            "remediation-summary.md",
        ],
    )
    assert summarized.exit_code == 0, summarized.output
    assert (root / "remediation-summary.md").is_file()

    reported = runner.invoke(
        app,
        [
            "launch",
            "remediation",
            "report",
            "--summary",
            "remediation-summary.md",
            "--out",
            "remediation-summary.html",
        ],
    )
    assert reported.exit_code == 0, reported.output
    assert "CodeTrials Launch Remediation Summary" in (
        root / "remediation-summary.html"
    ).read_text(encoding="utf-8")
