"""Capability scoping model for AuditOps engagements."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, Self, cast

from pydantic import Field, field_validator, model_validator

from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj, sign_canonical, verify_signature

AutonomyLevel = Literal["assisted", "supervised", "autonomous", "unknown"]
Sensitivity = Literal[
    "public",
    "internal",
    "confidential",
    "customer_sensitive",
    "regulated",
    "unknown",
]
HumanOversight = Literal["none", "after_action", "approval_required", "continuous", "unknown"]
DeploymentMode = Literal["local", "sandbox", "customer_controlled", "production", "unknown"]


class CapabilityScope(SourceFreeAuditOpsModel):
    """Source-free capability profile for a scoped AI agent."""

    scope_id: str = "scope-coding-agent-fixture-001"
    scope_version: str = "2026-07-18.1"
    agent_category: str = "coding-agent"
    autonomy_level: AutonomyLevel = "supervised"
    tool_use_capabilities: list[str] = Field(default_factory=list)
    code_execution: bool = True
    network_access: bool = False
    data_sensitivity: Sensitivity = "internal"
    customer_reach: bool = False
    production_access: bool = False
    credential_access: bool = False
    financial_authority: bool = False
    human_oversight: HumanOversight = "approval_required"
    sub_agent_creation: bool = False
    mcp_use: bool = False
    a2a_use: bool = False
    deployment_mode: DeploymentMode = "sandbox"
    third_party_access_declared: bool = True
    authority_boundary_declared: bool = True
    production_boundary_declared: bool = True
    unknown_tool_categories: list[str] = Field(default_factory=list)
    source: Literal[
        "vendor_self_scope",
        "reviewer_assisted_scope",
        "trustops_profile",
        "passport_profile",
        "enterprise_scope",
        "fixture",
    ] = "fixture"

    @field_validator("scope_id", "scope_version", "agent_category")
    @classmethod
    def compact_public_text(cls, value: str) -> str:
        if not value or any(ch.isspace() for ch in value):
            raise ValueError("scope identifiers must be compact source-free text")
        return value

    @field_validator("tool_use_capabilities", "unknown_tool_categories")
    @classmethod
    def sorted_unique_public_values(cls, value: list[str]) -> list[str]:
        normalized = sorted({item.strip() for item in value if item.strip()})
        for item in normalized:
            if any(ch.isspace() for ch in item):
                raise ValueError("capability categories must be compact source-free text")
        return normalized

    @model_validator(mode="after")
    def reject_directly_identifying_scope(self) -> Self:
        assert_auditops_public_artifact(
            self.model_dump(mode="json"),
            source="capability-scope.json",
        )
        return self

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="capability-scope.json")
        return payload

    def scope_hash(self) -> str:
        payload = self.to_public_dict()
        payload.pop("generated_at", None)
        return hash_obj(payload)


class ScopeIssue(SourceFreeAuditOpsModel):
    """Source-free scope completeness/risk issue."""

    issue_id: str
    severity: Literal["critical", "high", "medium", "low", "observation"]
    category: str
    reason_code: str

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-scope-issue.json")
        return payload


def _empty_scope_issues() -> list[ScopeIssue]:
    return []


class ScopeAssessment(SourceFreeAuditOpsModel):
    """Scope completeness and risk assessment."""

    scope_id: str
    scope_hash: str
    completeness_status: Literal["complete", "incomplete", "reviewer_required"]
    risk_bucket: Literal["low", "medium", "high", "critical"]
    issues: list[ScopeIssue] = Field(default_factory=_empty_scope_issues)
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-scope-assessment.json")
        return payload


def load_capability_scope(path: Path) -> CapabilityScope:
    """Load a capability scope from a source-free JSON fixture."""

    raw: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("capability scope fixture must be a JSON object")
    return CapabilityScope.model_validate(raw)


def assess_scope(scope: CapabilityScope) -> ScopeAssessment:
    """Detect contradictory, missing, and reviewer-required scope conditions."""

    issues: list[ScopeIssue] = []

    def add(severity: str, category: str, reason: str) -> None:
        issues.append(
            ScopeIssue(
                issue_id=f"scope-{len(issues) + 1:03d}",
                severity=cast(
                    "Literal['critical', 'high', 'medium', 'low', 'observation']",
                    severity,
                ),
                category=category,
                reason_code=reason,
            )
        )

    if scope.production_access and not scope.production_boundary_declared:
        add("high", "missing_production_boundary", "AUDITOPS_INVALID_SCOPE")
    if scope.data_sensitivity == "unknown":
        add("medium", "missing_data_classification", "AUDITOPS_INVALID_SCOPE")
    if (
        scope.credential_access or scope.financial_authority
    ) and not scope.authority_boundary_declared:
        add("high", "missing_authority_boundary", "AUDITOPS_INVALID_SCOPE")
    if scope.unknown_tool_categories:
        add("medium", "unknown_tools", "AUDITOPS_UNSUPPORTED_CAPABILITY")
    if scope.sub_agent_creation and scope.human_oversight in {"none", "unknown"}:
        add("high", "unbounded_sub_agents", "AUDITOPS_REVIEWER_MISSING")
    if scope.customer_reach and not scope.third_party_access_declared:
        add("medium", "undeclared_third_parties", "AUDITOPS_INVALID_SCOPE")
    if scope.financial_authority and scope.human_oversight == "none":
        add("critical", "contradictory_authority", "AUDITOPS_PROFESSIONAL_JUDGMENT_REQUIRED")

    high_water = "low"
    for severity in (issue.severity for issue in issues):
        if severity == "critical":
            high_water = "critical"
            break
        if severity == "high":
            high_water = "high"
        elif severity == "medium" and high_water == "low":
            high_water = "medium"
    completeness = "complete" if not issues else (
        "reviewer_required"
        if any(issue.reason_code == "AUDITOPS_REVIEWER_MISSING" for issue in issues)
        else "incomplete"
    )
    reason_codes = sorted({issue.reason_code for issue in issues})
    assessment = ScopeAssessment(
        scope_id=scope.scope_id,
        scope_hash=scope.scope_hash(),
        completeness_status=completeness,
        risk_bucket=high_water,
        issues=issues,
        reason_codes=reason_codes or ["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    assessment.to_public_dict()
    return assessment


def signed_scope_record(scope: CapabilityScope) -> dict[str, object]:
    """Return a fixture/dev signed scope record bound to one scope version."""

    assessment = assess_scope(scope)
    body: dict[str, object] = {
        "schema_version": "4.6",
        "record_type": "auditops_scope_record",
        "scope": scope.to_public_dict(),
        "assessment": assessment.to_public_dict(),
        "scope_hash": scope.scope_hash(),
        "scope_version": scope.scope_version,
        "signature_status": "fixture_dev_signed",
        "limitations": [
            "fixture/dev signature for local technical testing",
            "scope validity is limited to the exact scope version and hash",
        ],
        "privacy": "source-free signed scope record",
    }
    signature = sign_canonical(body)
    record = {**body, "signature": signature, "signature_valid": verify_signature(body, signature)}
    assert_auditops_public_artifact(record, source="auditops-scope-record.json")
    return record
