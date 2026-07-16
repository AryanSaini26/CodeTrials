# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 8: v4.1 readiness for Continuous Assurance Contracts."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.contracts.common import find_forbidden_keys
from codetrials.release.v4_1 import (
    v4_1_readiness,
    v4_1_readiness_markdown,
    v4_1_readiness_summary,
    write_readiness_reports,
)

_REPO = Path(__file__).resolve().parents[1]


def test_readiness_has_no_failures() -> None:
    checks = v4_1_readiness(_REPO)
    failed = [(c.name, c.detail) for c in checks if c.status == "fail"]
    assert failed == [], f"readiness failures: {failed}"


def test_readiness_summary_and_markdown() -> None:
    checks = v4_1_readiness(_REPO)
    summary = v4_1_readiness_summary(checks)
    assert summary["fail"] == 0
    assert summary["ok"] > 0
    markdown = v4_1_readiness_markdown(checks)
    assert "v4.1 readiness" in markdown
    assert "Continuous Assurance" in markdown


def test_readiness_verifies_safety_and_benchmark() -> None:
    checks = v4_1_readiness(_REPO)
    by_name = {c.name: c for c in checks}
    assert by_name["contract: deterministic run and offline proof"].status == "ok"
    assert by_name["contract: benchmark suite"].status == "ok"
    assert by_name["contract: demo pack and privacy"].status == "ok"
    assert by_name["contract: public artifact guard"].status == "ok"
    assert by_name["contract: standalone verifier"].status == "ok"


def test_readiness_reports_source_free(tmp_path: Path) -> None:
    checks = v4_1_readiness(_REPO)
    directory = write_readiness_reports(tmp_path, checks)
    payload = json.loads((directory / "v4.1-assurance-contracts-readiness.json").read_text())
    assert payload["milestone"] == "v4.1"
    assert find_forbidden_keys(payload) == []
    assert (directory / "v4.1-assurance-contracts-readiness.md").is_file()
    assert (directory / "v4.1-assurance-contracts-readiness.html").is_file()


def test_readme_and_changelog_document_v4_1() -> None:
    readme = (_REPO / "README.md").read_text(encoding="utf-8")
    assert "Continuous Assurance" in readme
    assert "codetrials contract" in readme
    changelog = (_REPO / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "Continuous Assurance" in changelog
    assert "Assurance Contract" in changelog
