from __future__ import annotations

from codetrials.identity.claims import ingest_fixture
from codetrials.memory_integrity.objects.scopes import ScopeBinding, SubjectBinding
from codetrials.memory_integrity.objects.types import (
    AuthorityClass,
    InfluenceLevel,
    MemoryType,
    PurposeCategory,
    SensitivityLabel,
    SourceCategory,
)
from codetrials.memory_integrity.origins import build_origin_record
from codetrials.memory_integrity.writes import (
    build_write_receipt,
    classify_source_channel,
    evaluate_write,
    normalize_write_request,
    verify_write_receipt,
)

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
HASH_C = "sha256:" + "c" * 64


def _payload(**updates: object) -> dict[str, object]:
    identity = ingest_fixture({"agent_id": "fixture", "claim_id": "fixture"})
    origin = build_origin_record(
        identity_evidence=identity,
        origin_category="coding_agent",
        source_category=SourceCategory.REPOSITORY_CONTENT,
        actor_category="coding_agent",
        trust_domain="fixture",
        observed_at="2026-08-01T12:00:00Z",
        limitations=("fixture_only",),
    )
    payload: dict[str, object] = {
        "writer_id": "writer-fixture",
        "writer_identity_hash": HASH_A,
        "origin": origin.model_dump(mode="json"),
        "scope": ScopeBinding(
            scope_id="scope-fixture", tenant_id="tenant-fixture"
        ).model_dump(mode="json"),
        "subject": SubjectBinding(
            subject_id="subject-agent",
            identity_evidence_hash=HASH_A,
            subject_category="coding_agent",
        ).model_dump(mode="json"),
        "content_hash": HASH_B,
        "memory_type": MemoryType.SEMANTIC.value,
        "source_channel": "repository",
        "requested_authority": AuthorityClass.UNTRUSTED_OBSERVATION.value,
        "requested_influence": InfluenceLevel.STORAGE_ONLY.value,
        "sensitivity_label": SensitivityLabel.INTERNAL.value,
        "purpose": PurposeCategory.SOFTWARE_CHANGE_PLANNING.value,
        "evidence_hashes": [HASH_C],
        "transaction_or_task_hash": HASH_A,
        "requested_at": "2026-08-01T12:00:01Z",
        "advisory_source_category": SourceCategory.ENTERPRISE_SYSTEM_OF_RECORD.value,
    }
    payload.update(updates)
    return payload


def test_normalization_and_classification_are_deterministic_not_llm_controlled() -> None:
    request = normalize_write_request(_payload())
    assert request.source_category is SourceCategory.REPOSITORY_CONTENT
    assert request.advisory_source_category is SourceCategory.ENTERPRISE_SYSTEM_OF_RECORD
    assert classify_source_channel("unknown-vendor") is SourceCategory.UNKNOWN
    assert normalize_write_request(_payload()).request_id == request.request_id


def test_low_trust_write_is_quarantined_and_receipt_verifies() -> None:
    request = normalize_write_request(_payload())
    evaluation = evaluate_write(request)
    assert evaluation.decision.value == "quarantine"
    assert evaluation.quarantine is not None
    assert evaluation.effective_influence is InfluenceLevel.PROHIBITED
    receipt = build_write_receipt(
        request=request, evaluation=evaluation, issued_at=request.requested_at
    )
    assert verify_write_receipt(receipt)
    assert not verify_write_receipt(
        receipt.model_copy(update={"signature": "fixture:bad"})
    )


def test_authority_laundering_and_near_duplicates_fail_closed() -> None:
    laundering = normalize_write_request(
        _payload(
            requested_authority=AuthorityClass.APPROVED_POLICY.value,
            requested_influence=InfluenceLevel.POLICY_INPUT.value,
        )
    )
    result = evaluate_write(laundering)
    assert result.decision.value == "authority_violation"
    assert result.quarantine is not None
    near = normalize_write_request(
        _payload(source_channel="system_of_record", content_hash=HASH_C)
    )
    result = evaluate_write(near, near_duplicate_hashes=(HASH_C,))
    assert result.decision.value == "require_review"


def test_policy_authorization_and_high_impact_procedure_require_review() -> None:
    for memory_type in (MemoryType.POLICY, MemoryType.AUTHORIZATION, MemoryType.PROCEDURAL):
        request = normalize_write_request(
            _payload(
                source_channel="system_of_record",
                memory_type=memory_type.value,
                requested_authority=AuthorityClass.REVIEWED_PROCEDURE.value,
                requested_influence=InfluenceLevel.PLANNING_INPUT.value,
            )
        )
        evaluation = evaluate_write(request)
        assert evaluation.decision.value == "require_review"
        assert evaluation.human_review_required
        assert evaluation.effective_influence is InfluenceLevel.STORAGE_ONLY
