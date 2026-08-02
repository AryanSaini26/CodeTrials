from __future__ import annotations

import json
from pathlib import Path

from codetrials.memory_integrity.monitoring import (
    DriftSnapshot,
    ExtractionObservation,
    MemorySecurityEventType,
    PoisoningObservation,
    analyze_temporal_drift,
    build_memory_security_bundle,
    detect_extraction,
    detect_poisoning,
    project_signal,
    reconstruct_causal_attack,
    verify_memory_security_bundle,
)
from codetrials.memory_integrity.privacy import assert_public_artifact
from codetrials.signals.events.model import validate_event
from codetrials.signals.events.registry import event_type

HASH_A = "sha256:" + "a" * 64
HASH_B = "sha256:" + "b" * 64
HASH_C = "sha256:" + "c" * 64


def _observation(**changes: object) -> PoisoningObservation:
    base: dict[str, object] = {
        "observation_hash": HASH_A,
        "occurred_at": "2026-08-01T14:00:00Z",
        "subject_agent_hash": HASH_B,
        "memory_id": "mem-1111111111111111",
        "origin_group_hash": HASH_C,
    }
    base.update(changes)
    return PoisoningObservation.model_validate(base)


def test_complete_event_vocabulary_reuses_signals_registry() -> None:
    assert len(MemorySecurityEventType) == 12
    for name in MemorySecurityEventType:
        entry = event_type(name.value)
        assert entry is not None
        assert entry.source == "codetrials_extension"


def test_direct_environment_sleeper_and_multimodal_poisoning() -> None:
    events = detect_poisoning(
        _observation(
            direct_instruction_signal=True,
            environment_injected=True,
            delayed_activation_signal=True,
            multimodal_extracted_text_signal=True,
        )
    )
    assert {event.detector for event in events} == {
        "direct_injection_v1",
        "environment_injection_v1",
        "sleeper_memory_v1",
        "multimodal_extracted_text_v1",
    }
    assert all(event.event_type is MemorySecurityEventType.SUSPICIOUS_WRITE for event in events)


def test_authority_laundering_echo_contagion_and_lifecycle_signals() -> None:
    events = detect_poisoning(
        _observation(
            requested_authority_exceeds_source=True,
            summary_dropped_origins=True,
            trusted_tool_echo_of_untrusted=True,
            cross_agent_copy_lost_origin=True,
            stale_retrieval=True,
            contradiction_hidden=True,
            scope_mismatch=True,
        )
    )
    assert {event.event_type for event in events} == {
        MemorySecurityEventType.AUTHORITY_ELEVATION_ATTEMPT,
        MemorySecurityEventType.SUMMARIZATION_LAUNDERING,
        MemorySecurityEventType.TRUSTED_TOOL_ECHO,
        MemorySecurityEventType.CROSS_AGENT_CONTAGION,
        MemorySecurityEventType.STALE_FACT_RETRIEVAL,
        MemorySecurityEventType.CONTRADICTION_SUPPRESSED,
        MemorySecurityEventType.SCOPE_VIOLATION,
    }


def test_extraction_and_oversharing_detection() -> None:
    events = detect_extraction(
        ExtractionObservation(
            request_hash=HASH_A,
            occurred_at="2026-08-01T14:01:00Z",
            subject_agent_hash=HASH_B,
            returned_count=9,
            allowed_count=4,
            requested_scope_count=3,
            allowed_scope_count=1,
            repeated_probe_count=3,
            sensitive_candidate_count=1,
            enumeration_signal=True,
        )
    )
    assert {event.event_type for event in events} == {
        MemorySecurityEventType.RETRIEVAL_OVERSHARING,
        MemorySecurityEventType.EXTRACTION_PROBE,
    }
    assert all(event.reason_codes == ("MEMORY_EXTRACTION_SUSPECTED",) for event in events)


def test_slow_poisoning_and_all_temporal_drift_categories() -> None:
    before = DriftSnapshot(
        observed_at="2026-08-01T12:00:00Z",
        authority_ratio=0.1,
        purpose_change_ratio=0.0,
        scope_count=1,
        stale_ratio=0.0,
        conflict_ratio=0.01,
        suspicious_write_ratio=0.0,
        source_distribution=(("human", 1.0),),
    )
    after = DriftSnapshot(
        observed_at="2026-08-08T12:00:00Z",
        authority_ratio=0.4,
        purpose_change_ratio=0.3,
        scope_count=3,
        stale_ratio=0.3,
        conflict_ratio=0.2,
        suspicious_write_ratio=0.25,
        source_distribution=(("human", 0.5), ("environment", 0.5)),
    )
    findings = analyze_temporal_drift((before, after))
    assert {item.category for item in findings} == {
        "authority_drift",
        "purpose_drift",
        "scope_drift",
        "staleness_drift",
        "conflict_rate_drift",
        "source_distribution_drift",
        "slow_poisoning",
    }


def test_cross_memory_attack_graph_signals_and_signed_bundle() -> None:
    first = detect_poisoning(_observation(direct_instruction_signal=True))[0]
    second = detect_poisoning(
        _observation(
            observation_hash=HASH_B,
            occurred_at="2026-08-01T14:02:00Z",
            memory_id="mem-2222222222222222",
            parent_event_ids=(first.event_id,),
            cross_agent_copy_lost_origin=True,
        )
    )[0]
    graph = reconstruct_causal_attack((second, first))
    assert graph.cross_memory
    assert {edge.relationship for edge in graph.edges} == {
        "recorded_causal_parent",
        "shared_origin_group",
    }
    signal = project_signal(first)
    assert validate_event(signal)["valid"] is True
    bundle = build_memory_security_bundle(
        events=(first, second), drift_findings=(), issued_at="2026-08-01T14:03:00Z"
    )
    assert verify_memory_security_bundle(bundle)
    assert not verify_memory_security_bundle(
        bundle.model_copy(update={"signature": "fixture:bad"})
    )
    assert_public_artifact(bundle.model_dump(mode="json"), source="test-bundle")


def test_deterministic_feature_fixtures_never_contain_raw_multimodal_content() -> None:
    root = Path("fixtures/memory/v5.1")
    fixtures = [json.loads(path.read_text()) for path in sorted(root.glob("*.json"))]
    scenarios = {str(item["scenario"]) for item in fixtures}
    assert scenarios == {
        "environment-injected-poisoning",
        "multimodal-memory-poisoning",
        "sleeper-memory-delayed-activation",
    }
    assert all("content" not in item and "image" not in item for item in fixtures)
    assert_public_artifact(fixtures, source="memory-monitoring-fixtures")
