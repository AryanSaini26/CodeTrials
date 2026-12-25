"""Stateful, deterministic fixture workflows used by the v5.1 CLI and pilot."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.exchange.common import hash_obj
from codetrials.identity.claims import ingest_fixture
from codetrials.memory_integrity.influence import (
    build_influence_receipt,
    build_influence_record,
    build_plan_memory_binding,
)
from codetrials.memory_integrity.objects import (
    OriginBinding,
    RetentionPolicy,
    ValidTime,
    build_memory_object,
)
from codetrials.memory_integrity.objects.schema import MemoryObject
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
from codetrials.memory_integrity.origins import build_origin_record
from codetrials.memory_integrity.repair import (
    ArtifactKind,
    DeletionStore,
    ForgettingRequest,
    InfluenceArtifact,
    MemoryRepairAction,
    MemoryRepairPlan,
    analyze_impact,
    build_repair_plan,
    build_repair_record,
    counterfactual_replay,
    execute_forgetting,
    recursive_quarantine,
    selective_rollback,
)
from codetrials.memory_integrity.retrieval import (
    CandidateMethod,
    ContextPack,
    MemoryRetrievalRequest,
    build_context_pack,
    evaluate_retrieval,
    generate_candidates,
)
from codetrials.memory_integrity.storage import MemoryWorkspace
from codetrials.memory_integrity.writes import (
    MemoryWriteEvaluation,
    MemoryWriteRequest,
    build_write_receipt,
    evaluate_write,
    normalize_write_request,
)

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
HASH_C = "sha256:" + "c" * 64
FIXTURE_TIME = "2026-08-01T12:00:01Z"


def load_json(path: Path) -> dict[str, object]:
    payload: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("fixture must be a JSON object")
    return cast("dict[str, object]", payload)


def expand_write_fixture(payload: dict[str, object]) -> dict[str, object]:
    if "origin" in payload:
        return payload
    identity = ingest_fixture({"agent_id": "memory-fixture", "claim_id": "memory-fixture"})
    origin = build_origin_record(
        identity_evidence=identity,
        origin_category="enterprise_repository",
        source_category=SourceCategory.ENTERPRISE_SYSTEM_OF_RECORD,
        actor_category="service_identity",
        trust_domain="fixture",
        observed_at=FIXTURE_TIME,
        limitations=("fixture_identity_only",),
    )
    return {
        "writer_id": "writer-fixture",
        "writer_identity_hash": HASH_A,
        "origin": origin.model_dump(mode="json"),
        "scope": ScopeBinding(scope_id="scope-fixture", tenant_id="tenant-fixture").model_dump(
            mode="json"
        ),
        "subject": SubjectBinding(
            subject_id="subject-repository",
            identity_evidence_hash=HASH_A,
            subject_category="repository",
        ).model_dump(mode="json"),
        "content_hash": str(payload.get("content_hash", HASH_B)),
        "memory_type": str(payload.get("memory_type", MemoryType.PROCEDURAL.value)),
        "source_channel": str(payload.get("source_channel", "system_of_record")),
        "requested_authority": str(
            payload.get("requested_authority", AuthorityClass.REVIEWED_PROCEDURE.value)
        ),
        "requested_influence": str(
            payload.get("requested_influence", InfluenceLevel.PLANNING_INPUT.value)
        ),
        "sensitivity_label": str(payload.get("sensitivity_label", SensitivityLabel.INTERNAL.value)),
        "purpose": str(payload.get("purpose", PurposeCategory.SOFTWARE_CHANGE_PLANNING.value)),
        "evidence_hashes": [HASH_C],
        "transaction_or_task_hash": HASH_A,
        "requested_at": str(payload.get("requested_at", FIXTURE_TIME)),
    }


def evaluate_and_store_write(workspace: MemoryWorkspace, source: Path) -> dict[str, object]:
    workspace.init()
    request = normalize_write_request(expand_write_fixture(load_json(source)))
    evaluation = evaluate_write(request)
    receipt = build_write_receipt(
        request=request, evaluation=evaluation, issued_at=request.requested_at
    )
    workspace.write_public_json("latest/write-request.json", request.model_dump(mode="json"))
    workspace.write_public_json("latest/write-evaluation.json", evaluation.model_dump(mode="json"))
    workspace.write_public_json("latest/write-receipt.json", receipt.model_dump(mode="json"))
    return receipt.model_dump(mode="json")


def commit_latest_write(workspace: MemoryWorkspace) -> MemoryObject:
    request = MemoryWriteRequest.model_validate_json(
        workspace.safe_child("latest/write-request.json").read_text(encoding="utf-8")
    )
    evaluation = MemoryWriteEvaluation.model_validate_json(
        workspace.safe_child("latest/write-evaluation.json").read_text(encoding="utf-8")
    )
    if evaluation.decision.value not in {
        "admit",
        "admit_non_authoritative",
        "supersede_existing",
    }:
        raise ValueError(
            f"write decision {evaluation.decision.value!r} is not commit-eligible"
        )
    memory = build_memory_object(
        scope=request.scope,
        subject=request.subject,
        memory_type=request.memory_type,
        origin=OriginBinding(
            origin_id=request.origin.origin_id,
            origin_category=request.origin.origin_category,
            identity_evidence_hash=request.origin.identity_evidence_hash,
        ),
        source_category=request.source_category,
        source_evidence_hash=request.evidence_hashes[0],
        content_hash=request.content_hash,
        authority_class=request.requested_authority,
        influence_level=request.requested_influence,
        sensitivity_label=request.sensitivity_label,
        purpose_restrictions=(request.purpose,),
        valid_time=ValidTime(valid_from=request.requested_at),
        recorded_time=request.requested_at,
        lifecycle_status=LifecycleStatus.ADMITTED,
        retention_policy=RetentionPolicy(policy="standard"),
        limitations=("fixture_commit_no_private_content", "truth_not_established"),
    )
    workspace.write_public_json("latest/memory-object.json", memory.model_dump(mode="json"))
    return memory


def latest_memory(workspace: MemoryWorkspace) -> MemoryObject:
    return MemoryObject.model_validate_json(
        workspace.safe_child("latest/memory-object.json").read_text(encoding="utf-8")
    )


def retrieval_request(payload: dict[str, object], purpose: str) -> MemoryRetrievalRequest:
    normalized_purpose = purpose.replace("-", "_")
    return MemoryRetrievalRequest(
        request_id="retrieval-" + hash_obj((payload, purpose))[:24],
        agent_id="agent-fixture",
        agent_identity_hash=HASH_A,
        sponsor_id="sponsor-fixture",
        sponsor_identity_hash=HASH_A,
        tenant_id="tenant-fixture",
        purpose=PurposeCategory(normalized_purpose),
        task_hash=HASH_A,
        proposed_action_category=str(payload.get("action", "software_change")),
        required_authority=AuthorityClass.SOURCE_BOUND_STATEMENT,
        required_influence=InfluenceLevel.PLANNING_INPUT,
        allowed_scope_ids=("scope-fixture",),
        sensitivity_allowance=SensitivityLabel.INTERNAL,
        requested_at="2026-08-01T12:10:00Z",
        transaction_or_plan_hash=HASH_B,
        policy_hash=HASH_C,
        max_context_items=8,
    )


def evaluate_and_store_retrieval(
    workspace: MemoryWorkspace, source: Path, purpose: str
) -> dict[str, object]:
    memory = latest_memory(workspace)
    request = retrieval_request(load_json(source), purpose)
    evaluation = evaluate_retrieval(
        request, generate_candidates((memory,), method=CandidateMethod.EXACT_LOOKUP)
    )
    workspace.write_public_json("latest/retrieval-request.json", request.model_dump(mode="json"))
    workspace.write_public_json(
        "latest/retrieval-evaluation.json", evaluation.model_dump(mode="json")
    )
    return evaluation.model_dump(mode="json")


def build_latest_context(workspace: MemoryWorkspace) -> ContextPack:
    from codetrials.memory_integrity.retrieval.guard import RetrievalEvaluation

    request = MemoryRetrievalRequest.model_validate_json(
        workspace.safe_child("latest/retrieval-request.json").read_text(encoding="utf-8")
    )
    evaluation = RetrievalEvaluation.model_validate_json(
        workspace.safe_child("latest/retrieval-evaluation.json").read_text(encoding="utf-8")
    )
    pack = build_context_pack(
        request=request, evaluation=evaluation, expires_at="2026-08-01T13:00:00Z"
    )
    workspace.write_public_json("latest/context-pack.json", pack.model_dump(mode="json"))
    return pack


def bind_latest_influence(workspace: MemoryWorkspace) -> dict[str, object]:
    pack = ContextPack.model_validate_json(
        workspace.safe_child("latest/context-pack.json").read_text(encoding="utf-8")
    )
    memory = latest_memory(workspace)
    context_hash = "sha256:" + hash_obj(pack.model_dump(mode="json"))
    binding = build_plan_memory_binding(
        transaction_plan_hash=HASH_A,
        context_pack_hash=context_hash,
        memory_policy_hash=pack.policy_hash,
        memory_assumption_hashes=(memory.digest(),),
        approval_hash=HASH_B,
        bound_at="2026-08-01T12:15:00Z",
    )
    record = build_influence_record(
        context_pack_hash=context_hash,
        agent_identity_hash=HASH_A,
        model_or_runtime_hash=HASH_B,
        task_hash=pack.task_hash,
        transaction_plan_hash=binding.transaction_plan_hash,
        operational_envelope_hash=HASH_C,
        action_hash="sha256:" + "d" * 64,
        included_memory_hashes=(memory.digest(),),
        result_category="plan_bound",
        observed_at="2026-08-01T12:15:00Z",
    )
    receipt = build_influence_receipt(record, issued_at="2026-08-01T12:15:01Z")
    workspace.write_public_json("latest/plan-memory-binding.json", binding.model_dump(mode="json"))
    workspace.write_public_json("latest/influence-record.json", record.model_dump(mode="json"))
    workspace.write_public_json("latest/influence-receipt.json", receipt.model_dump(mode="json"))
    return receipt.model_dump(mode="json")


def impact_for(workspace: MemoryWorkspace, memory_id: str):  # type: ignore[no-untyped-def]
    artifacts = (
        InfluenceArtifact(
            artifact_id="context-latest",
            artifact_hash=HASH_A,
            kind=ArtifactKind.CONTEXT_PACK,
            memory_dependencies=(memory_id,),
        ),
        InfluenceArtifact(
            artifact_id="plan-latest",
            artifact_hash=HASH_B,
            kind=ArtifactKind.TRANSACTION_PLAN,
            artifact_dependencies=("context-latest",),
        ),
        InfluenceArtifact(
            artifact_id="permit-latest",
            artifact_hash=HASH_C,
            kind=ArtifactKind.ACTION_PERMIT,
            artifact_dependencies=("plan-latest",),
        ),
    )
    analysis = analyze_impact((memory_id,), artifacts)
    workspace.write_public_json("latest/impact-analysis.json", analysis.model_dump(mode="json"))
    return analysis, artifacts


def build_latest_repair_plan(workspace: MemoryWorkspace, memory_id: str) -> MemoryRepairPlan:
    analysis, _ = impact_for(workspace, memory_id)
    plan = build_repair_plan(
        analysis=analysis,
        actions=(
            MemoryRepairAction.QUARANTINE,
            MemoryRepairAction.REMOVE_FROM_INDEXES,
            MemoryRepairAction.REISSUE_CONTEXT_PACKS,
        ),
        replacement_hashes=("sha256:" + "e" * 64,),
        created_at="2026-08-01T12:20:00Z",
    )
    workspace.write_public_json("latest/repair-plan.json", plan.model_dump(mode="json"))
    return plan


def execute_latest_repair(workspace: MemoryWorkspace, memory_id: str) -> dict[str, object]:
    analysis, artifacts = impact_for(workspace, memory_id)
    plan_path = workspace.safe_child("latest/repair-plan.json")
    plan = (
        MemoryRepairPlan.model_validate_json(plan_path.read_text(encoding="utf-8"))
        if plan_path.is_file()
        else build_latest_repair_plan(workspace, memory_id)
    )
    quarantine = recursive_quarantine(analysis, artifacts, occurred_at="2026-08-01T12:21:00Z")
    rollback = selective_rollback(
        all_memory_ids=(memory_id, "mem-unrelated"),
        affected_memory_ids=(memory_id,),
        changed_memory_ids=(memory_id,),
        replacement_hashes=plan.replacement_hashes,
    )
    replay = counterfactual_replay(
        before_context_hashes=(HASH_A, HASH_B),
        after_context_hashes=(HASH_B,),
        decision_before="allow",
        decision_after="block",
    )
    record = build_repair_record(
        plan=plan,
        quarantine=quarantine,
        rollback=rollback,
        replay=replay,
        issued_at="2026-08-01T12:22:00Z",
    )
    workspace.write_public_json("latest/repair-record.json", record.model_dump(mode="json"))
    return record.model_dump(mode="json")


def forgetting_request(memory: MemoryObject) -> ForgettingRequest:
    return ForgettingRequest(
        request_id="forget-" + hash_obj(memory.object_id)[:24],
        memory_id=memory.object_id,
        content_hash=memory.content_hash,
        requested_at="2026-08-01T12:30:00Z",
        authorization_hash=HASH_A,
    )


def execute_latest_forgetting(
    workspace: MemoryWorkspace, memory: MemoryObject
) -> dict[str, object]:
    request = forgetting_request(memory)
    store = DeletionStore({target: {memory.content_hash} for target in request.targets})
    record = execute_forgetting(request, store, issued_at="2026-08-01T12:31:00Z")
    workspace.write_public_json("latest/deletion-record.json", record.model_dump(mode="json"))
    return record.model_dump(mode="json")
