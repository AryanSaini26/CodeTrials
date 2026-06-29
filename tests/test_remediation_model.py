"""Tests for the normalized finding model (Phase 3)."""

from __future__ import annotations

import pytest

from codetrials.remediation.model import (
    CATEGORIES,
    Finding,
    FindingModelError,
    content_hash,
    finding_from_dict,
    line_bucket,
    new_finding_id,
)


def _finding(category: str = "sqli", **kw: object) -> Finding:
    base: dict[str, object] = {
        "finding_id": "ctfnd_x",
        "source": "codeql",
        "source_finding_id": "rule-1",
        "category": category,
        "severity": "high",
        "confidence": "high",
        "file_category": "source",
        "path_hash": content_hash("/secret/app/db.py"),
        "line_bucket": "1-50",
        "public_safe_summary": "SQL injection in a query builder",
        "created_at": "2026-06-29T00:00:00Z",
    }
    base.update(kw)
    return finding_from_dict(base)


def test_valid_finding_validates() -> None:
    _finding().validate()


def test_invalid_fields_rejected() -> None:
    for bad in ("source", "category", "severity", "confidence", "file_category"):
        with pytest.raises(FindingModelError):
            _finding(**{bad: "nonsense"}).validate()


def test_public_dict_excludes_raw_paths_and_source() -> None:
    finding = _finding(raw_private_ref="/secret/app/db.py:42")
    public = finding.to_public_dict()
    blob = str(public)
    assert "/secret/app" not in blob
    assert "raw_private_ref" not in public
    assert public["path_hash"]


def test_optional_cwe_cve_package() -> None:
    finding = _finding(
        category="dependency", cwe="CWE-1035", cve="CVE-2021-23337",
        package="lodash", affected_version="<4.17.21", fixed_version="4.17.21",
    )
    finding.validate()
    public = finding.to_public_dict()
    assert public["cwe"] == "CWE-1035"
    assert public["package"] == "lodash"


def test_all_categories_validate() -> None:
    for category in CATEGORIES:
        _finding(category=category).validate()


def test_line_bucket() -> None:
    assert line_bucket(None) == "unknown"
    assert line_bucket(10) == "1-50"
    assert line_bucket(100) == "51-200"
    assert line_bucket(500) == "201-1000"
    assert line_bucket(5000) == ">1000"


def test_new_finding_id_stable() -> None:
    assert new_finding_id("seed").startswith("ctfnd_")
    assert new_finding_id("seed") == new_finding_id("seed")
