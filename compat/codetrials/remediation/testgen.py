"""Regression and security test generator.

Plans and generates the tests required to verify a fix, driven by the repair pattern. Tests
are minimal, focused, and safe (no harmful payloads). Generated test files are local
artifacts; applying them requires confirmation outside demo mode.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from codetrials.remediation.model import Finding
from codetrials.remediation.patterns import match_pattern
from codetrials.remediation.verify_code import generate_regression_test


@dataclass(frozen=True, slots=True)
class TestPlan:
    finding_id: str
    category: str
    required_tests: tuple[str, ...]
    generated_available: bool
    pattern_id: str | None

    def to_dict(self) -> dict[str, object]:
        return {
            "finding_id": self.finding_id,
            "category": self.category,
            "required_tests": list(self.required_tests),
            "generated_available": self.generated_available,
            "pattern_id": self.pattern_id,
        }


def plan_tests(finding: Finding) -> TestPlan:
    pattern = match_pattern(finding)
    if finding.category == "dependency":
        required = ("dependency_compatibility", "existing_tests")
        available = False
    elif finding.category == "secret":
        required = ("secret_scan_regression", "existing_tests")
        available = False
    else:
        required = ("exploit_regression", "existing_tests")
        available = generate_regression_test(finding) is not None
    return TestPlan(
        finding_id=finding.finding_id, category=finding.category,
        required_tests=required, generated_available=available,
        pattern_id=pattern.id if pattern else None,
    )


def _test_filename(finding: Finding) -> str:
    return f"test_remediation_{finding.category}_{finding.finding_id[-8:]}.py"


def generate_test_patch(finding: Finding) -> str | None:
    body = generate_regression_test(finding)
    if body is None:
        return None
    header = (
        f"# CodeTrials remediation regression test for {finding.finding_id}\n"
        f"# category: {finding.category} (local artifact; no harmful payloads)\n\n"
    )
    return header + body


@dataclass(frozen=True, slots=True)
class ApplyResult:
    applied: bool
    target: str
    dry_run: bool

    def to_dict(self) -> dict[str, object]:
        return {"applied": self.applied, "target": self.target, "dry_run": self.dry_run}


def apply_test(repo_root: Path, finding: Finding, *, confirm: bool) -> ApplyResult:
    patch = generate_test_patch(finding)
    target = f"tests/{_test_filename(finding)}"
    if patch is None:
        return ApplyResult(False, target, not confirm)
    if not confirm:
        return ApplyResult(False, target, True)
    path = repo_root / target
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(patch, encoding="utf-8")
    return ApplyResult(True, target, False)


@dataclass(frozen=True, slots=True)
class TestRunResult:
    finding_id: str
    status: str  # planned | generated | unsupported
    detail: str

    def to_dict(self) -> dict[str, object]:
        return {"finding_id": self.finding_id, "status": self.status, "detail": self.detail}


def run_tests(finding: Finding) -> TestRunResult:
    """Report the test status. Actual execution happens inside the kernel workflows."""
    plan = plan_tests(finding)
    if plan.generated_available:
        return TestRunResult(finding.finding_id, "generated",
                             "regression test available; run inside the kernel")
    if finding.category in ("dependency", "secret"):
        return TestRunResult(finding.finding_id, "planned",
                             f"{finding.category} tests are planned (run in workflow)")
    return TestRunResult(finding.finding_id, "unsupported",
                         "no generated test for this category")
