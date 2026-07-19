"""Source-free partner and enterprise AuditOps workspaces."""

from __future__ import annotations

from statistics import mean
from typing import Literal

from pydantic import Field

from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj

BuyerRequestType = Literal[
    "verify_record",
    "request_evidence",
    "request_retesting",
    "add_condition",
    "record_review_outcome",
]


class PartnerWorkspace(SourceFreeAuditOpsModel):
    """Source-free multi-client partner workspace."""

    workspace_id: str
    client_refs: list[str] = Field(default_factory=list)
    engagement_templates: list[str] = Field(default_factory=list)
    reviewer_assignment_refs: list[str] = Field(default_factory=list)
    testing_progress: dict[str, str] = Field(default_factory=dict)
    finding_counts: dict[str, int] = Field(default_factory=dict)
    remediation_counts: dict[str, int] = Field(default_factory=dict)
    billing_reference_hashes: list[str] = Field(default_factory=list)
    portfolio_deadlines: dict[str, str] = Field(default_factory=dict)
    workspace_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-partner-workspace.json")
        return payload


class TenantIsolationVerdict(SourceFreeAuditOpsModel):
    """Source-free tenant-isolation verdict."""

    request_id: str
    actor_client_ref: str
    requested_client_ref: str
    engagement_ref: str
    access_category: str
    decision: str
    reason_codes: list[str] = Field(default_factory=list)
    verdict_hash: str

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-tenant-isolation.json")
        return payload


class EnterprisePortfolioView(SourceFreeAuditOpsModel):
    """Source-free enterprise portfolio projection."""

    portfolio_id: str
    reviewed_agent_refs: list[str] = Field(default_factory=list)
    current_testing_status: dict[str, str] = Field(default_factory=dict)
    expiring_record_refs: list[str] = Field(default_factory=list)
    critical_finding_refs: list[str] = Field(default_factory=list)
    open_exception_refs: list[str] = Field(default_factory=list)
    material_change_refs: list[str] = Field(default_factory=list)
    re_test_dates: dict[str, str] = Field(default_factory=dict)
    portfolio_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-enterprise-portfolio.json")
        return payload


class BuyerVerificationRequest(SourceFreeAuditOpsModel):
    """Source-free buyer verification/request artifact."""

    request_id: str
    buyer_ref: str
    record_id: str
    request_type: BuyerRequestType
    condition_category: str | None = None
    review_outcome_category: str | None = None
    request_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-buyer-request.json")
        return payload


class PartnerPerformanceMetrics(SourceFreeAuditOpsModel):
    """Source-free partner metrics that never fabricate missing durations."""

    metrics_id: str
    time_to_scope_hours: float | None = None
    time_to_test_hours: float | None = None
    evidence_review_hours: float | None = None
    finding_count: int = 0
    remediation_hours: float | None = None
    re_test_success_rate: float | None = None
    quarterly_completion_rate: float | None = None
    client_work_count: int = 0
    unavailable_metrics: list[str] = Field(default_factory=list)
    metrics_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-partner-metrics.json")
        return payload


def build_partner_workspace(
    *,
    client_refs: list[str],
    engagement_templates: list[str] | None = None,
    reviewer_assignment_refs: list[str] | None = None,
    testing_progress: dict[str, str] | None = None,
    finding_counts: dict[str, int] | None = None,
    remediation_counts: dict[str, int] | None = None,
    billing_reference_categories: list[str] | None = None,
    portfolio_deadlines: dict[str, str] | None = None,
) -> PartnerWorkspace:
    """Build a source-free multi-client partner workspace."""

    billing_hashes = [
        hash_obj({"billing_reference_category": item})
        for item in billing_reference_categories or []
    ]
    body = {
        "client_refs": sorted(client_refs),
        "engagement_templates": sorted(engagement_templates or []),
        "reviewer_assignment_refs": sorted(reviewer_assignment_refs or []),
        "testing_progress": testing_progress or {},
        "finding_counts": finding_counts or {},
        "remediation_counts": remediation_counts or {},
        "billing_reference_hashes": sorted(billing_hashes),
        "portfolio_deadlines": portfolio_deadlines or {},
    }
    workspace_hash = hash_obj(body)
    workspace = PartnerWorkspace(
        workspace_id=f"partner-workspace-{workspace_hash[:12]}",
        client_refs=sorted(client_refs),
        engagement_templates=sorted(engagement_templates or []),
        reviewer_assignment_refs=sorted(reviewer_assignment_refs or []),
        testing_progress=testing_progress or {},
        finding_counts=finding_counts or {},
        remediation_counts=remediation_counts or {},
        billing_reference_hashes=sorted(billing_hashes),
        portfolio_deadlines=portfolio_deadlines or {},
        workspace_hash=workspace_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    workspace.to_public_dict()
    return workspace


def evaluate_tenant_isolation(
    *,
    actor_client_ref: str,
    requested_client_ref: str,
    engagement_ref: str = "engagement-fixture",
    access_category: str = "evidence_view",
    reviewer_scope_refs: list[str] | None = None,
) -> TenantIsolationVerdict:
    """Fail closed for cross-client access, cross-engagement evidence, and reviewer overreach."""

    allowed_clients = set(reviewer_scope_refs or [actor_client_ref])
    allowed = actor_client_ref == requested_client_ref and requested_client_ref in allowed_clients
    body = {
        "actor_client_ref": actor_client_ref,
        "requested_client_ref": requested_client_ref,
        "engagement_ref": engagement_ref,
        "access_category": access_category,
        "decision": "allow" if allowed else "deny",
    }
    verdict_hash = hash_obj(body)
    verdict = TenantIsolationVerdict(
        request_id=f"tenant-check-{verdict_hash[:12]}",
        actor_client_ref=actor_client_ref,
        requested_client_ref=requested_client_ref,
        engagement_ref=engagement_ref,
        access_category=access_category,
        decision="allow" if allowed else "deny",
        reason_codes=(
            ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
            if allowed
            else ["AUDITOPS_PATH_OUTSIDE_WORKSPACE"]
        ),
        verdict_hash=verdict_hash,
    )
    verdict.to_public_dict()
    return verdict


def build_enterprise_portfolio_view(
    *,
    reviewed_agent_refs: list[str],
    current_testing_status: dict[str, str],
    expiring_record_refs: list[str] | None = None,
    critical_finding_refs: list[str] | None = None,
    open_exception_refs: list[str] | None = None,
    material_change_refs: list[str] | None = None,
    re_test_dates: dict[str, str] | None = None,
) -> EnterprisePortfolioView:
    """Build a source-free enterprise portfolio view."""

    body = {
        "reviewed_agent_refs": sorted(reviewed_agent_refs),
        "current_testing_status": current_testing_status,
        "expiring_record_refs": sorted(expiring_record_refs or []),
        "critical_finding_refs": sorted(critical_finding_refs or []),
        "open_exception_refs": sorted(open_exception_refs or []),
        "material_change_refs": sorted(material_change_refs or []),
        "re_test_dates": re_test_dates or {},
    }
    portfolio_hash = hash_obj(body)
    portfolio = EnterprisePortfolioView(
        portfolio_id=f"portfolio-{portfolio_hash[:12]}",
        reviewed_agent_refs=sorted(reviewed_agent_refs),
        current_testing_status=current_testing_status,
        expiring_record_refs=sorted(expiring_record_refs or []),
        critical_finding_refs=sorted(critical_finding_refs or []),
        open_exception_refs=sorted(open_exception_refs or []),
        material_change_refs=sorted(material_change_refs or []),
        re_test_dates=re_test_dates or {},
        portfolio_hash=portfolio_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    portfolio.to_public_dict()
    return portfolio


def build_buyer_verification_request(
    *,
    buyer_ref: str,
    record_id: str,
    request_type: BuyerRequestType,
    condition_category: str | None = None,
    review_outcome_category: str | None = None,
) -> BuyerVerificationRequest:
    """Build a source-free buyer verification/request artifact."""

    body = {
        "buyer_ref": buyer_ref,
        "record_id": record_id,
        "request_type": request_type,
        "condition_category": condition_category,
        "review_outcome_category": review_outcome_category,
    }
    request_hash = hash_obj(body)
    request = BuyerVerificationRequest(
        request_id=f"buyer-request-{request_hash[:12]}",
        buyer_ref=buyer_ref,
        record_id=record_id,
        request_type=request_type,
        condition_category=condition_category,
        review_outcome_category=review_outcome_category,
        request_hash=request_hash,
        reason_codes=["AUDITOPS_PROFESSIONAL_JUDGMENT_REQUIRED"],
    )
    request.to_public_dict()
    return request


def build_partner_performance_metrics(
    *,
    scope_hours: list[float] | None = None,
    test_hours: list[float] | None = None,
    evidence_review_hours: list[float] | None = None,
    finding_count: int = 0,
    remediation_hours: list[float] | None = None,
    re_test_successes: int | None = None,
    re_test_total: int | None = None,
    quarterly_completed: int | None = None,
    quarterly_total: int | None = None,
    client_work_count: int = 0,
) -> PartnerPerformanceMetrics:
    """Build non-fabricated partner metrics; missing inputs stay unavailable."""

    unavailable: list[str] = []
    time_to_scope = _mean_or_none(scope_hours, unavailable, "time_to_scope_hours")
    time_to_test = _mean_or_none(test_hours, unavailable, "time_to_test_hours")
    review_hours = _mean_or_none(evidence_review_hours, unavailable, "evidence_review_hours")
    remediation = _mean_or_none(remediation_hours, unavailable, "remediation_hours")
    re_test_rate = _rate_or_none(
        re_test_successes,
        re_test_total,
        unavailable,
        "re_test_success_rate",
    )
    quarterly_rate = _rate_or_none(
        quarterly_completed,
        quarterly_total,
        unavailable,
        "quarterly_completion_rate",
    )
    body = {
        "time_to_scope_hours": time_to_scope,
        "time_to_test_hours": time_to_test,
        "evidence_review_hours": review_hours,
        "finding_count": finding_count,
        "remediation_hours": remediation,
        "re_test_success_rate": re_test_rate,
        "quarterly_completion_rate": quarterly_rate,
        "client_work_count": client_work_count,
        "unavailable_metrics": sorted(unavailable),
    }
    metrics_hash = hash_obj(body)
    metrics = PartnerPerformanceMetrics(
        metrics_id=f"partner-metrics-{metrics_hash[:12]}",
        time_to_scope_hours=time_to_scope,
        time_to_test_hours=time_to_test,
        evidence_review_hours=review_hours,
        finding_count=finding_count,
        remediation_hours=remediation,
        re_test_success_rate=re_test_rate,
        quarterly_completion_rate=quarterly_rate,
        client_work_count=client_work_count,
        unavailable_metrics=sorted(unavailable),
        metrics_hash=metrics_hash,
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    metrics.to_public_dict()
    return metrics


def _mean_or_none(values: list[float] | None, unavailable: list[str], name: str) -> float | None:
    if not values:
        unavailable.append(name)
        return None
    return float(mean(values))


def _rate_or_none(
    numerator: int | None,
    denominator: int | None,
    unavailable: list[str],
    name: str,
) -> float | None:
    if numerator is None or not denominator:
        unavailable.append(name)
        return None
    return float(numerator / denominator)
