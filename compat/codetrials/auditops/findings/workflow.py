"""Source-free AuditOps finding and remediation workflow."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import Field

from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.auditops.review import ReviewerJudgment, verify_reviewer_judgment
from codetrials.exchange.common import hash_obj

FindingSeverity = Literal["critical", "high", "medium", "low", "observation"]
FindingStatus = Literal[
    "open",
    "accepted_risk",
    "exception_requested",
    "exception_approved",
    "remediation_planned",
    "remediation_in_progress",
    "ready_for_retest",
    "closed_verified",
]
ExceptionStatus = Literal["requested", "approved", "expired", "revoked"]
RemediationStatus = Literal["planned", "in_progress", "blocked", "ready_for_retest", "verified"]
EvidenceVerificationStatus = Literal["verified", "rejected_text_only", "missing", "tampered"]


class AuditOpsFinding(SourceFreeAuditOpsModel):
    """Source-free technical testing finding."""

    finding_id: str
    control_id: str
    test_id: str
    evidence_hash: str
    severity: FindingSeverity
    impact_category: str
    scope_category: str
    root_cause_category: str
    required_remediation_category: str
    due_date: str
    owner_ref: str
    reviewer_ref: str
    status: FindingStatus = "open"
    severity_reason: str = "severity derived from result and impact categories"
    override_judgment_hash: str | None = None
    finding_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-finding.json")
        return payload


class AuditOpsException(SourceFreeAuditOpsModel):
    """Source-free exception or waiver."""

    exception_id: str
    finding_id: str
    business_justification_category: str
    risk_owner_ref: str
    compensating_control_category: str
    expiry_date: str
    scope_category: str
    reviewer_approval_hash: str
    buyer_visible: bool = True
    re_test_required: bool = True
    status: ExceptionStatus = "approved"
    exception_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-exception.json")
        return payload


class RemediationPlan(SourceFreeAuditOpsModel):
    """Source-free remediation plan."""

    remediation_id: str
    finding_id: str
    action_category: str
    owner_ref: str
    target_date: str
    evidence_requirement_category: str
    status: RemediationStatus = "planned"
    blocker_category: str | None = None
    re_test_ids: list[str] = Field(default_factory=list)
    remediation_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-remediation-plan.json")
        return payload


class RemediationEvidenceVerification(SourceFreeAuditOpsModel):
    """Source-free remediation evidence verification."""

    verification_id: str
    remediation_id: str
    finding_id: str
    verification_status: EvidenceVerificationStatus
    evidence_hash: str | None = None
    evidence_requirement_category: str
    closure_allowed: bool
    verification_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-remediation-evidence.json")
        return payload


class MaterialRiskSignal(SourceFreeAuditOpsModel):
    """Source-free signal for affected reviewers and buyers."""

    signal_id: str
    finding_id: str
    signal_category: str
    severity: FindingSeverity
    recipient_categories: list[str] = Field(default_factory=list)
    signal_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-material-risk-signal.json")
        return payload


def create_finding(
    *,
    control_id: str,
    test_id: str,
    evidence_hash: str,
    severity: FindingSeverity,
    due_date: str,
    owner_ref: str = "owner-fixture",
    reviewer_ref: str = "reviewer-fixture",
    impact_category: str = "technical_control_gap",
    scope_category: str = "assessed_capability",
    root_cause_category: str = "control_design_gap",
    required_remediation_category: str = "implement_or_adjust_control",
    override_judgment: ReviewerJudgment | dict[str, object] | None = None,
) -> AuditOpsFinding:
    """Create an explainable source-free finding."""

    override_hash = _valid_override_hash(override_judgment) if override_judgment else None
    body = {
        "control_id": control_id,
        "test_id": test_id,
        "evidence_hash": evidence_hash,
        "severity": severity,
        "due_date": due_date,
        "owner_ref": owner_ref,
        "reviewer_ref": reviewer_ref,
        "override_judgment_hash": override_hash,
    }
    finding_hash = hash_obj(body)
    finding = AuditOpsFinding(
        finding_id=f"finding-{finding_hash[:12]}",
        control_id=control_id,
        test_id=test_id,
        evidence_hash=evidence_hash,
        severity=severity,
        impact_category=impact_category,
        scope_category=scope_category,
        root_cause_category=root_cause_category,
        required_remediation_category=required_remediation_category,
        due_date=due_date,
        owner_ref=owner_ref,
        reviewer_ref=reviewer_ref,
        override_judgment_hash=override_hash,
        finding_hash=finding_hash,
        reason_codes=["AUDITOPS_FINDING_OPEN"],
    )
    finding.to_public_dict()
    return finding


def approve_exception(
    finding: AuditOpsFinding | dict[str, object],
    *,
    reviewer_judgment: ReviewerJudgment | dict[str, object],
    business_justification_category: str,
    risk_owner_ref: str,
    compensating_control_category: str,
    expiry_date: str,
    scope_category: str = "assessed_capability",
    buyer_visible: bool = True,
    re_test_required: bool = True,
) -> AuditOpsException:
    """Approve a source-free exception only with a signed reviewer judgment."""

    current = (
        finding
        if isinstance(finding, AuditOpsFinding)
        else AuditOpsFinding.model_validate(finding)
    )
    judgment = (
        reviewer_judgment
        if isinstance(reviewer_judgment, ReviewerJudgment)
        else ReviewerJudgment.model_validate(reviewer_judgment)
    )
    if judgment.judgment != "approve_exception" or not verify_reviewer_judgment(judgment):
        raise ValueError("exception approval requires a valid approve_exception reviewer judgment")
    body = {
        "finding_id": current.finding_id,
        "business_justification_category": business_justification_category,
        "risk_owner_ref": risk_owner_ref,
        "compensating_control_category": compensating_control_category,
        "expiry_date": expiry_date,
        "scope_category": scope_category,
        "reviewer_approval_hash": judgment.action_hash,
    }
    exception_hash = hash_obj(body)
    exception = AuditOpsException(
        exception_id=f"exception-{exception_hash[:12]}",
        finding_id=current.finding_id,
        business_justification_category=business_justification_category,
        risk_owner_ref=risk_owner_ref,
        compensating_control_category=compensating_control_category,
        expiry_date=expiry_date,
        scope_category=scope_category,
        reviewer_approval_hash=judgment.action_hash,
        buyer_visible=buyer_visible,
        re_test_required=re_test_required,
        exception_hash=exception_hash,
        reason_codes=["AUDITOPS_PROFESSIONAL_JUDGMENT_REQUIRED"],
    )
    exception.to_public_dict()
    return exception


def build_remediation_plan(
    finding: AuditOpsFinding | dict[str, object],
    *,
    action_category: str = "implement_or_adjust_control",
    owner_ref: str = "owner-fixture",
    target_date: str,
    evidence_requirement_category: str = "hash_bound_retest_evidence",
    blocker_category: str | None = None,
) -> RemediationPlan:
    """Build a source-free remediation plan mapped to re-testing."""

    current = (
        finding
        if isinstance(finding, AuditOpsFinding)
        else AuditOpsFinding.model_validate(finding)
    )
    body = {
        "finding_id": current.finding_id,
        "action_category": action_category,
        "owner_ref": owner_ref,
        "target_date": target_date,
        "evidence_requirement_category": evidence_requirement_category,
        "re_test_ids": [current.test_id],
    }
    remediation_hash = hash_obj(body)
    plan = RemediationPlan(
        remediation_id=f"remediation-{remediation_hash[:12]}",
        finding_id=current.finding_id,
        action_category=action_category,
        owner_ref=owner_ref,
        target_date=target_date,
        evidence_requirement_category=evidence_requirement_category,
        blocker_category=blocker_category,
        re_test_ids=[current.test_id],
        remediation_hash=remediation_hash,
        reason_codes=["AUDITOPS_RETEST_REQUIRED"],
    )
    plan.to_public_dict()
    return plan


def verify_remediation_evidence(
    plan: RemediationPlan | dict[str, object],
    *,
    evidence_hash: str | None,
    text_claim_only: bool = False,
) -> RemediationEvidenceVerification:
    """Verify remediation evidence; text-only claims cannot close remediation."""

    current = plan if isinstance(plan, RemediationPlan) else RemediationPlan.model_validate(plan)
    if text_claim_only:
        status: EvidenceVerificationStatus = "rejected_text_only"
    elif evidence_hash:
        status = "verified"
    else:
        status = "missing"
    body = {
        "remediation_id": current.remediation_id,
        "finding_id": current.finding_id,
        "status": status,
        "evidence_hash": evidence_hash,
    }
    verification_hash = hash_obj(body)
    verification = RemediationEvidenceVerification(
        verification_id=f"verify-{verification_hash[:12]}",
        remediation_id=current.remediation_id,
        finding_id=current.finding_id,
        verification_status=status,
        evidence_hash=evidence_hash,
        evidence_requirement_category=current.evidence_requirement_category,
        closure_allowed=status == "verified",
        verification_hash=verification_hash,
        reason_codes=(
            ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
            if status == "verified"
            else ["AUDITOPS_EVIDENCE_ABSENT"]
        ),
    )
    verification.to_public_dict()
    return verification


def material_risk_signals(
    findings: list[AuditOpsFinding | dict[str, object]],
    *,
    today: str | None = None,
) -> list[MaterialRiskSignal]:
    """Create source-free overdue/material-risk signals for reviewers and buyers."""

    current_day = date.fromisoformat(today) if today else date.today()
    signals: list[MaterialRiskSignal] = []
    for item in findings:
        finding = (
            item
            if isinstance(item, AuditOpsFinding)
            else AuditOpsFinding.model_validate(item)
        )
        due = date.fromisoformat(finding.due_date)
        categories: list[str] = []
        if finding.severity in {"critical", "high"}:
            categories.append("material_risk")
        if due < current_day and finding.status not in {"closed_verified", "exception_approved"}:
            categories.append("overdue")
        for category in categories:
            body = {
                "finding_id": finding.finding_id,
                "signal_category": category,
                "severity": finding.severity,
            }
            signal_hash = hash_obj(body)
            signals.append(
                MaterialRiskSignal(
                    signal_id=f"signal-{signal_hash[:12]}",
                    finding_id=finding.finding_id,
                    signal_category=category,
                    severity=finding.severity,
                    recipient_categories=["reviewers", "affected_buyers"],
                    signal_hash=signal_hash,
                    reason_codes=[
                        "AUDITOPS_REMEDIATION_OVERDUE"
                        if category == "overdue"
                        else "AUDITOPS_FINDING_OPEN"
                    ],
                )
            )
    for signal in signals:
        signal.to_public_dict()
    return signals


def _valid_override_hash(judgment: ReviewerJudgment | dict[str, object]) -> str:
    current = (
        judgment
        if isinstance(judgment, ReviewerJudgment)
        else ReviewerJudgment.model_validate(judgment)
    )
    if not verify_reviewer_judgment(current):
        raise ValueError("severity override requires a valid signed reviewer judgment")
    return current.action_hash
