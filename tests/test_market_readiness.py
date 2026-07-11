# pyright: reportUnknownMemberType=false
"""v3.1 Public Launch Surface readiness tests."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.release.v3_1 import (
    REPORT_STEM,
    v3_1_readiness,
    v3_1_readiness_markdown,
    v3_1_readiness_summary,
    write_readiness_reports,
)

runner = CliRunner()
_REPO = Path(__file__).resolve().parents[1]


def test_v3_1_readiness_runs_and_passes_required_checks() -> None:
    checks = v3_1_readiness(_REPO)
    summary = v3_1_readiness_summary(checks)

    assert summary["fail"] == 0, [check.name for check in checks if check.status == "fail"]
    assert summary["ok"] > 55
    assert any(check.name == "market: demo pack generation" for check in checks)
    assert any(check.name == "market: launch readiness benchmark" for check in checks)
    assert any(check.name == "market: fake claim rejection tests" for check in checks)


def test_v3_1_readiness_reports_are_written(tmp_path: Path) -> None:
    checks = v3_1_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)

    for extension in ("json", "md", "html"):
        assert (directory / f"{REPORT_STEM}.{extension}").is_file()

    payload = json.loads((directory / f"{REPORT_STEM}.json").read_text(encoding="utf-8"))
    assert payload["milestone"] == "v3.1"
    assert payload["name"] == "Public Launch Surface"
    assert payload["summary"]["fail"] == 0


def test_v3_1_readiness_markdown_is_source_free() -> None:
    markdown = v3_1_readiness_markdown(v3_1_readiness(_REPO))

    assert "Public Launch Surface" in markdown
    assert "local_demo" in markdown
    for forbidden in (
        "buyer@example.invalid",
        "sk-test",
        "AKIA",
        "BEGIN PRIVATE KEY",
        "guaranteed ROI",
        "customer approved",
    ):
        assert forbidden not in markdown


def test_v3_1_readiness_optional_checks_are_labeled() -> None:
    checks = v3_1_readiness(_REPO)
    optional = [check for check in checks if "(optional)" in check.name]

    assert optional
    assert all(check.status == "warn" for check in optional)


def test_v3_1_readiness_detects_missing_required_files(tmp_path: Path) -> None:
    checks = v3_1_readiness(tmp_path)
    summary = v3_1_readiness_summary(checks)

    assert summary["fail"] > 0
    assert any(check.name == "market: README" and check.status == "fail" for check in checks)


def test_v3_1_readiness_cli_writes_reports(tmp_path: Path) -> None:
    out = tmp_path / "readiness.md"

    result = runner.invoke(app, ["v3.1", "readiness", "--out", str(out)])

    assert result.exit_code == 0, result.output
    assert "CodeTrials v3.1 readiness" in result.output
    assert out.is_file()
    assert "Public Launch Surface" in out.read_text(encoding="utf-8")
    assert (_REPO / ".codetrials" / "readiness" / f"{REPORT_STEM}.json").is_file()
