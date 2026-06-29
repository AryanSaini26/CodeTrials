"""Tests for the code vulnerability verifier (Phase 9)."""

from __future__ import annotations

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.verify_code import (
    SUPPORTED_CLASSES,
    generate_regression_test,
    is_supported,
    verify_code_finding,
)


def _code(category: str) -> Finding:
    f = finding_from_dict({
        "finding_id": f"ctfnd_{category}", "source": "codeql", "source_finding_id": "1",
        "category": category, "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": category, "created_at": "t",
    })
    assert isinstance(f, Finding)
    return f


def test_sqli_test_generated() -> None:
    test = generate_regression_test(_code("sqli"))
    assert test is not None and "parameter" in test


def test_xss_test_generated() -> None:
    test = generate_regression_test(_code("xss"))
    assert test is not None and "escape" in test.lower()


def test_path_traversal_test_generated() -> None:
    test = generate_regression_test(_code("path_traversal"))
    assert test is not None and "traversal" in test.lower()


def test_command_injection_uses_safe_mock() -> None:
    test = generate_regression_test(_code("command_injection"))
    assert test is not None and "no shell interpolation" in test


def test_ssrf_uses_mocked_network() -> None:
    proof = verify_code_finding(_code("ssrf"), generate_regression_test=True)
    assert proof.method == "mocked_network"
    test = generate_regression_test(_code("ssrf"))
    assert test is not None and "mock_network" in test


def test_verify_generates_proof_with_before_fail() -> None:
    proof = verify_code_finding(_code("sqli"), generate_regression_test=True)
    assert proof.verification_status == "verified_exploitable"
    assert proof.before_result == "fail"
    assert proof.test_artifact_hash


def test_unsupported_class_graceful() -> None:
    assert not is_supported("dependency")
    proof = verify_code_finding(_code("dependency"))
    assert proof.verification_status == "unsupported"


def test_all_supported_classes_have_templates() -> None:
    for category in SUPPORTED_CLASSES:
        assert generate_regression_test(_code(category)) is not None


def test_proof_excludes_test_payload() -> None:
    proof = verify_code_finding(_code("sqli"), generate_regression_test=True)
    # The public proof must not embed the raw test source, only its hash.
    assert "OR '1'='1" not in str(proof.to_dict())
