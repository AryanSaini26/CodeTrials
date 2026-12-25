"""Versioned TrustOps requirement registry and framework packs."""

from __future__ import annotations

from collections.abc import Iterable

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.trustops.privacy import assert_trustops_public_artifact
from codetrials.trustops.questions import QUESTION_CATEGORIES

FRAMEWORK_PACKS: dict[str, tuple[str, ...]] = {
    "aiuc-1": ("agent_identity", "delegated_authority", "tool_access", "monitoring", "revocation"),
    "owasp-agentic-review": (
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
        "compliance_mapping",
    ),
    "mcp": ("mcp", "tool_access", "authorization", "secrets", "monitoring"),
    "a2a": ("a2a", "agent_identity", "delegated_authority", "third_party_access"),
}


class TrustOpsRequirement(BaseModel):
    """A stable source-free review requirement."""

    model_config = ConfigDict(extra="forbid")

    requirement_id: str
    version: str = "2026-07-18"
    requirement_category: str
    framework_ids: list[str] = Field(default_factory=list)
    expected_evidence_category: str
    freshness_policy: str = "current_or_explicitly_limited"
    answer_template_id: str

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-requirement.json")
        return payload


class RequirementRegistry(BaseModel):
    """Source-free registry of TrustOps requirements."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = "4.5"
    registry_version: str
    requirements: list[TrustOpsRequirement]
    registry_hash: str

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-requirements.json")
        return payload


def default_registry(*, version: str = "2026-07-18") -> RequirementRegistry:
    """Build the default deterministic TrustOps requirement registry."""

    requirements: list[TrustOpsRequirement] = []
    for category in QUESTION_CATEGORIES:
        if category == "non_agent_general_security":
            continue
        frameworks = [
            pack for pack, categories in sorted(FRAMEWORK_PACKS.items()) if category in categories
        ]
        requirements.append(
            TrustOpsRequirement(
                requirement_id=f"req-{category}",
                version=version,
                requirement_category=category,
                framework_ids=frameworks,
                expected_evidence_category=f"evidence-{category}",
                answer_template_id=f"answer-{category}",
            )
        )
    registry = RequirementRegistry(
        registry_version=version,
        requirements=requirements,
        registry_hash=hash_obj([item.model_dump(mode="json") for item in requirements]),
    )
    registry.to_public_dict()
    return registry


def requirements_for_framework(framework_id: str) -> list[TrustOpsRequirement]:
    """Return default requirements mapped to a framework pack."""

    registry = default_registry()
    allowed = set(FRAMEWORK_PACKS.get(framework_id, ()))
    return [item for item in registry.requirements if item.requirement_category in allowed]


def framework_update_impact(
    old_requirements: Iterable[TrustOpsRequirement],
    new_requirements: Iterable[TrustOpsRequirement],
) -> dict[str, object]:
    """Return source-free requirement impact for a framework update."""

    old = {item.requirement_id: item for item in old_requirements}
    new = {item.requirement_id: item for item in new_requirements}
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    changed = sorted(
        key
        for key in set(old) & set(new)
        if old[key].model_dump(mode="json") != new[key].model_dump(mode="json")
    )
    unchanged = sorted((set(old) & set(new)) - set(changed))
    payload: dict[str, object] = {
        "schema_version": "4.5",
        "added": added,
        "changed": changed,
        "removed": removed,
        "unchanged_count": len(unchanged),
        "reason_codes": ["TRUSTOPS_FRAMEWORK_VERSION_MISSING"] if not new else [],
        "privacy": "source-free framework update impact; requirement IDs only",
    }
    assert_trustops_public_artifact(payload, source="trustops-framework-impact.json")
    return payload

