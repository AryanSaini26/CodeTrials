# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false, reportArgumentType=false, reportOperatorIssue=false, reportIndexIssue=false
"""Tests for the secret broker (Phase 12). Uses fake secrets only."""

from __future__ import annotations

from pathlib import Path

from codetrials.kernel.runner import create_execution_cell, run_in_cell
from codetrials.kernel.secret_broker import (
    REDACTION,
    build_secret_report,
    contains_secret,
    detect_secrets,
    fake_secret_corpus,
    redact,
    scan_text,
)


def test_detects_fake_aws_key() -> None:
    corpus = fake_secret_corpus()
    matches = detect_secrets(corpus["cloud_key"])
    assert any(m.secret_class == "cloud_key" for m in matches)


def test_detects_fake_github_and_model_tokens() -> None:
    corpus = fake_secret_corpus()
    assert contains_secret(corpus["github_token"])
    assert contains_secret(corpus["openai_key"])
    assert contains_secret(corpus["anthropic_key"])


def test_detects_jwt_db_url_private_key() -> None:
    corpus = fake_secret_corpus()
    assert any(m.secret_class == "jwt" for m in detect_secrets(corpus["jwt"]))
    assert any(m.secret_class == "database_url" for m in detect_secrets(corpus["database_url"]))
    assert any(m.secret_class == "private_key" for m in detect_secrets(corpus["private_key"]))


def test_redaction_removes_secret() -> None:
    corpus = fake_secret_corpus()
    redacted = redact(f"token is {corpus['github_token']} done")
    assert corpus["github_token"] not in redacted
    assert REDACTION in redacted


def test_scan_reports_classes_not_values() -> None:
    corpus = fake_secret_corpus()
    result = scan_text(corpus["github_token"])
    assert result["found"] >= 1
    assert corpus["github_token"] not in str(result["redacted_preview"])


def test_env_read_blocked_and_reported(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    cell = create_execution_cell(tmp_path, backend="local-sim")
    run_in_cell(tmp_path, "latest", "cat .env")
    report = build_secret_report(tmp_path, cell.cell_id)
    assert report.total >= 1
    assert report.blocked >= 1


def test_public_report_has_no_raw_secret(tmp_path: Path) -> None:
    (tmp_path / ".codetrials" / "kernel").mkdir(parents=True)
    cell = create_execution_cell(tmp_path, backend="local-sim")
    run_in_cell(tmp_path, "latest", "printenv AWS_SECRET_KEY")
    report = build_secret_report(tmp_path, cell.cell_id)
    serialized = str(report.to_public_dict())
    assert "AWS_SECRET_KEY" not in serialized  # only hashes/classes are public
