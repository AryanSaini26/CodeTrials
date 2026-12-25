"""Memory Retrieval Request v1 and authority-neutral candidate generation."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.memory_integrity.objects.schema import MemoryObject
from codetrials.memory_integrity.objects.types import (
    AuthorityClass,
    InfluenceLevel,
    PurposeCategory,
    SensitivityLabel,
)


class CandidateMethod(StrEnum):
    EXACT_LOOKUP = "exact_lookup"
    VECTOR_SIMILARITY = "vector_similarity"
    KEYWORD_SEARCH = "keyword_search"
    GRAPH_TRAVERSAL = "graph_traversal"
    TEMPORAL_SEARCH = "temporal_search"
    CAUSAL_SEARCH = "causal_search"


class MemoryRetrievalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-retrieval-request.v1"
    artifact_type: str = "memory_retrieval_request"
    request_id: str
    agent_id: str
    agent_identity_hash: str
    sponsor_id: str
    sponsor_identity_hash: str
    tenant_id: str
    purpose: PurposeCategory
    task_hash: str
    proposed_action_category: str
    required_authority: AuthorityClass
    required_influence: InfluenceLevel
    allowed_scope_ids: tuple[str, ...] = Field(min_length=1)
    sensitivity_allowance: SensitivityLabel
    requested_at: str
    transaction_or_plan_hash: str
    policy_hash: str
    max_context_items: int = Field(default=8, ge=1, le=100)

    def request_hash(self) -> str:
        return "sha256:" + hash_obj(self.model_dump(mode="json"))


class MemoryCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    memory: MemoryObject
    method: CandidateMethod
    relevance_score: float = Field(ge=0.0, le=1.0)
    candidate_hash: str


def generate_candidates(
    memories: tuple[MemoryObject, ...],
    *,
    method: CandidateMethod,
    relevance_scores: dict[str, float] | None = None,
) -> tuple[MemoryCandidate, ...]:
    scores = relevance_scores or {}
    candidates = (
        MemoryCandidate(
            memory=memory,
            method=method,
            relevance_score=scores.get(
                memory.object_id,
                1.0 if method is CandidateMethod.EXACT_LOOKUP else 0.5,
            ),
            candidate_hash="sha256:"
            + hash_obj(
                {
                    "memory_id": memory.object_id,
                    "method": method.value,
                    "memory_hash": memory.digest(),
                }
            ),
        )
        for memory in memories
    )
    return tuple(
        sorted(candidates, key=lambda item: (-item.relevance_score, item.memory.object_id))
    )
