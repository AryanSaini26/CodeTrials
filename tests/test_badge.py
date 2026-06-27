from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.badge import build_badge, verify_badge, verify_badge_svg
from codetrials.cli import app
from codetrials.db import RunRepository
from codetrials.db.models import SuiteRunRecord
from codetrials.registry import (
    build_registry_record,
    load_registry_record,
    publish_registry_record,
    verify_registry_record,
)
from tests.git_helpers import create_repository

runner = CliRunner()


def _history(tmp_path: Path) -> RunRepository:
    history = RunRepository(tmp_path)
    history.insert_suite_run(
        SuiteRunRecord(
            id="suite-b", suite_name="Bench", suite_path="x", repo_root=str(tmp_path),
            base_commit="a", started_at="s", finished_at="f", status="passed",
            total_runs=1, passed_runs=1, failed_runs=0, blocked_runs=0, error_runs=0,
            average_score=88, artifact_directory=str(tmp_path / "runs"),
            report_json_path=None, report_html_path=None,
        )
    )
    return history


def test_badge_has_markdown_and_svg(tmp_path: Path) -> None:
    badge = build_badge(_history(tmp_path), "suite-b")
    assert "CodeTrials Verified" in badge.markdown
    assert badge.report_id == "suite-b"
    svg = badge.svg()
    assert svg.startswith("<svg")
    assert "passed 88" in svg


def test_verify_badge_round_trip(tmp_path: Path) -> None:
    history = _history(tmp_path)
    badge = build_badge(history, "suite-b")
    assert verify_badge(history, "suite-b", badge.token)
    assert not verify_badge(history, "suite-b", "wrongtoken")
    path = tmp_path / "badge.svg"
    path.write_text(badge.svg(), encoding="utf-8")
    assert verify_badge_svg(history, path)


def test_verify_unknown_run(tmp_path: Path) -> None:
    assert not verify_badge(_history(tmp_path), "nope", "x")


def test_standard_badge_and_registry_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = create_repository(tmp_path / "repo")
    _history(repo)
    monkeypatch.chdir(repo)
    badge = repo / "badge.svg"

    generated = runner.invoke(app, ["standard", "badge", "latest", "--out", str(badge)])
    verified = runner.invoke(app, ["standard", "badge", "verify", str(badge)])
    dry_run = runner.invoke(app, ["registry", "publish", "latest", "--dry-run"])
    published = runner.invoke(app, ["registry", "publish", "latest", "--no-dry-run"])
    registry_verified = runner.invoke(app, ["registry", "verify", "acv-suite-b"])

    assert generated.exit_code == 0
    assert "data-codetrials-token" in badge.read_text(encoding="utf-8")
    assert verified.exit_code == 0
    assert dry_run.exit_code == 0
    assert "Dry run" in dry_run.stdout
    assert published.exit_code == 0
    assert registry_verified.exit_code == 0


def test_registry_record_validation(tmp_path: Path) -> None:
    history = _history(tmp_path)
    record = build_registry_record(history, "suite-b")

    assert record.package_id == "acv-suite-b"
    assert verify_registry_record(record)
    assert publish_registry_record(tmp_path, record, dry_run=True) is None
    written = publish_registry_record(tmp_path, record, dry_run=False)
    assert written is not None
    assert load_registry_record(tmp_path, "acv-suite-b") == record
