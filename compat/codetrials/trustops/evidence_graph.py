"""Source-free TrustOps evidence graph and coverage evaluation."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.trustops.privacy import assert_trustops_public_artifact
from codetrials.trustops.requirements import RequirementRegistry, TrustOpsRequirement


class EvidenceItem(BaseModel):
    """Source-free evidence metadata linked by hash."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    evidence_category: str
    evidence_hash: str
    source_system: str
    verification_result: str
    freshness_bucket: str
    limitations: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-evidence-item.json")
        return payload


class EvidenceLink(BaseModel):
    """A requirement-to-evidence relationship."""

    model_config = ConfigDict(extra="forbid")

    requirement_id: str
    evidence_id: str
    support_level: str
    reason_codes: list[str]


class EvidenceGraph(BaseModel):
    """Source-free graph projection used by answers, reports, and buyer rooms."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = "4.5"
    registry_hash: str
    evidence_hash: str
    links: list[EvidenceLink]
    coverage: dict[str, int]
    conflicts: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-evidence-graph.json")
        return payload


def build_evidence_graph(
    registry: RequirementRegistry,
    evidence: list[EvidenceItem],
) -> EvidenceGraph:
    """Build a deterministic source-free requirement/evidence graph."""

    evidence_by_category: dict[str, list[EvidenceItem]] = {}
    for item in evidence:
        item.to_public_dict()
        evidence_by_category.setdefault(item.evidence_category, []).append(item)
    links: list[EvidenceLink] = []
    conflicts: list[str] = []
    coverage = {"covered": 0, "limited": 0, "stale": 0, "conflicting": 0, "absent": 0}
    for requirement in registry.requirements:
        category_items = evidence_by_category.get(requirement.expected_evidence_category, [])
        if not category_items:
            coverage["absent"] += 1
            continue
        best = sorted(category_items, key=lambda item: item.evidence_id)[0]
        support, reasons = _support_from_evidence(best)
        coverage[support] = coverage.get(support, 0) + 1
        if support == "conflicting":
            conflicts.append(requirement.requirement_id)
        links.append(
            EvidenceLink(
                requirement_id=requirement.requirement_id,
                evidence_id=best.evidence_id,
                support_level=support,
                reason_codes=reasons,
            )
        )
    graph = EvidenceGraph(
        registry_hash=registry.registry_hash,
        evidence_hash=hash_obj([item.model_dump(mode="json") for item in evidence]),
        links=links,
        coverage=coverage,
        conflicts=conflicts,
    )
    graph.to_public_dict()
    return graph


def fixture_evidence_for(
    requirements: list[TrustOpsRequirement],
    *,
    gap_every: int = 5,
) -> list[EvidenceItem]:
    """Build deterministic fixture evidence with intentional gaps and limitations."""

    items: list[EvidenceItem] = []
    for index, requirement in enumerate(requirements, start=1):
        if gap_every and index % gap_every == 0:
            continue
        freshness = "stale" if index % 7 == 0 else "current"
        verification = "conflicting" if index % 11 == 0 else "verified"
        limitations = ["limited_fixture_scope"] if index % 3 == 0 else []
        items.append(
            EvidenceItem(
                evidence_id=f"evidence-{index:04d}",
                evidence_category=requirement.expected_evidence_category,
                evidence_hash=hash_obj(
                    {
                        "requirement_id": requirement.requirement_id,
                        "fixture_index": index,
                        "label": "fixture",
                    }
                ),
                source_system="codetrials_fixture",
                verification_result=verification,
                freshness_bucket=freshness,
                limitations=limitations,
            )
        )
    return items


def _support_from_evidence(item: EvidenceItem) -> tuple[str, list[str]]:
    if item.verification_result == "conflicting":
        return ("conflicting", ["TRUSTOPS_EVIDENCE_CONFLICTING"])
    if item.verification_result != "verified":
        return ("absent", ["TRUSTOPS_EVIDENCE_INVALID"])
    if item.freshness_bucket == "stale":
        return ("stale", ["TRUSTOPS_EVIDENCE_STALE"])
    if item.limitations:
        return ("limited", [])
    return ("covered", [])
