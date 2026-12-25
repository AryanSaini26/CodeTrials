"""Partner workspace primitives for v4.7 underwriting."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from codetrials.underwriting.models import SourceFreeUnderwritingModel
from codetrials.underwriting.privacy import assert_underwriting_public_artifact

PartnerRole = Literal[
    "submission_analyst",
    "technical_reviewer",
    "underwriter",
    "portfolio_analyst",
    "claims_reviewer",
    "broker",
    "reinsurer_observer",
    "engagement_administrator",
]

WorkflowAssignmentKind = Literal[
    "submission_assignment",
    "evidence_review",
    "technical_referral",
    "condition_review",
    "portfolio_review",
    "renewal_review",
    "claims_evidence_request",
]

PartnerAccessStatus = Literal["allowed", "denied"]

PartnerMetricName = Literal[
    "time_to_evidence_completeness",
    "time_to_referral",
    "evidence_request_count",
    "condition_count",
    "renewal_preparation_time",
    "material_change_handling_time",
    "customer_specific_work",
]

PARTNER_ROLES: tuple[PartnerRole, ...] = (
    "submission_analyst",
    "technical_reviewer",
    "underwriter",
    "portfolio_analyst",
    "claims_reviewer",
    "broker",
    "reinsurer_observer",
    "engagement_administrator",
)

WORKFLOW_ASSIGNMENT_KINDS: tuple[WorkflowAssignmentKind, ...] = (
    "submission_assignment",
    "evidence_review",
    "technical_referral",
    "condition_review",
    "portfolio_review",
    "renewal_review",
    "claims_evidence_request",
)

PARTNER_METRICS: tuple[PartnerMetricName, ...] = (
    "time_to_evidence_completeness",
    "time_to_referral",
    "evidence_request_count",
    "condition_count",
    "renewal_preparation_time",
    "material_change_handling_time",
    "customer_specific_work",
)


class PartnerWorkspace(SourceFreeUnderwritingModel):
    """Source-free partner workspace scoped to one participant and portfolio bucket."""

    workspace_id: str
    participant_bucket: str
    portfolio_bucket: str
    roles: list[PartnerRole]
    allowed_artifact_categories: list[str]
    isolation_scope: str
    dashboard_sections: list[str]
    private_comments_retained_local: Literal[True] = True
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-partner-workspace.json")
        return payload


class PartnerAccessRequest(BaseModel):
    """A source-free partner access request."""

    model_config = ConfigDict(extra="forbid")

    role: PartnerRole
    participant_bucket: str
    portfolio_bucket: str
    artifact_category: str


class PartnerIsolationVerdict(SourceFreeUnderwritingModel):
    """Strict participant and portfolio isolation verdict."""

    verdict_id: str
    workspace_id: str
    status: PartnerAccessStatus
    role: PartnerRole
    artifact_category: str
    reason: str
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-partner-isolation.json")
        return payload


class WorkflowAssignment(SourceFreeUnderwritingModel):
    """Source-free partner workflow assignment."""

    assignment_id: str
    workspace_id: str
    assignment_kind: WorkflowAssignmentKind
    assigned_role: PartnerRole
    status: Literal["queued", "in_review", "completed", "blocked"]
    artifact_categories: list[str]
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-workflow-assignment.json")
        return payload


class PartnerDashboardSummary(SourceFreeUnderwritingModel):
    """Source-free partner dashboard summary."""

    dashboard_id: str
    workspace_id: str
    submission_status_counts: dict[str, int]
    evidence_completeness_bucket: str
    referral_queue_bucket: str
    conditions_bucket: str
    material_changes_bucket: str
    renewal_deadlines_bucket: str
    concentration_status: str
    incident_updates_bucket: str
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-partner-dashboard.json")
        return payload


class SourceFreeCollaborationRecord(SourceFreeUnderwritingModel):
    """Public collaboration record that never exposes private comments."""

    collaboration_id: str
    workspace_id: str
    assignment_id: str
    public_summary_category: str
    artifact_hashes: list[str]
    private_comment_present: bool
    private_comment_retained_local: Literal[True] = True
    reason_codes: list[str] = Field(default_factory=lambda: ["UNDERWRITING_TECHNICAL_FACTS_ONLY"])

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(
            payload,
            source="underwriting-collaboration-record.json",
        )
        return payload


class PartnerPerformanceMetric(BaseModel):
    """One source-free partner performance metric bucket."""

    model_config = ConfigDict(extra="forbid")

    metric_name: PartnerMetricName
    value_bucket: str
    observed_evidence_available: bool
    fabricated_improvement_claim: Literal[False] = False
    reason_codes: list[str]


class PartnerPerformanceSummary(SourceFreeUnderwritingModel):
    """Source-free partner performance summary."""

    summary_id: str
    workspace_id: str
    metrics: list[dict[str, object]]
    exact_productivity_claim: Literal[False] = False
    limitations: list[str]
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_underwriting_public_artifact(payload, source="underwriting-partner-performance.json")
        return payload


def build_partner_workspace(
    *,
    workspace_id: str = "partner-workspace-anon-001",
    participant_bucket: str = "participant-bucket-001",
    portfolio_bucket: str = "portfolio-bucket-001",
    roles: Sequence[PartnerRole] = PARTNER_ROLES,
    allowed_artifact_categories: Sequence[str] = (
        "submission",
        "evidence",
        "conditions",
        "portfolio",
        "renewal",
        "claims",
    ),
) -> PartnerWorkspace:
    """Build a source-free partner workspace."""

    workspace = PartnerWorkspace(
        workspace_id=workspace_id,
        participant_bucket=participant_bucket,
        portfolio_bucket=portfolio_bucket,
        roles=list(roles),
        allowed_artifact_categories=sorted(set(allowed_artifact_categories)),
        isolation_scope="single_participant_single_portfolio_bucket",
        dashboard_sections=[
            "submission_status",
            "evidence_completeness",
            "referral_queue",
            "conditions",
            "material_changes",
            "renewal_deadlines",
            "concentration",
            "incident_updates",
        ],
    )
    workspace.to_public_dict()
    return workspace


def evaluate_partner_access(
    *,
    workspace: PartnerWorkspace,
    request: PartnerAccessRequest,
) -> PartnerIsolationVerdict:
    """Deny cross-scope, unsupported-role, and unsupported-artifact access."""

    reason = "allowed_within_workspace_scope"
    status: PartnerAccessStatus = "allowed"
    reason_codes = ["UNDERWRITING_TECHNICAL_FACTS_ONLY"]
    if request.role not in workspace.roles:
        status = "denied"
        reason = "role_not_assigned_to_workspace"
        reason_codes = ["UNDERWRITING_SCOPE_MISMATCH"]
    elif request.participant_bucket != workspace.participant_bucket:
        status = "denied"
        reason = "cross_participant_access_denied"
        reason_codes = ["UNDERWRITING_SCOPE_MISMATCH"]
    elif request.portfolio_bucket != workspace.portfolio_bucket:
        status = "denied"
        reason = "cross_portfolio_access_denied"
        reason_codes = ["UNDERWRITING_PORTFOLIO_CONCENTRATION"]
    elif request.artifact_category not in workspace.allowed_artifact_categories:
        status = "denied"
        reason = "artifact_category_not_allowed"
        reason_codes = ["UNDERWRITING_EVIDENCE_MISSING"]
    verdict_hash = _hash_obj(
        {
            "workspace": workspace.workspace_id,
            "role": request.role,
            "status": status,
            "reason": reason,
            "artifact_category": request.artifact_category,
        }
    )
    verdict = PartnerIsolationVerdict(
        verdict_id=f"partner-isolation-{verdict_hash.removeprefix('sha256:')[:12]}",
        workspace_id=workspace.workspace_id,
        status=status,
        role=request.role,
        artifact_category=request.artifact_category,
        reason=reason,
        reason_codes=reason_codes,
    )
    verdict.to_public_dict()
    return verdict


def build_workflow_assignments(
    *,
    workspace: PartnerWorkspace,
    assignment_kinds: Sequence[WorkflowAssignmentKind] = WORKFLOW_ASSIGNMENT_KINDS,
) -> list[WorkflowAssignment]:
    """Build deterministic workflow assignments for partner review."""

    assignments = [
        WorkflowAssignment(
            assignment_id=f"assignment-{index:03d}",
            workspace_id=workspace.workspace_id,
            assignment_kind=kind,
            assigned_role=_role_for_assignment(kind),
            status="queued",
            artifact_categories=_artifact_categories_for_assignment(kind),
            reason_codes=["UNDERWRITING_TECHNICAL_FACTS_ONLY"],
        )
        for index, kind in enumerate(assignment_kinds, start=1)
    ]
    for assignment in assignments:
        assignment.to_public_dict()
    return assignments


def build_partner_dashboard_summary(
    *,
    workspace: PartnerWorkspace,
    submission_status_counts: Mapping[str, int],
    evidence_completeness_percent: int,
    referral_queue_count: int,
    condition_count: int,
    material_change_count: int,
    renewal_deadline_days: int | None,
    concentration_status: str,
    incident_update_count: int,
) -> PartnerDashboardSummary:
    """Build source-free portfolio dashboard counters and buckets."""

    summary_hash = _hash_obj(
        {
            "workspace": workspace.workspace_id,
            "submission_status_counts": dict(submission_status_counts),
            "concentration_status": concentration_status,
        }
    )
    summary = PartnerDashboardSummary(
        dashboard_id=f"partner-dashboard-{summary_hash.removeprefix('sha256:')[:12]}",
        workspace_id=workspace.workspace_id,
        submission_status_counts=dict(sorted(submission_status_counts.items())),
        evidence_completeness_bucket=_percent_bucket(evidence_completeness_percent),
        referral_queue_bucket=_count_bucket(referral_queue_count),
        conditions_bucket=_count_bucket(condition_count),
        material_changes_bucket=_count_bucket(material_change_count),
        renewal_deadlines_bucket=_deadline_bucket(renewal_deadline_days),
        concentration_status=concentration_status,
        incident_updates_bucket=_count_bucket(incident_update_count),
    )
    summary.to_public_dict()
    return summary


def record_source_free_collaboration(
    *,
    workspace: PartnerWorkspace,
    assignment: WorkflowAssignment,
    public_summary_category: str,
    artifact_hashes: Sequence[str],
    private_comment_present: bool = True,
) -> SourceFreeCollaborationRecord:
    """Record collaboration metadata while retaining private comments only locally."""

    collaboration_hash = _hash_obj(
        {
            "workspace": workspace.workspace_id,
            "assignment": assignment.assignment_id,
            "summary": public_summary_category,
            "artifacts": sorted(artifact_hashes),
        }
    )
    record = SourceFreeCollaborationRecord(
        collaboration_id=f"collaboration-{collaboration_hash.removeprefix('sha256:')[:12]}",
        workspace_id=workspace.workspace_id,
        assignment_id=assignment.assignment_id,
        public_summary_category=public_summary_category,
        artifact_hashes=sorted(artifact_hashes),
        private_comment_present=private_comment_present,
    )
    record.to_public_dict()
    return record


def build_partner_performance_summary(
    *,
    workspace: PartnerWorkspace,
    measurements: Mapping[PartnerMetricName, int | None],
) -> PartnerPerformanceSummary:
    """Build observed metric buckets without fabricating productivity improvements."""

    metrics = [
        PartnerPerformanceMetric(
            metric_name=metric,
            value_bucket=_metric_bucket(metric, measurements.get(metric)),
            observed_evidence_available=measurements.get(metric) is not None,
            reason_codes=["UNDERWRITING_TECHNICAL_FACTS_ONLY"]
            if measurements.get(metric) is not None
            else ["UNDERWRITING_EVIDENCE_MISSING"],
        )
        for metric in PARTNER_METRICS
    ]
    summary_hash = _hash_obj({"workspace": workspace.workspace_id, "metrics": measurements})
    summary = PartnerPerformanceSummary(
        summary_id=f"partner-performance-{summary_hash.removeprefix('sha256:')[:12]}",
        workspace_id=workspace.workspace_id,
        metrics=[metric.model_dump(mode="json") for metric in metrics],
        limitations=[
            "performance metrics require observed partner workflow evidence",
            "no productivity improvement claim is inferred from fixture data",
        ],
        reason_codes=["UNDERWRITING_TECHNICAL_FACTS_ONLY"]
        if any(value is not None for value in measurements.values())
        else ["UNDERWRITING_EVIDENCE_MISSING"],
    )
    summary.to_public_dict()
    return summary


def _role_for_assignment(kind: WorkflowAssignmentKind) -> PartnerRole:
    roles: dict[WorkflowAssignmentKind, PartnerRole] = {
        "submission_assignment": "submission_analyst",
        "evidence_review": "technical_reviewer",
        "technical_referral": "underwriter",
        "condition_review": "underwriter",
        "portfolio_review": "portfolio_analyst",
        "renewal_review": "underwriter",
        "claims_evidence_request": "claims_reviewer",
    }
    return roles[kind]


def _artifact_categories_for_assignment(kind: WorkflowAssignmentKind) -> list[str]:
    categories: dict[WorkflowAssignmentKind, list[str]] = {
        "submission_assignment": ["submission"],
        "evidence_review": ["evidence"],
        "technical_referral": ["submission", "evidence"],
        "condition_review": ["conditions"],
        "portfolio_review": ["portfolio"],
        "renewal_review": ["renewal"],
        "claims_evidence_request": ["claims"],
    }
    return categories[kind]


def _percent_bucket(value: int) -> str:
    if value >= 90:
        return "complete_or_nearly_complete"
    if value >= 60:
        return "partially_complete"
    if value > 0:
        return "limited"
    return "missing"


def _count_bucket(value: int) -> str:
    if value <= 0:
        return "none"
    if value <= 2:
        return "low"
    if value <= 5:
        return "medium"
    return "high"


def _deadline_bucket(days: int | None) -> str:
    if days is None:
        return "unknown"
    if days < 0:
        return "overdue"
    if days <= 14:
        return "near_term"
    if days <= 60:
        return "upcoming"
    return "future"


def _metric_bucket(metric: PartnerMetricName, value: int | None) -> str:
    if value is None:
        return "unavailable"
    if metric.endswith("_count"):
        return _count_bucket(value)
    if metric == "customer_specific_work":
        if value <= 30:
            return "below_or_equal_30_percent"
        if value <= 50:
            return "above_30_percent"
        return "high_customer_specific_work"
    if value <= 1:
        return "same_day_or_less"
    if value <= 7:
        return "one_week_or_less"
    if value <= 30:
        return "one_month_or_less"
    return "more_than_one_month"


def _hash_obj(payload: object) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return f"sha256:{hashlib.sha256(data).hexdigest()}"
