"""Tests for the regression/security test generator (Phase 12)."""

from __future__ import annotations

from pathlib import Path

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.testgen import (
    apply_test,
    generate_test_patch,
    plan_tests,
    run_tests,
)


def _finding(category: str, source: str = "codeql") -> Finding:
    f = finding_from_dict({
        "finding_id": f"ctfnd_{category}aa", "source": source, "source_finding_id": "1",
        "category": category, "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": category, "created_at": "t",
    })
    assert isinstance(f, Finding)
    return f


def test_sqli_test_generated() -> None:
    plan = plan_tests(_finding("sqli"))
    assert plan.generated_available
    assert "exploit_regression" in plan.required_tests
    patch = generate_test_patch(_finding("sqli"))
    assert patch is not None and "CodeTrials remediation" in patch


def test_xss_and_path_generated() -> None:
    assert generate_test_patch(_finding("xss")) is not None
    assert generate_test_patch(_finding("path_traversal")) is not None


def test_dependency_compat_planned() -> None:
    plan = plan_tests(_finding("dependency", source="npm_audit"))
    assert "dependency_compatibility" in plan.required_tests
    assert not plan.generated_available


def test_secret_scan_regression_planned() -> None:
    plan = plan_tests(_finding("secret", source="secret_scan"))
    assert "secret_scan_regression" in plan.required_tests


def test_apply_dry_run_then_confirm(tmp_path: Path) -> None:
    finding = _finding("sqli")
    dry = apply_test(tmp_path, finding, confirm=False)
    assert dry.dry_run and not dry.applied
    assert not (tmp_path / dry.target).exists()
    applied = apply_test(tmp_path, finding, confirm=True)
    assert applied.applied
    assert (tmp_path / applied.target).is_file()


def test_run_reports_status() -> None:
    assert run_tests(_finding("sqli")).status == "generated"
    assert run_tests(_finding("dependency", source="osv")).status == "planned"
    assert run_tests(_finding("ci")).status == "unsupported"


def test_generated_patch_has_no_public_payload_marker() -> None:
    # The test patch is a local artifact and is labeled as such.
    patch = generate_test_patch(_finding("sqli"))
    assert patch is not None
    assert "local artifact" in patch
