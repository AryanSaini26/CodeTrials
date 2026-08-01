from __future__ import annotations

from pydantic import ValidationError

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
from codetrials.memory_integrity.temporal import (
    RetrievalMode,
    build_contradiction_set,
    build_temporal_appraisal,
    evaluate_supersession,
    evaluate_temporal,
    explain_temporal_conflict,
    verify_temporal_appraisal,
)
from codetrials.memory_integrity.temporal.policy import FRESHNESS_POLICY

HASH_A = "sha256:" + "a" * 64


def _memory(
    *,
    content: str,
    recorded: str = "2026-08-01T12:00:01Z",
    authority: AuthorityClass = AuthorityClass.SOURCE_BOUND_STATEMENT,
    lifecycle: LifecycleStatus = LifecycleStatus.ADMITTED,
    superseded_at: str | None = None,
):  # type: ignore[no-untyped-def]
    return build_memory_object(
        scope=ScopeBinding(scope_id="scope-fixture", tenant_id="tenant-fixture"),
        subject=SubjectBinding(
            subject_id="subject-agent",
            identity_evidence_hash=HASH_A,
            subject_category="coding_agent",
        ),
        memory_type=MemoryType.SYSTEM_STATE,
        origin=OriginBinding(
            origin_id="origin-" + "1" * 16,
            origin_category="fixture",
            identity_evidence_hash=HASH_A,
        ),
        source_category=SourceCategory.ENTERPRISE_SYSTEM_OF_RECORD,
        source_evidence_hash=HASH_A,
        content_hash="sha256:" + content * 64,
        authority_class=authority,
        influence_level=(
            InfluenceLevel.PROHIBITED
            if lifecycle is LifecycleStatus.SUPERSEDED
            else InfluenceLevel.RETRIEVAL_REFERENCE
        ),
        sensitivity_label=SensitivityLabel.INTERNAL,
        purpose_restrictions=(PurposeCategory.SOFTWARE_CHANGE_PLANNING,),
        valid_time=ValidTime(
            valid_from="2026-08-01T12:00:00Z",
            valid_until="2026-08-02T12:00:00Z",
        ),
        recorded_time=recorded,
        superseded_at=superseded_at,
        lifecycle_status=lifecycle,
        retention_policy=RetentionPolicy(policy="standard"),
        limitations=("truth_not_established",),
    )


def test_bitemporal_fields_current_historical_and_as_of_semantics() -> None:
    memory = _memory(content="a")
    assert evaluate_temporal(
        memory, at="2026-08-01T12:30:00Z", mode=RetrievalMode.CURRENT
    ).eligible
    future = evaluate_temporal(
        memory, at="2026-08-01T11:00:00Z", mode=RetrievalMode.AS_OF
    )
    assert not future.eligible
    assert "MEMORY_NOT_YET_VALID" in future.reason_codes
    historical = evaluate_temporal(
        memory, at="2027-08-01T12:00:00Z", mode=RetrievalMode.HISTORICAL
    )
    assert historical.eligible
    assert historical.validity == "expired"
    assert len(FRESHNESS_POLICY) == len(MemoryType)


def test_supersession_requires_newer_same_binding_and_sufficient_authority() -> None:
    old = _memory(content="a")
    new = _memory(
        content="b",
        recorded="2026-08-01T12:05:00Z",
        authority=AuthorityClass.SYSTEM_OF_RECORD_FACT,
    )
    assert evaluate_supersession(old, new).decision == "supersede"
    weak = _memory(
        content="c",
        recorded="2026-08-01T12:06:00Z",
        authority=AuthorityClass.UNTRUSTED_OBSERVATION,
    )
    assert evaluate_supersession(old, weak).decision == "deny"


def test_contradictions_are_explicit_and_similarity_cannot_resolve() -> None:
    contradiction = build_contradiction_set(
        (_memory(content="a"), _memory(content="b", recorded="2026-08-01T12:05:00Z"))
    )
    assert contradiction.status == "unresolved"
    assert not contradiction.automatic_resolution_allowed
    explanation = explain_temporal_conflict(contradiction)
    assert "Embedding similarity" in explanation
    assert "last-write-wins" in explanation


def test_superseded_lifecycle_requires_timestamp_and_signed_appraisal_detects_tamper() -> None:
    try:
        _memory(content="a", lifecycle=LifecycleStatus.SUPERSEDED)
    except ValidationError as exc:
        assert "superseded_at" in str(exc)
    else:
        raise AssertionError("superseded object without timestamp was accepted")
    memory = _memory(content="a")
    appraisal = build_temporal_appraisal(
        memory=memory,
        at="2026-08-01T12:30:00Z",
        contradiction_ids=("contradiction-fixture",),
    )
    assert verify_temporal_appraisal(appraisal)
    assert not verify_temporal_appraisal(
        appraisal.model_copy(update={"signature": "fixture:bad"})
    )
