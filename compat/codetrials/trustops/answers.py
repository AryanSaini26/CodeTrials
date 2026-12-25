"""Deterministic TrustOps answer support evaluation."""

from __future__ import annotations

from typing import cast

from pydantic import BaseModel, ConfigDict, Field

from codetrials.trustops.evidence_graph import EvidenceGraph, EvidenceLink
from codetrials.trustops.models import AnswerSupportStatus, SourceFreeModel
from codetrials.trustops.privacy import assert_trustops_public_artifact
from codetrials.trustops.requirements import RequirementRegistry


class AnswerDraft(BaseModel):
    """Source-free answer projection for one requirement."""

    model_config = ConfigDict(extra="forbid")

    answer_id: str
    requirement_id: str
    requirement_version: str
    support_status: AnswerSupportStatus
    evidence_ids: list[str]
    evidence_hashes: list[str]
    verification_result: str
    freshness_bucket: str
    source_systems: list[str]
    limitations: list[str]
    human_approval: str = "missing"
    answer_version: str = "1"
    signature_status: str = "unsigned"
    reason_codes: list[str] = Field(default_factory=list)

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-answer.json")
        return payload


class AnswerSet(SourceFreeModel):
    """A source-free answer set with support-status summary."""

    answers: list[dict[str, object]]
    summary: dict[str, int]
    reason_codes: list[str]

    def to_public_dict(self) -> dict[str, object]:
        payload = self.model_dump(mode="json")
        assert_trustops_public_artifact(payload, source="trustops-answer-set.json")
        return payload


def generate_answers(registry: RequirementRegistry, graph: EvidenceGraph) -> AnswerSet:
    """Generate deterministic source-free answers from requirement/evidence support."""

    links = {link.requirement_id: link for link in graph.links}
    answers: list[AnswerDraft] = []
    summary: dict[str, int] = {}
    for requirement in registry.requirements:
        link = links.get(requirement.requirement_id)
        answer = _answer_for(requirement.requirement_id, requirement.version, link)
        answers.append(answer)
        summary[answer.support_status] = summary.get(answer.support_status, 0) + 1
    result = AnswerSet(
        answers=[answer.to_public_dict() for answer in answers],
        summary=dict(sorted(summary.items())),
        reason_codes=[],
    )
    result.to_public_dict()
    return result


def approve_supported_answers(answer_set: AnswerSet, *, approver_category: str) -> AnswerSet:
    """Return a new answer set with only evidence-supported answers marked approved."""

    approved: list[dict[str, object]] = []
    for raw in answer_set.answers:
        item = dict(raw)
        if item["support_status"] in {
            "verified",
            "verified_with_limitations",
            "partially_supported",
        }:
            item["human_approval"] = f"approved_by_{approver_category}"
        elif item["support_status"] != "not_applicable":
            item.setdefault("reason_codes", [])
            reasons = item["reason_codes"]
            if isinstance(reasons, list):
                cast(list[object], reasons).append("TRUSTOPS_HUMAN_APPROVAL_MISSING")
        assert_trustops_public_artifact(item, source="trustops-approved-answer.json")
        approved.append(item)
    return AnswerSet(
        answers=approved,
        summary=answer_set.summary,
        reason_codes=answer_set.reason_codes,
    )


def _answer_for(requirement_id: str, version: str, link: EvidenceLink | None) -> AnswerDraft:
    if link is None:
        return AnswerDraft(
            answer_id=f"answer-{requirement_id}",
            requirement_id=requirement_id,
            requirement_version=version,
            support_status="unsupported",
            evidence_ids=[],
            evidence_hashes=[],
            verification_result="absent",
            freshness_bucket="absent",
            source_systems=[],
            limitations=[],
            reason_codes=["TRUSTOPS_EVIDENCE_ABSENT"],
        )
    status: AnswerSupportStatus
    if link.support_level == "covered":
        status = "verified"
    elif link.support_level == "limited":
        status = "verified_with_limitations"
    elif link.support_level == "stale":
        status = "stale"
    elif link.support_level == "conflicting":
        status = "conflicting"
    else:
        status = "unsupported"
    return AnswerDraft(
        answer_id=f"answer-{requirement_id}",
        requirement_id=requirement_id,
        requirement_version=version,
        support_status=status,
        evidence_ids=[link.evidence_id],
        evidence_hashes=[],
        verification_result=link.support_level,
        freshness_bucket=link.support_level,
        source_systems=["codetrials"],
        limitations=["deterministic_source_free_answer"],
        reason_codes=link.reason_codes,
    )
