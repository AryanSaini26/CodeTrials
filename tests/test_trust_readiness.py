# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 36: v2.6 readiness."""

from __future__ import annotations

from pathlib import Path

from codetrials.release.v2_6 import (
    v2_6_readiness,
    v2_6_readiness_markdown,
    v2_6_readiness_summary,
    write_readiness_reports,
)

_REPO = Path(__file__).resolve().parents[1]


def test_readiness_runs_and_passes_required() -> None:
    checks = v2_6_readiness(_REPO)
    summary = v2_6_readiness_summary(checks)
    assert summary["fail"] == 0, [c.name for c in checks if c.status == "fail"]
    assert summary["ok"] > 50


def test_readiness_reports_written(tmp_path: Path) -> None:
    checks = v2_6_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)
    for ext in ("json", "md", "html"):
        assert (directory / f"v2.6-agent-trust-center-readiness.{ext}").is_file()


def test_readiness_markdown_no_secrets() -> None:
    md = v2_6_readiness_markdown(v2_6_readiness(_REPO))
    assert "Agent Trust Center" in md
    assert "password" not in md.lower()


def test_optional_checks_labeled() -> None:
    checks = v2_6_readiness(_REPO)
    optional = [c for c in checks if "(optional)" in c.name]
    assert optional
    assert all(c.status == "warn" for c in optional)
