# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 27: v2.3 readiness."""

from __future__ import annotations

from pathlib import Path

from codetrials.release.v2_3 import (
    v2_3_readiness,
    v2_3_readiness_markdown,
    v2_3_readiness_summary,
    write_readiness_reports,
)

_REPO = Path(__file__).resolve().parents[1]


def test_readiness_runs_and_passes_required() -> None:
    checks = v2_3_readiness(_REPO)
    summary = v2_3_readiness_summary(checks)
    assert summary["fail"] == 0, [c.name for c in checks if c.status == "fail"]
    assert summary["ok"] > 40


def test_readiness_reports_written(tmp_path: Path) -> None:
    checks = v2_3_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)
    for ext in ("json", "md", "html"):
        assert (directory / f"v2.3-enterprise-gateway-readiness.{ext}").is_file()


def test_readiness_markdown_has_no_secrets() -> None:
    md = v2_3_readiness_markdown(v2_3_readiness(_REPO))
    assert "Enterprise Agent Security Gateway" in md
    assert "password" not in md.lower()


def test_optional_checks_labeled() -> None:
    checks = v2_3_readiness(_REPO)
    optional = [c for c in checks if "(optional)" in c.name]
    assert optional
    assert all(c.status == "warn" for c in optional)
