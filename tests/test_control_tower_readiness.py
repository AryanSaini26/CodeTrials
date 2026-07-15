# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 18: v3.8 readiness for the Control Tower."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.control_tower.common import find_forbidden_keys
from codetrials.release.v3_8 import (
    v3_8_readiness,
    v3_8_readiness_markdown,
    v3_8_readiness_summary,
    write_readiness_reports,
)

_REPO = Path(__file__).resolve().parents[1]


def test_readiness_has_no_failures() -> None:
    checks = v3_8_readiness(_REPO)
    failed = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert failed == [], f"readiness failures: {failed}"


def test_readiness_summary_and_markdown() -> None:
    checks = v3_8_readiness(_REPO)
    summary = v3_8_readiness_summary(checks)
    assert summary["fail"] == 0
    assert summary["ok"] > 0
    markdown = v3_8_readiness_markdown(checks)
    assert "v3.8 readiness" in markdown
    assert "Control Tower" in markdown


def test_readiness_verifies_safety_and_benchmark() -> None:
    checks = v3_8_readiness(_REPO)
    by_name = {c.name: c for c in checks}
    assert by_name["control-tower: no live export or remediation"].status == "ok"
    assert by_name["control-tower: benchmark suite"].status == "ok"
    assert by_name["control-tower: demo pack and privacy"].status == "ok"
    assert by_name["control-tower: public artifact guard"].status == "ok"


def test_readiness_reports_source_free(tmp_path: Path) -> None:
    checks = v3_8_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)
    payload = json.loads((directory / "v3.8-control-tower-readiness.json").read_text())
    assert payload["milestone"] == "v3.8"
    assert find_forbidden_keys(payload) == []
    assert (directory / "v3.8-control-tower-readiness.md").is_file()
    assert (directory / "v3.8-control-tower-readiness.html").is_file()


def test_readme_and_changelog_document_v3_8() -> None:
    readme = (_REPO / "README.md").read_text(encoding="utf-8")
    assert "Continuous Agentic Exposure Management" in readme
    assert "codetrials control-tower" in readme
    changelog = (_REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "Continuous Agentic Exposure Management" in changelog
    assert "risk drift" in changelog
