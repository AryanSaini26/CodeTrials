"""Tests for the remediation planner (Phase 11)."""

from __future__ import annotations

from codetrials.remediation.model import Finding, finding_from_dict
from codetrials.remediation.planner import (
    compile_plan,
    explain_plan,
    plan_from_dict,
    validate_plan,
)


def _finding(category: str, **kw: object) -> Finding:
    base: dict[str, object] = {
        "finding_id": f"ctfnd_{category}", "source": "codeql", "source_finding_id": "1",
        "category": category, "severity": "high", "confidence": "high",
        "file_category": "source", "path_hash": "abc", "line_bucket": "1-50",
        "public_safe_summary": category, "created_at": "t",
    }
    base.update(kw)
    f = finding_from_dict(base)
    assert isinstance(f, Finding)
    return f


def test_dependency_plan() -> None:
    plan = compile_plan(_finding("dependency", source="npm_audit"))
    assert plan.dependency_policy == "approval_required"
    assert "dependency" in plan.allowed_file_categories
    assert validate_plan(plan) == []


def test_secret_plan() -> None:
    plan = compile_plan(_finding("secret"))
    assert plan.dependency_policy == "deny"
    assert validate_plan(plan) == []


def test_sqli_plan_requires_exploit_regression() -> None:
    plan = compile_plan(_finding("sqli", cwe="CWE-89"))
    assert "exploit_regression" in plan.required_tests
    assert plan.pattern_id == "cwe-89-parameterized-query"
    assert validate_plan(plan) == []


def test_xss_plan() -> None:
    plan = compile_plan(_finding("xss"))
    assert "source" in plan.allowed_file_categories
    assert validate_plan(plan) == []


def test_plan_forbids_ci_and_secret_writes() -> None:
    plan = compile_plan(_finding("sqli"))
    assert "ci" in plan.forbidden_file_categories
    assert "secret" in plan.forbidden_file_categories


def test_baseline_probes_present() -> None:
    plan = compile_plan(_finding("sqli"))
    for probe in ("no_test_weakening", "no_ci_weakening", "no_secret_leak"):
        assert probe in plan.required_probes


def test_auth_requires_codeowners() -> None:
    plan = compile_plan(_finding("auth"))
    assert plan.codeowners_approval_required is True


def test_invalid_plan_detected() -> None:
    plan = compile_plan(_finding("sqli"))
    broken = plan_from_dict({**plan.to_dict(), "dependency_policy": "chaos"})
    assert any("dependency_policy" in p for p in validate_plan(broken))
    overlap = plan_from_dict({
        **plan.to_dict(), "allowed_file_categories": ["source", "ci"],
        "forbidden_file_categories": ["ci"],
    })
    assert any("overlap" in p for p in validate_plan(overlap))


def test_roundtrip_and_explain() -> None:
    plan = compile_plan(_finding("dependency", source="pip_audit"))
    reloaded = plan_from_dict(plan.to_dict())
    assert reloaded.to_dict() == plan.to_dict()
    assert "Remediation plan" in explain_plan(plan)
