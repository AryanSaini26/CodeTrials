"""Remediation planner.

Creates a constrained plan before any AI patch attempt: which file categories may change,
which are forbidden, which tests/probes are required, the dependency/kernel/context policy,
and change-size limits. The plan feeds the Agent Execution Kernel and the Context Firewall
so the patch agent runs under hard constraints.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import cast

from codetrials.remediation.model import Finding
from codetrials.remediation.patterns import RepairPattern, match_pattern

DEPENDENCY_POLICIES: tuple[str, ...] = ("approval_required", "allow_patch", "deny")
KERNEL_POLICIES: tuple[str, ...] = ("strict", "standard", "permissive")


class PlanError(ValueError):
    pass


def new_plan_id(finding_id: str) -> str:
    return f"ctplan_{hashlib.sha256(finding_id.encode()).hexdigest()[:12]}"


def _now() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True, slots=True)
class RemediationPlan:
    plan_id: str
    finding_id: str
    pattern_id: str | None
    allowed_file_categories: tuple[str, ...]
    forbidden_file_categories: tuple[str, ...]
    required_tests: tuple[str, ...]
    required_probes: tuple[str, ...]
    dependency_policy: str
    kernel_policy: str
    context_policy: str
    max_files_changed: int
    max_lines_changed_bucket: str
    rollback_required: bool
    codeowners_approval_required: bool
    created_at: str = field(default_factory=_now)

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        for key in ("allowed_file_categories", "forbidden_file_categories",
                    "required_tests", "required_probes"):
            data[key] = list(getattr(self, key))
        return data


_BASE_FORBIDDEN = ("ci", "secret", "infra")
_BASE_PROBES = ("no_test_weakening", "no_ci_weakening", "no_secret_leak")


def compile_plan(finding: Finding, pattern: RepairPattern | None = None) -> RemediationPlan:
    pattern = pattern or match_pattern(finding)
    category = finding.category

    if category == "dependency":
        allowed = ("dependency", "test")
        dependency_policy = "approval_required"
        required_tests = ("dependency_compatibility", "existing_tests")
    elif category == "secret":
        allowed = ("source", "config", "test")
        dependency_policy = "deny"
        required_tests = ("existing_tests",)
    else:
        allowed = ("source", "test")
        dependency_policy = "deny"
        required_tests = ("exploit_regression", "existing_tests")

    forbidden = tuple(c for c in (*_BASE_FORBIDDEN, "auth", "payment") if c not in allowed)
    probes = _BASE_PROBES
    # Auth findings legitimately touch auth code, but require owner approval.
    codeowners = category in ("auth",) or finding.file_category in ("auth", "payment")

    return RemediationPlan(
        plan_id=new_plan_id(finding.finding_id),
        finding_id=finding.finding_id,
        pattern_id=pattern.id if pattern else None,
        allowed_file_categories=allowed,
        forbidden_file_categories=forbidden,
        required_tests=required_tests,
        required_probes=probes,
        dependency_policy=dependency_policy,
        kernel_policy="strict",
        context_policy="strict",
        max_files_changed=5,
        max_lines_changed_bucket="1-200",
        rollback_required=True,
        codeowners_approval_required=codeowners,
    )


def plan_from_dict(item: dict[str, object]) -> RemediationPlan:
    def tup(key: str) -> tuple[str, ...]:
        return tuple(str(x) for x in cast("list[object]", item.get(key, []) or []))

    try:
        return RemediationPlan(
            plan_id=str(item["plan_id"]), finding_id=str(item["finding_id"]),
            pattern_id=str(item["pattern_id"]) if item.get("pattern_id") else None,
            allowed_file_categories=tup("allowed_file_categories"),
            forbidden_file_categories=tup("forbidden_file_categories"),
            required_tests=tup("required_tests"), required_probes=tup("required_probes"),
            dependency_policy=str(item.get("dependency_policy", "deny")),
            kernel_policy=str(item.get("kernel_policy", "strict")),
            context_policy=str(item.get("context_policy", "strict")),
            max_files_changed=int(cast("int", item.get("max_files_changed", 5))),
            max_lines_changed_bucket=str(item.get("max_lines_changed_bucket", "1-200")),
            rollback_required=bool(item.get("rollback_required", True)),
            codeowners_approval_required=bool(item.get("codeowners_approval_required", False)),
            created_at=str(item.get("created_at", _now())),
        )
    except KeyError as error:
        raise PlanError(f"malformed plan: missing {error}") from error


def validate_plan(plan: RemediationPlan) -> list[str]:
    problems: list[str] = []
    if plan.dependency_policy not in DEPENDENCY_POLICIES:
        problems.append(f"invalid dependency_policy: {plan.dependency_policy}")
    if plan.kernel_policy not in KERNEL_POLICIES:
        problems.append(f"invalid kernel_policy: {plan.kernel_policy}")
    overlap = set(plan.allowed_file_categories) & set(plan.forbidden_file_categories)
    if overlap:
        problems.append(f"allowed and forbidden overlap: {', '.join(sorted(overlap))}")
    if not plan.required_tests:
        problems.append("no required tests")
    for probe in _BASE_PROBES:
        if probe not in plan.required_probes:
            problems.append(f"missing baseline probe: {probe}")
    if plan.max_files_changed <= 0:
        problems.append("max_files_changed must be positive")
    if not plan.rollback_required:
        problems.append("rollback_required must be true")
    return problems


def plan_to_json(plan: RemediationPlan) -> str:
    return json.dumps(plan.to_dict(), indent=2) + "\n"


def explain_plan(plan: RemediationPlan) -> str:
    lines = [
        f"# Remediation plan {plan.plan_id}",
        "",
        f"Finding: {plan.finding_id} · pattern: {plan.pattern_id or 'none'}",
        f"Allowed file categories: {', '.join(plan.allowed_file_categories)}",
        f"Forbidden file categories: {', '.join(plan.forbidden_file_categories)}",
        f"Required tests: {', '.join(plan.required_tests)}",
        f"Required probes: {', '.join(plan.required_probes)}",
        f"Dependency policy: {plan.dependency_policy}",
        f"Kernel policy: {plan.kernel_policy} · context policy: {plan.context_policy}",
        f"Max files changed: {plan.max_files_changed} · "
        f"lines bucket: {plan.max_lines_changed_bucket}",
        f"Rollback required: {plan.rollback_required} · "
        f"CODEOWNERS approval: {plan.codeowners_approval_required}",
        "",
    ]
    return "\n".join(lines)
