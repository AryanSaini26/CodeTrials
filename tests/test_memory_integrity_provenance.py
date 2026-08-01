from __future__ import annotations

from codetrials.exchange.common import hash_obj
from codetrials.identity.claims import ingest_fixture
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
from codetrials.memory_integrity.origins import build_origin_record, verify_origin_record
from codetrials.memory_integrity.provenance import (
    MemoryEventLedger,
    MemoryEventType,
    append_event,
    build_provenance_bundle,
    build_provenance_graph,
    provenance_completeness,
    verify_event_ledger,
    verify_provenance_bundle,
)
from codetrials.memory_integrity.provenance.graph import verify_provenance_graph
from codetrials.memory_integrity.provenance.interoperability import (
    export_w3c_prov,
    import_w3c_prov,
    to_openlineage_event,
)

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64


def _origin_and_memory(*, missing_parent: bool = False):  # type: ignore[no-untyped-def]
    identity = ingest_fixture(
        {"agent_id": "fixture-agent", "claim_id": "fixture", "signature": "verified"}
    )
    origin = build_origin_record(
        identity_evidence=identity,
        origin_category="coding_agent",
        source_category=SourceCategory.AGENT_OUTPUT,
        actor_category="coding_agent",
        trust_domain="fixture",
        observed_at="2026-08-01T12:00:00Z",
        limitations=("fixture_only",),
    )
    memory = build_memory_object(
        scope=ScopeBinding(scope_id="scope-fixture", tenant_id="tenant-fixture"),
        subject=SubjectBinding(
            subject_id="subject-agent",
            identity_evidence_hash=origin.identity_evidence_hash,
            subject_category="coding_agent",
        ),
        memory_type=MemoryType.SEMANTIC,
        origin=OriginBinding(
            origin_id=origin.origin_id,
            origin_category=origin.origin_category,
            identity_evidence_hash=origin.identity_evidence_hash,
        ),
        source_category=origin.source_category,
        source_evidence_hash=HASH_A,
        content_hash=HASH_B,
        authority_class=AuthorityClass.SOURCE_BOUND_STATEMENT,
        influence_level=InfluenceLevel.RETRIEVAL_REFERENCE,
        sensitivity_label=SensitivityLabel.INTERNAL,
        purpose_restrictions=(PurposeCategory.SOFTWARE_CHANGE_PLANNING,),
        valid_time=ValidTime(valid_from="2026-08-01T12:00:00Z"),
        recorded_time="2026-08-01T12:00:01Z",
        lifecycle_status=LifecycleStatus.ADMITTED,
        derivation_references=("mem-" + "f" * 24,) if missing_parent else (),
        retention_policy=RetentionPolicy(policy="standard"),
        limitations=("truth_not_established",),
    )
    return origin, memory


def test_origin_record_binds_existing_identity_evidence_without_copying_it() -> None:
    origin, _ = _origin_and_memory()
    assert verify_origin_record(origin)
    assert origin.identity_evidence_hash.startswith("sha256:")
    serialized = origin.model_dump_json()
    assert "fixture-agent" not in serialized
    assert "claims" not in serialized


def test_event_ledger_is_append_only_hash_chained_and_detects_tampering() -> None:
    origin, memory = _origin_and_memory()
    ledger = append_event(
        MemoryEventLedger(),
        event_type=MemoryEventType.WRITE_PROPOSED,
        occurred_at="2026-08-01T12:00:00Z",
        memory_id=memory.object_id,
        actor_origin_id=origin.origin_id,
    )
    ledger = append_event(
        ledger,
        event_type=MemoryEventType.WRITE_ADMITTED,
        occurred_at="2026-08-01T12:00:01Z",
        memory_id=memory.object_id,
        actor_origin_id=origin.origin_id,
        related_hashes=(memory.content_hash,),
    )
    assert verify_event_ledger(ledger)
    assert len(MemoryEventType) == 12
    tampered_event = ledger.events[0].model_copy(update={"memory_id": "mem-" + "0" * 24})
    tampered = ledger.model_copy(update={"events": (tampered_event, ledger.events[1])})
    assert not verify_event_ledger(tampered)


def test_graph_relationships_completeness_and_interoperability_round_trip() -> None:
    origin, memory = _origin_and_memory()
    graph = build_provenance_graph((memory,), (origin,))
    assert verify_provenance_graph(graph)
    assert provenance_completeness(graph).status == "complete"
    projection = export_w3c_prov(graph)
    imported = import_w3c_prov(projection)
    assert imported == graph
    _, incomplete_memory = _origin_and_memory(missing_parent=True)
    incomplete = build_provenance_graph((incomplete_memory,), (origin,))
    assert provenance_completeness(incomplete).reason_codes == (
        "MEMORY_PROVENANCE_INCOMPLETE",
    )


def test_openlineage_projection_and_signed_bundle_verify_offline() -> None:
    origin, memory = _origin_and_memory()
    ledger = append_event(
        MemoryEventLedger(),
        event_type=MemoryEventType.WRITE_ADMITTED,
        occurred_at="2026-08-01T12:00:01Z",
        memory_id=memory.object_id,
        actor_origin_id=origin.origin_id,
        related_hashes=(hash_obj(memory.model_dump(mode="json")),),
    )
    projection = to_openlineage_event(ledger.events[0])
    assert projection["eventType"] == "COMPLETE"
    assert projection["schemaURL"] == "https://openlineage.io/spec/2-0-2/OpenLineage.json"
    graph = build_provenance_graph((memory,), (origin,))
    bundle = build_provenance_bundle(
        memories=(memory,), origins=(origin,), event_ledger=ledger, graph=graph
    )
    assert verify_provenance_bundle(bundle)
    assert not verify_provenance_bundle(bundle.model_copy(update={"signature": "fixture:bad"}))
