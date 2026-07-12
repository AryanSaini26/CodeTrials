# pyright: reportUnknownMemberType=false
"""Batch 19: v3.3 Agentic Change Assurance readiness."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from codetrials.cli import app
from codetrials.release.v3_3 import (
    v3_3_readiness,
    v3_3_readiness_markdown,
    v3_3_readiness_summary,
    write_readiness_reports,
)

_REPO = Path(__file__).resolve().parents[1]
runner = CliRunner()


def test_v3_3_readiness_passes_required_checks() -> None:
    checks = v3_3_readiness(_REPO)
    summary = v3_3_readiness_summary(checks)

    assert summary["fail"] == 0, [c for c in checks if c.status == "fail"]
    assert summary["ok"] > 50
    assert any(c.name == "change: feed adapters" and c.status == "ok" for c in checks)
    assert any(c.name == "change: release check" and c.status == "ok" for c in checks)


def test_v3_3_readiness_reports_written(tmp_path: Path) -> None:
    checks = v3_3_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)

    for ext in ("json", "md", "html"):
        assert (directory / f"v3.3-agentic-change-assurance-readiness.{ext}").is_file()
        assert (directory / f"v3.3-agentic-change-control-readiness.{ext}").is_file()
    payload = json.loads(
        (directory / "v3.3-agentic-change-assurance-readiness.json").read_text(
            encoding="utf-8"))
    assert payload["milestone"] == "v3.3"
    assert payload["summary"]["fail"] == 0


def test_v3_3_readiness_markdown_source_free() -> None:
    md = v3_3_readiness_markdown(v3_3_readiness(_REPO))

    assert "Agentic Change Assurance" in md
    assert "Required" in md
    assert "password" not in md.lower()
    assert "raw diff" not in md.lower()


def test_v3_3_optional_checks_are_labeled() -> None:
    optional = [c for c in v3_3_readiness(_REPO) if "(optional)" in c.name]

    assert optional
    assert all(c.status == "warn" for c in optional)


def test_v3_3_readiness_cli_writes_reports(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(_REPO)
    out = tmp_path / "v3.3-readiness.md"

    result = runner.invoke(app, ["v3.3", "readiness", "--out", str(out)])

    assert result.exit_code == 0, result.stdout
    assert out.is_file()
    assert "CodeTrials v3.3 readiness" in result.stdout
    reports_dir = _REPO / ".codetrials" / "readiness"
    assert (reports_dir / "v3.3-agentic-change-assurance-readiness.json").is_file()
    assert (reports_dir / "v3.3-agentic-change-control-readiness.json").is_file()
