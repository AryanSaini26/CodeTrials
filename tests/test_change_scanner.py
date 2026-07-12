# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportIndexIssue=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportOperatorIssue=false, reportAttributeAccessIssue=false, reportGeneralTypeIssues=false
"""Batch 4: external scanner evidence bridge."""

from __future__ import annotations

import json
from pathlib import Path

from codetrials.change.common import find_forbidden_keys
from codetrials.change.scanner import (
    explain_evidence,
    ingest_fixture,
    validate_evidence,
)

_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "change" / "scanner-evidence.json"


def test_ingests_multiple_scanners_source_free() -> None:
    evidence = ingest_fixture(json.loads(_FIX.read_text(encoding="utf-8")))
    assert evidence["scanner_count"] == 5
    assert evidence["overall_status_bucket"] == "warning"
    assert validate_evidence(evidence)["valid"] is True
    assert find_forbidden_keys(evidence) == []
    categories = {s["scanner_category"] for s in evidence["scanners"]}
    assert {"snyk", "sonarqube", "semgrep", "github_code_scanning", "dependabot"} <= categories


def test_raw_findings_are_dropped() -> None:
    evidence = ingest_fixture([
        {"scanner": "snyk", "status": "failed", "finding": "SQLi in /src/db.py",
         "url": "https://example.com/x", "repo_name": "acme/app"},
    ])
    assert find_forbidden_keys(evidence) == []
    blob = json.dumps(evidence)
    for leak in ("SQLi", "/src/db.py", "acme/app", "example.com"):
        assert leak not in blob


def test_missing_scanner_evidence_is_honest() -> None:
    evidence = ingest_fixture({"scanners": []})
    assert evidence["missing"] is True
    assert evidence["state"] == "change_scanner_evidence_missing"
    assert evidence["reason_code"] == "CHANGE_SCANNER_EVIDENCE_MISSING"


def test_critical_scanner_status() -> None:
    evidence = ingest_fixture([
        {"scanner": "codeql", "status": "failed", "issue_count": 12,
         "highest_severity": "critical"},
    ])
    assert evidence["overall_status_bucket"] == "failed"
    assert evidence["highest_severity_bucket"] == "critical"
    assert evidence["scanners"][0]["issue_count_bucket"] == "many"


def test_malformed_and_privacy_validation() -> None:
    assert validate_evidence("garbage")["valid"] is False
    tampered = {"scanners": [], "repo_name": "acme/app"}
    result = validate_evidence(tampered)
    assert result["valid"] is False
    assert result["reason_code"] == "CHANGE_PRIVACY_VIOLATION"


def test_explain() -> None:
    evidence = ingest_fixture(json.loads(_FIX.read_text(encoding="utf-8")))
    assert "does not run scanners" in explain_evidence({"missing": True})
    assert "snyk" in explain_evidence(evidence)
