# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 19: v4.0 readiness for the Paid Pilot Appliance + Assessment."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.pilot_appliance.common import find_forbidden_keys
from codetrials.release.v4_0 import (
    v4_0_readiness,
    v4_0_readiness_markdown,
    v4_0_readiness_summary,
    write_readiness_reports,
)

_REPO = Path(__file__).resolve().parents[1]


def test_readiness_has_no_failures() -> None:
    checks = v4_0_readiness(_REPO)
    failed = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert failed == [], f"readiness failures: {failed}"


def test_readiness_summary_and_markdown() -> None:
    checks = v4_0_readiness(_REPO)
    summary = v4_0_readiness_summary(checks)
    assert summary["fail"] == 0
    assert summary["ok"] > 0
    markdown = v4_0_readiness_markdown(checks)
    assert "v4.0 readiness" in markdown
    assert "Paid Pilot Appliance" in markdown


def test_readiness_verifies_safety_and_benchmark() -> None:
    checks = v4_0_readiness(_REPO)
    by_name = {c.name: c for c in checks}
    assert by_name["pilot: no live lifecycle or connector"].status == "ok"
    assert by_name["pilot: benchmark suite"].status == "ok"
    assert by_name["pilot: demo pack and privacy"].status == "ok"
    assert by_name["pilot: public artifact guard"].status == "ok"


def test_readiness_reports_source_free(tmp_path: Path) -> None:
    checks = v4_0_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)
    payload = json.loads((directory / "v4.0-paid-pilot-readiness.json").read_text())
    assert payload["milestone"] == "v4.0"
    assert find_forbidden_keys(payload) == []
    assert (directory / "v4.0-paid-pilot-readiness.md").is_file()
    assert (directory / "v4.0-paid-pilot-readiness.html").is_file()


def test_readme_and_changelog_document_v4_0() -> None:
    readme = (_REPO / "README.md").read_text(encoding="utf-8")
    assert "Paid Pilot Appliance" in readme
    assert "codetrials assessment" in readme
    changelog = (_REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "Paid Pilot Appliance" in changelog
    assert "security assessment" in changelog.lower()
