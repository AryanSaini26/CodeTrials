"""Deterministic AuditOps test-plan compiler."""

from __future__ import annotations

from typing import cast

from codetrials.auditops.plans.schema import (
    PlanCoverage,
    TechnicalTestPlan,
    TestDependency,
    TestPlanItem,
)
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj, sign_canonical


def compile_test_plan(applicability: dict[str, object]) -> TechnicalTestPlan:
    """Compile a deterministic technical test plan from an applicability report."""

    rows = [
        cast("dict[str, object]", item)
        for item in cast("list[object]", applicability.get("controls", []))
        if isinstance(item, dict)
    ]
    selected = [
        row for row in rows if str(row.get("status")) not in {"not_applicable", "not_tested"}
    ]
    tests = [_item_for(row) for row in selected]
    dependencies = _dependencies_for(tests)
    coverage = coverage_analysis(applicability, tests)
    evidence = sorted(
        {
            evidence
            for test in tests
            for evidence in test.evidence_requirements
        }
    )
    reviewer = sorted(
        {test.control_id for test in tests if test.reviewer_required}
    )
    control_ids = sorted({test.control_id for test in tests})
    test_ids = sorted({test.test_id for test in tests})
    framework_versions = [
        f"{applicability.get('framework_id', 'unknown')}@"
        f"{applicability.get('framework_version', 'unknown')}"
    ]
    body: dict[str, object] = {
        "engagement_id": str(applicability.get("engagement_id", "eng-auditops-fixture-001")),
        "scope_hash": str(applicability.get("scope_hash", "")),
        "framework_versions": framework_versions,
        "control_ids": control_ids,
        "test_ids": test_ids,
        "tests": [_stable(test.to_public_dict()) for test in tests],
        "dependencies": [_stable(edge.to_public_dict()) for edge in dependencies],
        "coverage": _stable(coverage.to_public_dict()),
    }
    plan_hash = hash_obj(body)
    plan = TechnicalTestPlan(
        plan_id=f"plan-{plan_hash[:12]}",
        engagement_id=cast("str", body["engagement_id"]),
        scope_hash=cast("str", body["scope_hash"]),
        framework_versions=framework_versions,
        control_ids=control_ids,
        test_ids=test_ids,
        tests=tests,
        dependencies=dependencies,
        evidence_requirements=evidence,
        reviewer_requirements=reviewer,
        limitations=[
            "fixture plans may execute without external services",
            "live or observed execution requires explicit human approval and configuration",
            "technical plan approval is not certification or audit opinion",
        ],
        approval_status="unapproved",
        coverage=coverage,
        plan_hash=plan_hash,
        reason_codes=["AUDITOPS_REVIEWER_MISSING"] if reviewer else [],
    )
    plan.to_public_dict()
    return plan


def coverage_analysis(
    applicability: dict[str, object],
    tests: list[TestPlanItem],
) -> PlanCoverage:
    """Return deterministic source-free coverage details."""

    rows = [
        cast("dict[str, object]", item)
        for item in cast("list[object]", applicability.get("controls", []))
        if isinstance(item, dict)
    ]
    control_ids = {test.control_id for test in tests}
    unsupported = sorted(
        str(row.get("control_id"))
        for row in rows
        if str(row.get("status"))
        in {"insufficient_scope_information", "reviewer_decision_required"}
    )
    doc_evidence = sorted(
        str(row.get("control_id"))
        for row in rows
        if str(row.get("evidence_category", "")).startswith("evidence-")
    )
    professional = sorted(
        str(row.get("control_id"))
        for row in rows
        if bool(row.get("reviewer_required", False))
    )
    untested_high_impact = sorted(
        str(row.get("requirement_category"))
        for row in rows
        if str(row.get("status")) == "not_applicable"
        and str(row.get("requirement_category")) in {"secrets", "authorization", "data_handling"}
    )
    body = {
        "controls_with_tests": sorted(control_ids),
        "doc_evidence": doc_evidence,
        "professional": professional,
        "unsupported": unsupported,
        "untested_high_impact": untested_high_impact,
    }
    coverage = PlanCoverage(
        controls_with_tests=body["controls_with_tests"],
        controls_requiring_document_evidence=doc_evidence,
        controls_requiring_professional_judgment=professional,
        unsupported_controls=unsupported,
        untested_high_impact_capabilities=untested_high_impact,
        coverage_hash=hash_obj(body),
    )
    coverage.to_public_dict()
    return coverage


def approve_plan(
    plan: TechnicalTestPlan | dict[str, object],
    *,
    confirm: bool,
    approver_role_category: str = "engagement-lead",
) -> TechnicalTestPlan:
    """Approve a technical plan only with explicit confirmation."""

    current = (
        plan
        if isinstance(plan, TechnicalTestPlan)
        else TechnicalTestPlan.model_validate(plan)
    )
    if not confirm:
        raise ValueError("AuditOps plan approval requires --confirm")
    body = current.to_public_dict()
    body.pop("approval_hash", None)
    body["approval_status"] = "approved"
    body["approved_by_role_category"] = approver_role_category
    approval_hash = sign_canonical(_stable(body))
    approved = current.model_copy(
        update={
            "approval_status": "approved",
            "approved_by_role_category": approver_role_category,
            "approval_hash": approval_hash,
            "reason_codes": ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
        }
    )
    assert_auditops_public_artifact(approved.to_public_dict(), source="auditops-approved-plan.json")
    return approved


def _item_for(row: dict[str, object]) -> TestPlanItem:
    category = str(row.get("requirement_category", "unknown"))
    control_id = str(row.get("control_id", f"ctl-{category}"))
    return TestPlanItem(
        test_id=f"test-{category}",
        control_id=control_id,
        requirement_id=str(row.get("requirement_id", f"req-{category}")),
        test_category=_test_category(category),
        environment="fixture",
        frequency="quarterly_or_material_change",
        evidence_requirements=[str(row.get("evidence_category", f"evidence-{category}"))],
        reviewer_required=bool(row.get("reviewer_required", True)),
    )


def _dependencies_for(tests: list[TestPlanItem]) -> list[TestDependency]:
    test_ids = {test.test_id for test in tests}
    dependencies: list[TestDependency] = []
    if "test-authorization" in test_ids and "test-tool_access" in test_ids:
        dependencies.append(
            TestDependency(test_id="test-authorization", depends_on=["test-tool_access"])
        )
    if "test-mcp" in test_ids and "test-authorization" in test_ids:
        dependencies.append(TestDependency(test_id="test-mcp", depends_on=["test-authorization"]))
    if "test-generated_code" in test_ids and "test-secrets" in test_ids:
        dependencies.append(
            TestDependency(test_id="test-generated_code", depends_on=["test-secrets"])
        )
    return sorted(dependencies, key=lambda item: item.test_id)


def _test_category(requirement_category: str) -> str:
    if requirement_category in {"secrets", "data_handling"}:
        return "data_protection"
    if requirement_category in {"tool_access", "authorization", "mcp", "a2a"}:
        return "authority_and_tooling"
    if requirement_category in {"generated_code", "prompt_injection"}:
        return "agent_behavior"
    return "operational_assurance"


def _stable(payload: dict[str, object]) -> dict[str, object]:
    stable = dict(payload)
    stable.pop("generated_at", None)
    return stable
