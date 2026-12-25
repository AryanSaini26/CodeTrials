"""Deterministic scope, purpose, authority, temporal, and flow Retrieval Guard."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from codetrials.memory_integrity.authority.lattice import authority_at_least
from codetrials.memory_integrity.objects.types import InfluenceLevel, SensitivityLabel
from codetrials.memory_integrity.retrieval.models import (
    MemoryCandidate,
    MemoryRetrievalRequest,
)
from codetrials.memory_integrity.temporal.appraisal import (
    RetrievalMode,
    TemporalDecision,
    evaluate_temporal,
)

_INFLUENCE_ORDER = {item: index for index, item in enumerate(InfluenceLevel)}
_SENSITIVITY_ORDER = {item: index for index, item in enumerate(SensitivityLabel)}


class EligibleCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    memory_id: str
    memory_hash: str
    candidate_hash: str
    authority_class: str
    influence_level: str
    validity: str
    relevance_score: float


class PrivateExclusion(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    memory_id: str
    reason_codes: tuple[str, ...]


class RetrievalEvaluation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    request_id: str
    request_hash: str
    included: tuple[EligibleCandidate, ...]
    private_exclusions: tuple[PrivateExclusion, ...]
    excluded_category_counts: dict[str, int]
    minimized: bool
    decision: str
    reason_codes: tuple[str, ...]


def _candidate_reasons(
    request: MemoryRetrievalRequest,
    candidate: MemoryCandidate,
    *,
    conflicted_memory_ids: frozenset[str],
) -> tuple[tuple[str, ...], TemporalDecision]:
    memory = candidate.memory
    reasons: list[str] = []
    if memory.scope.tenant_id != request.tenant_id:
        reasons.append("MEMORY_TENANT_MISMATCH")
    if memory.scope.scope_id not in request.allowed_scope_ids:
        reasons.append("MEMORY_SCOPE_MISMATCH")
    if request.purpose not in memory.purpose_restrictions:
        reasons.append("MEMORY_PURPOSE_MISMATCH")
    if not authority_at_least(memory.authority_class, request.required_authority):
        reasons.append("MEMORY_INFLUENCE_INSUFFICIENT")
    if _INFLUENCE_ORDER[memory.influence_level] < _INFLUENCE_ORDER[request.required_influence]:
        reasons.append("MEMORY_INFLUENCE_INSUFFICIENT")
    temporal = evaluate_temporal(
        memory, at=request.requested_at, mode=RetrievalMode.CURRENT
    )
    reasons.extend(temporal.reason_codes)
    if memory.object_id in conflicted_memory_ids:
        reasons.append("MEMORY_CONTRADICTION_UNRESOLVED")
    if (
        _SENSITIVITY_ORDER[memory.sensitivity_label]
        > _SENSITIVITY_ORDER[request.sensitivity_allowance]
    ):
        reasons.append("MEMORY_SENSITIVITY_MISMATCH")
    return tuple(dict.fromkeys(reasons)), temporal


def evaluate_retrieval(
    request: MemoryRetrievalRequest,
    candidates: tuple[MemoryCandidate, ...],
    *,
    conflicted_memory_ids: frozenset[str] = frozenset(),
) -> RetrievalEvaluation:
    eligible: list[EligibleCandidate] = []
    excluded: list[PrivateExclusion] = []
    counts: dict[str, int] = {}
    for candidate in candidates:
        reasons, temporal = _candidate_reasons(
            request, candidate, conflicted_memory_ids=conflicted_memory_ids
        )
        if reasons:
            excluded.append(
                PrivateExclusion(
                    memory_id=candidate.memory.object_id, reason_codes=reasons
                )
            )
            for reason in reasons:
                counts[reason] = counts.get(reason, 0) + 1
            continue
        eligible.append(
            EligibleCandidate(
                memory_id=candidate.memory.object_id,
                memory_hash=candidate.memory.digest(),
                candidate_hash=candidate.candidate_hash,
                authority_class=candidate.memory.authority_class.value,
                influence_level=candidate.memory.influence_level.value,
                validity=temporal.validity,
                relevance_score=candidate.relevance_score,
            )
        )
    selected = tuple(eligible[: request.max_context_items])
    for candidate in eligible[request.max_context_items :]:
        excluded.append(
            PrivateExclusion(
                memory_id=candidate.memory_id,
                reason_codes=("MEMORY_CONTEXT_AUTHORITY_FLOOR",),
            )
        )
        counts["least_context_minimized"] = counts.get("least_context_minimized", 0) + 1
    return RetrievalEvaluation(
        request_id=request.request_id,
        request_hash=request.request_hash(),
        included=selected,
        private_exclusions=tuple(excluded),
        excluded_category_counts=dict(sorted(counts.items())),
        minimized=len(eligible) > len(selected),
        decision="allow" if selected else "deny",
        reason_codes=() if selected else ("MEMORY_RETRIEVAL_DENIED",),
    )
