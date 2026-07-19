"""AuditOps technical test-plan data contracts."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact

ApprovalStatus = Literal["unapproved", "approved", "rejected"]


class TestDependency(SourceFreeAuditOpsModel):
    """Source-free test dependency edge."""

    test_id: str
    depends_on: list[str] = Field(default_factory=list)
    dependency_category: str = "shared_fixture"
    blocking: bool = True

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-test-dependency.json")
        return payload


class TestPlanItem(SourceFreeAuditOpsModel):
    """One selected test procedure in a technical test plan."""

    test_id: str
    control_id: str
    requirement_id: str
    test_category: str
    environment: str
    frequency: str
    evidence_requirements: list[str] = Field(default_factory=list)
    reviewer_required: bool = True
    limitation: str = "technical testing only; reviewer judgment may still be required"

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-test-plan-item.json")
        return payload


def _empty_test_items() -> list[TestPlanItem]:
    return []


def _empty_test_dependencies() -> list[TestDependency]:
    return []


class PlanCoverage(SourceFreeAuditOpsModel):
    """Source-free plan coverage projection."""

    controls_with_tests: list[str] = Field(default_factory=list)
    controls_requiring_document_evidence: list[str] = Field(default_factory=list)
    controls_requiring_professional_judgment: list[str] = Field(default_factory=list)
    unsupported_controls: list[str] = Field(default_factory=list)
    untested_high_impact_capabilities: list[str] = Field(default_factory=list)
    coverage_hash: str

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-plan-coverage.json")
        return payload


class TechnicalTestPlan(SourceFreeAuditOpsModel):
    """Deterministic AuditOps technical test plan."""

    plan_id: str
    engagement_id: str
    scope_hash: str
    framework_versions: list[str] = Field(default_factory=list)
    control_ids: list[str] = Field(default_factory=list)
    test_ids: list[str] = Field(default_factory=list)
    tests: list[TestPlanItem] = Field(default_factory=_empty_test_items)
    dependencies: list[TestDependency] = Field(default_factory=_empty_test_dependencies)
    environment: str = "fixture"
    frequency: str = "quarterly_or_material_change"
    evidence_requirements: list[str] = Field(default_factory=list)
    reviewer_requirements: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    approval_status: ApprovalStatus = "unapproved"
    approved_by_role_category: str | None = None
    approval_hash: str | None = None
    coverage: PlanCoverage
    plan_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-test-plan.json")
        return payload
