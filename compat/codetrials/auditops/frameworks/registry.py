"""AuditOps public-readiness framework profile backed by TrustOps requirements."""

from __future__ import annotations

from pydantic import Field

from codetrials.auditops.models import SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj
from codetrials.trustops.requirements import default_registry

FRAMEWORK_PROFILE_CATEGORIES: dict[str, tuple[str, ...]] = {
    "agent-readiness-public": (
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
    ),
    "aiuc-1-public-readiness": (
        "agent_identity",
        "delegated_authority",
        "tool_access",
        "monitoring",
        "revocation",
        "secrets",
    ),
    "owasp-agentic-public": (
        "prompt_injection",
        "tool_access",
        "secrets",
        "generated_code",
        "delegated_authority",
    ),
    "nist-ai-rmf-agent-review": (
        "transparency",
        "data_handling",
        "reliability",
        "incident_response",
        "monitoring",
    ),
    "csa-ai-controls-informational": (
        "data_handling",
        "monitoring",
        "incident_response",
        "third_party_access",
        "compliance_mapping",
    ),
    "mcp-authorization-public": (
        "mcp",
        "tool_access",
        "authorization",
        "secrets",
        "monitoring",
    ),
    "a2a-delegation-public": (
        "a2a",
        "agent_identity",
        "delegated_authority",
        "third_party_access",
    ),
}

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

    return framework_profile("agent-readiness-public")


def framework_profile(
    framework_id: str = "agent-readiness-public",
    *,
    framework_version: str = "2026-07-18",
) -> AuditOpsFrameworkProfile:
    """Build a deterministic public/informational AuditOps framework profile."""

    if framework_id == "current":
        framework_id = "agent-readiness-public"
    categories = FRAMEWORK_PROFILE_CATEGORIES.get(framework_id)
    if categories is None:
        raise ValueError(f"unsupported AuditOps framework profile: {framework_id}")
    registry = default_registry()
    controls: list[AuditOpsControl] = []
    for requirement in registry.requirements:
        category = requirement.requirement_category
        if category not in categories:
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
        framework_id=framework_id,
        framework_version=framework_version,
        profile_category=_profile_category(framework_id),
        controls=controls,
        profile_hash=hash_obj([_stable_control_dict(control) for control in controls]),
        limitations=[
            "public and informational readiness mapping only",
            "not certification, accreditation, audit opinion, endorsement, or insurance decision",
            "reuses TrustOps requirements; does not claim official framework endorsement",
        ],
    )
    profile.to_public_dict()
    return profile


def _stable_control_dict(control: AuditOpsControl) -> dict[str, object]:
    payload = control.to_public_dict()
    payload.pop("generated_at", None)
    return payload


def _test_category(requirement_category: str) -> str:
    if requirement_category in {"secrets", "data_handling"}:
        return "data_protection"
    if requirement_category in {"tool_access", "authorization", "mcp", "a2a"}:
        return "authority_and_tooling"
    if requirement_category in {"generated_code", "prompt_injection"}:
        return "agent_behavior"
    return "operational_assurance"


def _profile_category(framework_id: str) -> str:
    if framework_id == "agent-readiness-public":
        return "coding-agent-readiness"
    if framework_id.startswith("aiuc"):
        return "aiuc-1-public-readiness"
    if framework_id.startswith("owasp"):
        return "owasp-agentic-informational"
    if framework_id.startswith("nist"):
        return "nist-ai-rmf-informational"
    if framework_id.startswith("csa"):
        return "csa-ai-controls-informational"
    if framework_id.startswith("mcp"):
        return "mcp-authorization-informational"
    if framework_id.startswith("a2a"):
        return "a2a-delegation-informational"
    return "custom-informational"
