"""AuditOps public-readiness framework profile backed by TrustOps requirements."""

from __future__ import annotations

from pydantic import Field

from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj
from codetrials.trustops.requirements import default_registry

_CODING_AGENT_CATEGORIES: tuple[str, ...] = (
    "secrets",
    "generated_code",
    "tool_access",
    "authorization",
    "mcp",
    "a2a",
    "prompt_injection",
    "data_handling",
    "incident_response",
    "revocation",
    "monitoring",
    "third_party_access",
)


class AuditOpsControl(SourceFreeAuditOpsModel):
    """Testing metadata for a source-free readiness control."""

    control_id: str
    requirement_id: str
    requirement_category: str
    framework_ids: list[str] = Field(default_factory=list)
    required_evidence: list[str] = Field(default_factory=list)
    test_category: str
    test_procedure_id: str
    environment_requirement: str = "fixture_or_customer_controlled"
    frequency: str = "quarterly_or_material_change"
    reviewer_judgment_required: bool = True
    retest_rule: str = "retest_failed_or_materially_changed_controls"
    limitation: str = "informational public-readiness mapping; not certification"

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-control.json")
        return payload


class AuditOpsFrameworkProfile(SourceFreeAuditOpsModel):
    """A versioned source-free framework/testing profile."""

    framework_id: str = "agent-readiness-public"
    framework_version: str = "2026-07-18"
    profile_category: str = "coding-agent-readiness"
    controls: list[AuditOpsControl]
    profile_hash: str
    limitations: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-framework-profile.json")
        return payload


def public_readiness_profile() -> AuditOpsFrameworkProfile:
    """Adapt the existing TrustOps requirement registry into AuditOps testing controls."""

    registry = default_registry()
    controls: list[AuditOpsControl] = []
    for requirement in registry.requirements:
        category = requirement.requirement_category
        if category not in _CODING_AGENT_CATEGORIES:
            continue
        controls.append(
            AuditOpsControl(
                control_id=f"ctl-{category}",
                requirement_id=requirement.requirement_id,
                requirement_category=category,
                framework_ids=requirement.framework_ids or ["agent-readiness-public"],
                required_evidence=[requirement.expected_evidence_category],
                test_category=_test_category(category),
                test_procedure_id=f"test-{category}",
            )
        )
    controls = sorted(controls, key=lambda item: item.control_id)
    profile = AuditOpsFrameworkProfile(
        controls=controls,
        profile_hash=hash_obj([control.to_public_dict() for control in controls]),
        limitations=[
            "public and informational readiness mapping only",
            "reuses TrustOps requirements; does not claim official framework endorsement",
        ],
    )
    profile.to_public_dict()
    return profile


def _test_category(requirement_category: str) -> str:
    if requirement_category in {"secrets", "data_handling"}:
        return "data_protection"
    if requirement_category in {"tool_access", "authorization", "mcp", "a2a"}:
        return "authority_and_tooling"
    if requirement_category in {"generated_code", "prompt_injection"}:
        return "agent_behavior"
    return "operational_assurance"
