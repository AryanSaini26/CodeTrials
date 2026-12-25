"""Source-free AuditOps engagement records."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, field_validator

from codetrials.auditops.models import EngagementStatus, SourceFreeAuditOpsModel
from codetrials.auditops.privacy import assert_auditops_public_artifact
from codetrials.exchange.common import hash_obj

EngagementProfile = Literal[
    "coding-agent-readiness",
    "vendor-readiness",
    "independent-review",
    "enterprise-review",
    "partner-workspace",
]


class AuditEngagement(SourceFreeAuditOpsModel):
    """A source-free technical-assurance engagement shell."""

    engagement_id: str
    profile: EngagementProfile = "coding-agent-readiness"
    status: EngagementStatus = "draft"
    agent_category: str = "coding-agent"
    framework_profile: str = "agent-readiness-public"
    environment_category: str = "fixture"
    reviewer_role_category: str = "reviewer_required"
    scope_record_hash: str | None = None
    limitations: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)

    @field_validator("engagement_id")
    @classmethod
    def compact_public_id(cls, value: str) -> str:
        if not value or any(ch.isspace() for ch in value):
            raise ValueError("engagement_id must be compact source-free text")
        return value

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_auditops_public_artifact(payload, source="auditops-engagement.json")
        return payload

    def engagement_hash(self) -> str:
        payload = self.to_public_dict()
        payload.pop("generated_at", None)
        return hash_obj(payload)


def create_engagement(
    *,
    engagement_id: str = "eng-auditops-fixture-001",
    profile: EngagementProfile = "coding-agent-readiness",
    agent_category: str = "coding-agent",
    framework_profile: str = "agent-readiness-public",
    environment_category: str = "fixture",
) -> AuditEngagement:
    """Create a deterministic source-free engagement record."""

    engagement = AuditEngagement(
        engagement_id=engagement_id,
        profile=profile,
        status="draft",
        agent_category=agent_category,
        framework_profile=framework_profile,
        environment_category=environment_category,
        limitations=[
            "technical testing only",
            (
                "not certification, accreditation, audit opinion, legal conclusion, "
                "or insurance decision"
            ),
        ],
        reason_codes=["AUDITOPS_AUTHORITY_BOUNDARY_ENFORCED"],
    )
    engagement.to_public_dict()
    return engagement
