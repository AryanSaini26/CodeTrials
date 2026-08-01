from __future__ import annotations

from codetrials.memory_integrity.authority import (
    ApproverClass,
    AuthorityElevationRequest,
    InfluencePermission,
    SourceWitness,
    StoragePermission,
    TransformationKind,
    build_authority_transition,
    derive_authority,
    detect_trusted_tool_echo,
    evaluate_corroboration,
    evaluate_elevation,
    group_sybil_sources,
    minimum_authority,
    permissions_for,
    verify_authority_transition,
)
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

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64


def _memory(authority: AuthorityClass, origin_digit: str):  # type: ignore[no-untyped-def]
    return build_memory_object(
        scope=ScopeBinding(scope_id="scope-fixture", tenant_id="tenant-fixture"),
        subject=SubjectBinding(
            subject_id="subject-agent",
            identity_evidence_hash=HASH_A,
            subject_category="coding_agent",
        ),
        memory_type=MemoryType.SEMANTIC,
        origin=OriginBinding(
            origin_id="origin-" + origin_digit * 16,
            origin_category="fixture",
            identity_evidence_hash=HASH_A,
        ),
        source_category=SourceCategory.AGENT_OUTPUT,
        source_evidence_hash=HASH_A,
        content_hash=HASH_B,
        authority_class=authority,
        influence_level=(
            InfluenceLevel.STORAGE_ONLY
            if authority is AuthorityClass.UNTRUSTED_OBSERVATION
            else InfluenceLevel.RETRIEVAL_REFERENCE
        ),
        sensitivity_label=SensitivityLabel.INTERNAL,
        purpose_restrictions=(PurposeCategory.SOFTWARE_CHANGE_PLANNING,),
        valid_time=ValidTime(valid_from="2026-08-01T12:00:00Z"),
        recorded_time="2026-08-01T12:00:01Z",
        lifecycle_status=LifecycleStatus.ADMITTED,
        retention_policy=RetentionPolicy(policy="standard"),
        limitations=("truth_not_established",),
    )


def test_lattice_propagation_blocks_summary_authority_laundering() -> None:
    untrusted = _memory(AuthorityClass.UNTRUSTED_OBSERVATION, "1")
    trusted = _memory(AuthorityClass.SYSTEM_OF_RECORD_FACT, "2")
    assert minimum_authority(
        (untrusted.authority_class, trusted.authority_class)
    ) is AuthorityClass.UNTRUSTED_OBSERVATION
    result = derive_authority(
        dependencies=(untrusted, trusted),
        requested_authority=AuthorityClass.REVIEWED_PROCEDURE,
        transformation=TransformationKind.SUMMARIZATION,
        producer_origin_id="origin-" + "3" * 16,
    )
    assert result.effective_authority is AuthorityClass.UNTRUSTED_OBSERVATION
    assert result.authority_elevation_blocked
    assert "MEMORY_AUTHORITY_LAUNDERING" in result.reason_codes
    assert result.preserved_origin_ids == tuple(
        sorted((untrusted.origin.origin_id, trusted.origin.origin_id))
    )


def test_storage_is_separate_from_influence_and_echoes_remain_untrusted() -> None:
    permissions = permissions_for(AuthorityClass.UNTRUSTED_OBSERVATION)
    assert permissions.storage is StoragePermission.QUARANTINE
    assert permissions.influence is InfluencePermission.DENY
    assert detect_trusted_tool_echo(
        claimed_tool_authority=AuthorityClass.SYSTEM_OF_RECORD_FACT,
        upstream_authorities=(AuthorityClass.UNTRUSTED_OBSERVATION,),
    )
    memory = _memory(AuthorityClass.UNTRUSTED_OBSERVATION, "1")
    echo = derive_authority(
        dependencies=(memory,),
        requested_authority=AuthorityClass.SYSTEM_OF_RECORD_FACT,
        transformation=TransformationKind.TRUSTED_TOOL_ECHO,
        producer_origin_id="origin-" + "4" * 16,
    )
    assert echo.trusted_tool_echo_detected
    assert echo.preserved_origin_ids == (memory.origin.origin_id,)


def test_corroboration_rejects_self_same_group_same_org_and_cycles() -> None:
    target = "origin-" + "1" * 16
    witnesses = (
        SourceWitness(
            origin_id=target,
            organization_group_hash=HASH_A,
            independence_group_hash=HASH_A,
            verified=True,
        ),
        SourceWitness(
            origin_id="origin-" + "2" * 16,
            organization_group_hash=HASH_A,
            independence_group_hash=HASH_B,
            verified=True,
        ),
        SourceWitness(
            origin_id="origin-" + "3" * 16,
            organization_group_hash=HASH_A,
            independence_group_hash="sha256:" + "c" * 64,
            verified=True,
        ),
        SourceWitness(
            origin_id="origin-" + "4" * 16,
            organization_group_hash="sha256:" + "d" * 64,
            independence_group_hash="sha256:" + "e" * 64,
            verified=True,
            ancestor_origin_ids=(target,),
        ),
    )
    result = evaluate_corroboration(target_origin_id=target, witnesses=witnesses)
    assert result.status == "insufficient"
    assert result.qualifying_origin_ids == ("origin-" + "2" * 16,)
    assert len(group_sybil_sources(witnesses)) == 4
    independent = SourceWitness(
        origin_id="origin-" + "5" * 16,
        organization_group_hash="sha256:" + "f" * 64,
        independence_group_hash="sha256:" + "0" * 64,
        verified=True,
    )
    assert evaluate_corroboration(
        target_origin_id=target, witnesses=(*witnesses, independent)
    ).status == "corroborated"


def test_controlled_elevation_and_signed_transition_verify_offline() -> None:
    request = AuthorityElevationRequest(
        memory_id="mem-" + "1" * 24,
        current_authority=AuthorityClass.SOURCE_BOUND_STATEMENT,
        requested_authority=AuthorityClass.REVIEWED_PROCEDURE,
        approver_class=ApproverClass.NAMED_HUMAN_ROLE,
        approver_role_hash=HASH_A,
        evidence_hash=HASH_B,
        reason_code="human_reviewed_procedure",
    )
    decision = evaluate_elevation(request)
    assert decision.decision == "approved"
    denied = request.model_copy(
        update={"approver_class": ApproverClass.CONFIGURED_MULTI_SOURCE_RULE}
    )
    assert evaluate_elevation(denied).decision == "denied"
    record = build_authority_transition(
        transition_id="authority-transition-fixture",
        memory_id=request.memory_id,
        previous_authority=request.current_authority,
        new_authority=decision.effective_authority,
        transition_type="controlled_elevation",
        dependency_ids=(request.memory_id,),
        preserved_origin_ids=("origin-" + "1" * 16,),
        approver_class=request.approver_class,
        approver_role_hash=request.approver_role_hash,
        evidence_hash=request.evidence_hash,
        occurred_at="2026-08-01T12:05:00Z",
        reason_codes=(request.reason_code,),
    )
    assert verify_authority_transition(record)
    assert not verify_authority_transition(
        record.model_copy(update={"new_authority": AuthorityClass.ACTION_ELIGIBLE_FACT})
    )
