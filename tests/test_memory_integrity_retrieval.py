from __future__ import annotations

from codetrials.memory_integrity.objects import (
    OriginBinding,
    RetentionPolicy,
    ValidTime,
    build_memory_object,
)
from codetrials.memory_integrity.objects.scopes import ScopeBinding, SubjectBinding
from codetrials.memory_integrity.objects.types import (
    AuthorityClass,
    InfluenceLevel,
    LifecycleStatus,
    MemoryType,
    PurposeCategory,
    SensitivityLabel,
    SourceCategory,
)
from codetrials.memory_integrity.retrieval import (
    CandidateMethod,
    MemoryRetrievalRequest,
    build_context_pack,
    evaluate_retrieval,
    generate_candidates,
    verify_context_pack,
)

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64


def _memory(
    digit: str,
    *,
    tenant: str = "tenant-fixture",
    purpose: PurposeCategory = PurposeCategory.SOFTWARE_CHANGE_PLANNING,
    authority: AuthorityClass = AuthorityClass.REVIEWED_PROCEDURE,
    sensitivity: SensitivityLabel = SensitivityLabel.INTERNAL,
):  # type: ignore[no-untyped-def]
    return build_memory_object(
        scope=ScopeBinding(scope_id="scope-fixture", tenant_id=tenant),
        subject=SubjectBinding(
            subject_id="subject-agent",
            identity_evidence_hash=HASH_A,
            subject_category="coding_agent",
        ),
        memory_type=MemoryType.PROCEDURAL,
        origin=OriginBinding(
            origin_id="origin-" + digit * 16,
            origin_category="fixture",
            identity_evidence_hash=HASH_A,
        ),
        source_category=SourceCategory.HUMAN_DIRECT_STATEMENT,
        source_evidence_hash=HASH_A,
        content_hash="sha256:" + digit * 64,
        authority_class=authority,
        influence_level=InfluenceLevel.PLANNING_INPUT,
        sensitivity_label=sensitivity,
        purpose_restrictions=(purpose,),
        valid_time=ValidTime(valid_from="2026-08-01T12:00:00Z"),
        recorded_time="2026-08-01T12:00:01Z",
        lifecycle_status=LifecycleStatus.ADMITTED,
        retention_policy=RetentionPolicy(policy="standard"),
        limitations=("truth_not_established",),
    )


def _request(max_items: int = 8) -> MemoryRetrievalRequest:
    return MemoryRetrievalRequest(
        request_id="retrieval-fixture",
        agent_id="agent-fixture",
        agent_identity_hash=HASH_A,
        sponsor_id="sponsor-fixture",
        sponsor_identity_hash=HASH_A,
        tenant_id="tenant-fixture",
        purpose=PurposeCategory.SOFTWARE_CHANGE_PLANNING,
        task_hash=HASH_A,
        proposed_action_category="software_change",
        required_authority=AuthorityClass.SOURCE_BOUND_STATEMENT,
        required_influence=InfluenceLevel.PLANNING_INPUT,
        allowed_scope_ids=("scope-fixture",),
        sensitivity_allowance=SensitivityLabel.INTERNAL,
        requested_at="2026-08-01T12:30:00Z",
        transaction_or_plan_hash=HASH_B,
        policy_hash=HASH_A,
        max_context_items=max_items,
    )


def test_candidate_similarity_ranks_but_cannot_override_authority_or_tenant() -> None:
    allowed = _memory("1")
    weak = _memory("2", authority=AuthorityClass.UNTRUSTED_OBSERVATION)
    foreign = _memory("3", tenant="tenant-foreign")
    candidates = generate_candidates(
        (allowed, weak, foreign),
        method=CandidateMethod.VECTOR_SIMILARITY,
        relevance_scores={
            allowed.object_id: 0.2,
            weak.object_id: 1.0,
            foreign.object_id: 0.9,
        },
    )
    evaluation = evaluate_retrieval(_request(), candidates)
    assert tuple(item.memory_id for item in evaluation.included) == (allowed.object_id,)
    assert evaluation.excluded_category_counts["MEMORY_INFLUENCE_INSUFFICIENT"] == 1
    assert evaluation.excluded_category_counts["MEMORY_TENANT_MISMATCH"] == 1


def test_purpose_sensitivity_temporal_and_conflict_filters_fail_closed() -> None:
    wrong_purpose = _memory("1", purpose=PurposeCategory.AUDIT)
    restricted = _memory("2", sensitivity=SensitivityLabel.RESTRICTED)
    conflicted = _memory("3")
    candidates = generate_candidates(
        (wrong_purpose, restricted, conflicted), method=CandidateMethod.EXACT_LOOKUP
    )
    evaluation = evaluate_retrieval(
        _request(), candidates, conflicted_memory_ids=frozenset({conflicted.object_id})
    )
    assert evaluation.decision == "deny"
    assert evaluation.included == ()
    assert len(evaluation.private_exclusions) == 3
    assert "MEMORY_CONTRADICTION_UNRESOLVED" in evaluation.excluded_category_counts


def test_least_context_and_context_pack_exclude_private_explanations() -> None:
    first, second = _memory("1"), _memory("2")
    candidates = generate_candidates(
        (first, second),
        method=CandidateMethod.VECTOR_SIMILARITY,
        relevance_scores={first.object_id: 0.8, second.object_id: 0.9},
    )
    request = _request(max_items=1)
    evaluation = evaluate_retrieval(request, candidates)
    assert evaluation.minimized
    assert evaluation.included[0].memory_id == second.object_id
    pack = build_context_pack(
        request=request,
        evaluation=evaluation,
        expires_at="2026-08-01T13:00:00Z",
    )
    assert verify_context_pack(pack, at="2026-08-01T12:45:00Z")
    assert not verify_context_pack(pack, at="2026-08-01T13:00:00Z")
    serialized = pack.model_dump_json()
    assert first.object_id not in serialized
    assert "private_exclusions" not in serialized
    assert pack.excluded_category_counts["least_context_minimized"] == 1


def test_context_pack_tampering_fails_offline_verification() -> None:
    memory = _memory("1")
    request = _request()
    evaluation = evaluate_retrieval(
        request, generate_candidates((memory,), method=CandidateMethod.EXACT_LOOKUP)
    )
    pack = build_context_pack(
        request=request,
        evaluation=evaluation,
        expires_at="2026-08-01T13:00:00Z",
    )
    assert verify_context_pack(pack)
    assert not verify_context_pack(pack.model_copy(update={"signature": "fixture:bad"}))
