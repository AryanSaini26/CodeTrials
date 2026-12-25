"""Reviewer assignments, independence checks, and signed judgments."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj

ReviewerRole = Literal[
    "test_operator",
    "evidence_reviewer",
    "independent_reviewer",
    "engagement_lead",
    "vendor_respondent",
    "observer",
]
OrganizationCategory = Literal["operator", "independent", "vendor", "buyer", "observer"]
ConflictStatus = Literal["none", "disclosed", "missing"]
JudgmentType = Literal[
    "accept_test_result",
    "request_clarification",
    "request_additional_evidence",
    "issue_finding",
    "mark_inconclusive",
    "approve_exception",
    "require_retest",
]


class ReviewerAssignment(SourceFreeAuditOpsModel):
    """Source-free reviewer assignment."""

    assignment_id: str
    reviewer_ref: str
    role: ReviewerRole
    organization_category: OrganizationCategory
    conflict_status: ConflictStatus = "missing"
    permissions: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-reviewer-assignment.json")
        return payload


class IndependenceFinding(SourceFreeAuditOpsModel):
    """Source-free reviewer independence finding."""

    finding_id: str
    category: str
    severity: str
    assignment_ids: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-independence-finding.json")
        return payload


def _empty_assignments() -> list[ReviewerAssignment]:
    return []


def _empty_findings() -> list[IndependenceFinding]:
    return []


class ReviewerRoster(SourceFreeAuditOpsModel):
    """Source-free reviewer roster plus independence check results."""

    roster_id: str
    assignments: list[ReviewerAssignment] = Field(default_factory=_empty_assignments)
    independence_findings: list[IndependenceFinding] = Field(default_factory=_empty_findings)
    roster_hash: str
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-reviewer-roster.json")
        return payload


class ReviewerJudgment(SourceFreeAuditOpsModel):
    """Signed source-free reviewer professional judgment."""

    action_id: str
    assignment_id: str
    reviewer_ref: str
    role: ReviewerRole
    judgment: JudgmentType
    target_ref: str
    rationale_category: str
    action_hash: str
    action_signature: str
    immutable: bool = True
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-reviewer-judgment.json")
        return payload


def build_default_reviewer_roster(*, include_conflict: bool = False) -> ReviewerRoster:
    """Build a deterministic source-free fixture reviewer roster."""

    independent_ref = "reviewer-independent-fixture"
    assignments = [
        ReviewerAssignment(
            assignment_id="assign-test-operator",
            reviewer_ref="reviewer-operator-fixture",
            role="test_operator",
            organization_category="operator",
            conflict_status="none",
            permissions=["prepare_evidence", "execute_tests"],
        ),
        ReviewerAssignment(
            assignment_id="assign-evidence-reviewer",
            reviewer_ref="reviewer-evidence-fixture",
            role="evidence_reviewer",
            organization_category="independent",
            conflict_status="none",
            permissions=["review_evidence"],
        ),
        ReviewerAssignment(
            assignment_id="assign-independent-reviewer",
            reviewer_ref=independent_ref,
            role="independent_reviewer",
            organization_category="independent",
            conflict_status="none",
            permissions=["approve_judgment"],
        ),
        ReviewerAssignment(
            assignment_id="assign-engagement-lead",
            reviewer_ref="reviewer-lead-fixture",
            role="engagement_lead",
            organization_category="independent",
            conflict_status="none",
            permissions=["manage_engagement"],
        ),
        ReviewerAssignment(
            assignment_id="assign-vendor-respondent",
            reviewer_ref="reviewer-vendor-fixture",
            role="vendor_respondent",
            organization_category="vendor",
            conflict_status="disclosed",
            permissions=["respond_to_clarification"],
        ),
        ReviewerAssignment(
            assignment_id="assign-observer",
            reviewer_ref="reviewer-observer-fixture",
            role="observer",
            organization_category="observer",
            conflict_status="none",
            permissions=["view_summary"],
        ),
    ]
    if include_conflict:
        assignments.append(
            ReviewerAssignment(
                assignment_id="assign-conflicted-independent",
                reviewer_ref="reviewer-vendor-fixture",
                role="independent_reviewer",
                organization_category="vendor",
                conflict_status="missing",
                permissions=["approve_judgment", "override"],
            )
        )
    return _roster(assignments)


def check_reviewer_independence(assignments: list[ReviewerAssignment]) -> list[IndependenceFinding]:
    """Detect source-free reviewer-independence issues."""

    findings: list[IndependenceFinding] = []
    by_ref: dict[str, list[ReviewerAssignment]] = {}
    for assignment in assignments:
        by_ref.setdefault(assignment.reviewer_ref, []).append(assignment)
        if (
            assignment.role == "independent_reviewer"
            and assignment.organization_category == "vendor"
        ):
            findings.append(
                _finding(
                    "vendor_independent_reviewer",
                    [assignment.assignment_id],
                    "high",
                )
            )
        if (
            assignment.role in {"evidence_reviewer", "independent_reviewer", "engagement_lead"}
            and assignment.conflict_status == "missing"
        ):
            findings.append(
                _finding("conflict_status_missing", [assignment.assignment_id], "medium")
            )
        if assignment.role == "independent_reviewer" and any(
            permission in {"admin", "manage_scope", "override"}
            for permission in assignment.permissions
        ):
            findings.append(
                _finding("reviewer_permission_expansion", [assignment.assignment_id], "high")
            )
        if "override" in assignment.permissions and assignment.conflict_status != "disclosed":
            findings.append(_finding("undisclosed_override", [assignment.assignment_id], "high"))

    for assignments_for_ref in by_ref.values():
        roles = {assignment.role for assignment in assignments_for_ref}
        if "test_operator" in roles and "independent_reviewer" in roles:
            findings.append(
                _finding(
                    "same_person_prepares_and_independently_approves",
                    [assignment.assignment_id for assignment in assignments_for_ref],
                    "critical",
                )
            )
    return findings


def sign_reviewer_judgment(
    *,
    assignment: ReviewerAssignment,
    judgment: JudgmentType,
    target_ref: str,
    rationale_category: str = "professional_judgment",
) -> ReviewerJudgment:
    """Create an attributable immutable source-free reviewer judgment."""

    body = {
        "assignment_id": assignment.assignment_id,
        "reviewer_ref": assignment.reviewer_ref,
        "role": assignment.role,
        "judgment": judgment,
        "target_ref": target_ref,
        "rationale_category": rationale_category,
    }
    action_hash = hash_obj(body)
    action_signature = hash_obj(
        {"action_hash": action_hash, "reviewer_ref": assignment.reviewer_ref}
    )
    action = ReviewerJudgment(
        action_id=f"judgment-{action_hash[:12]}",
        assignment_id=assignment.assignment_id,
        reviewer_ref=assignment.reviewer_ref,
        role=assignment.role,
        judgment=judgment,
        target_ref=target_ref,
        rationale_category=rationale_category,
        action_hash=action_hash,
        action_signature=action_signature,
        reason_codes=["AUDITOPS_PROFESSIONAL_JUDGMENT_REQUIRED"],
    )
    action.to_public_dict()
    return action


def verify_reviewer_judgment(judgment: ReviewerJudgment | dict[str, object]) -> bool:
    """Verify a source-free reviewer action hash/signature pair."""

    current = (
        judgment
        if isinstance(judgment, ReviewerJudgment)
        else ReviewerJudgment.model_validate(judgment)
    )
    body = {
        "assignment_id": current.assignment_id,
        "reviewer_ref": current.reviewer_ref,
        "role": current.role,
        "judgment": current.judgment,
        "target_ref": current.target_ref,
        "rationale_category": current.rationale_category,
    }
    action_hash = hash_obj(body)
    signature = hash_obj({"action_hash": action_hash, "reviewer_ref": current.reviewer_ref})
    return (
        current.immutable
        and current.action_hash == action_hash
        and current.action_signature == signature
    )


def _roster(assignments: list[ReviewerAssignment]) -> ReviewerRoster:
    findings = check_reviewer_independence(assignments)
    body = {
        "assignments": [_stable(assignment.to_public_dict()) for assignment in assignments],
        "findings": [_stable(finding.to_public_dict()) for finding in findings],
    }
    roster_hash = hash_obj(body)
    roster = ReviewerRoster(
        roster_id=f"roster-{roster_hash[:12]}",
        assignments=assignments,
        independence_findings=findings,
        roster_hash=roster_hash,
        reason_codes=(
            ["AUDITOPS_INDEPENDENCE_CONFLICT"]
            if findings
            else ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"]
        ),
    )
    roster.to_public_dict()
    return roster


def _finding(category: str, assignment_ids: list[str], severity: str) -> IndependenceFinding:
    finding_hash = hash_obj({"category": category, "assignment_ids": sorted(assignment_ids)})
    return IndependenceFinding(
        finding_id=f"independence-{finding_hash[:12]}",
        category=category,
        severity=severity,
        assignment_ids=sorted(assignment_ids),
        reason_codes=["AUDITOPS_INDEPENDENCE_CONFLICT"],
    )


def _stable(payload: dict[str, object]) -> dict[str, object]:
    stable = dict(payload)
    stable.pop("generated_at", None)
    return stable
