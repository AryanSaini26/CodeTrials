"""Tests for the CWE repair-pattern library (Phase 10)."""

from __future__ import annotations

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.patterns import (
    REPAIR_PATTERNS,
    explain_pattern,
    get_pattern,
    list_patterns,
    match_pattern,
    validate_patterns,
)


def _finding(category: str, cwe: str | None = None) -> Finding:
    f = finding_from_dict({
        "finding_id": "ctfnd_x", "source": "codeql", "source_finding_id": "1",
        "category": category, "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": category, "created_at": "t", "cwe": cwe,
    })
    assert isinstance(f, Finding)
    return f


def test_registry_validates() -> None:
    assert validate_patterns() == []
    assert len(list_patterns()) >= 10


def test_initial_patterns_present() -> None:
    ids = {p.id for p in REPAIR_PATTERNS}
    expected = {
        "cwe-89-parameterized-query", "cwe-79-output-encoding",
        "cwe-22-path-canonicalization", "cwe-78-safe-subprocess",
        "cwe-918-ssrf-allowlist", "cwe-798-remove-hardcoded-credential",
        "dependency-cve-upgrade", "secret-removal", "cwe-502-safe-deserialization",
        "cwe-862-authorization-check",
    }
    assert expected <= ids


def test_match_by_cwe_then_category() -> None:
    assert match_pattern(_finding("sqli", "CWE-89")).id == "cwe-89-parameterized-query"  # type: ignore[union-attr]
    assert match_pattern(_finding("xss")).id == "cwe-79-output-encoding"  # type: ignore[union-attr]
    assert match_pattern(_finding("dependency")).id == "dependency-cve-upgrade"  # type: ignore[union-attr]


def test_no_match_for_unknown() -> None:
    assert match_pattern(_finding("ci")) is None


def test_patterns_forbid_weakening() -> None:
    for pattern in REPAIR_PATTERNS:
        assert "test_weakening" in pattern.forbidden_changes
        assert "ci_weakening" in pattern.forbidden_changes
        assert "scanner_suppression" in pattern.forbidden_changes


def test_explain_and_show() -> None:
    pattern = get_pattern("cwe-89-parameterized-query")
    assert pattern is not None
    text = explain_pattern(pattern)
    assert "parameterized" in text.lower()
    assert "Guidance" in text
