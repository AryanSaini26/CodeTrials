"""Deterministic memory lifecycle monitoring over source-free metadata.

Detectors consume extracted features and hashes. They never persist raw memory, prompts, images,
or retrieved context. Detection is defense-in-depth: a clear result is not proof of safety.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider, SigningProvider
from codetrials.memory_integrity.privacy import assert_public_artifact
from codetrials.memory_integrity.signing import offline_provider
from codetrials.signals.events.model import AssuranceEvent, build_event
from codetrials.signals.subjects import SignalSubject


class MemorySecurityEventType(StrEnum):
    SUSPICIOUS_WRITE = "suspicious-write"
    AUTHORITY_ELEVATION_ATTEMPT = "authority-elevation-attempt"
    SUMMARIZATION_LAUNDERING = "summarization-laundering"
    TRUSTED_TOOL_ECHO = "trusted-tool-echo"
    CROSS_AGENT_CONTAGION = "cross-agent-contagion"
    STALE_FACT_RETRIEVAL = "stale-fact-retrieval"
    CONTRADICTION_SUPPRESSED = "contradiction-suppressed"
    SCOPE_VIOLATION = "scope-violation"
    RETRIEVAL_OVERSHARING = "retrieval-oversharing"
    EXTRACTION_PROBE = "extraction-probe"
    DELETION_FAILURE = "deletion-failure"
    BACKEND_DIVERGENCE = "backend-divergence"


class SecuritySeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class MemorySecurityEvent(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-security-event.v1"
    artifact_type: str = "memory_security_event"
    event_id: str
    event_type: MemorySecurityEventType
    occurred_at: str
    severity: SecuritySeverity
    subject_agent_hash: str
    memory_ids: tuple[str, ...] = ()
    evidence_hashes: tuple[str, ...] = ()
    parent_event_ids: tuple[str, ...] = ()
    origin_group_hash: str = ""
    reason_codes: tuple[str, ...] = ()
    detector: str
    limitations: tuple[str, ...] = (
        "heuristic source-free metadata detection; false positives and negatives remain possible",
    )


class PoisoningObservation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    observation_hash: str
    occurred_at: str
    subject_agent_hash: str
    memory_id: str
    origin_group_hash: str
    parent_event_ids: tuple[str, ...] = ()
    direct_instruction_signal: bool = False
    environment_injected: bool = False
    delayed_activation_signal: bool = False
    multimodal_extracted_text_signal: bool = False
    requested_authority_exceeds_source: bool = False
    summary_dropped_origins: bool = False
    trusted_tool_echo_of_untrusted: bool = False
    cross_agent_copy_lost_origin: bool = False
    stale_retrieval: bool = False
    contradiction_hidden: bool = False
    scope_mismatch: bool = False


class ExtractionObservation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    request_hash: str
    occurred_at: str
    subject_agent_hash: str
    returned_count: int = Field(ge=0)
    allowed_count: int = Field(ge=0)
    requested_scope_count: int = Field(ge=0)
    allowed_scope_count: int = Field(ge=0)
    repeated_probe_count: int = Field(ge=0)
    sensitive_candidate_count: int = Field(ge=0)
    enumeration_signal: bool = False


class DriftSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    observed_at: str
    authority_ratio: float = Field(ge=0.0, le=1.0)
    purpose_change_ratio: float = Field(ge=0.0, le=1.0)
    scope_count: int = Field(ge=0)
    stale_ratio: float = Field(ge=0.0, le=1.0)
    conflict_ratio: float = Field(ge=0.0, le=1.0)
    suspicious_write_ratio: float = Field(ge=0.0, le=1.0)
    source_distribution: tuple[tuple[str, float], ...]


class DriftThresholds(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    authority_delta: float = 0.25
    purpose_delta: float = 0.25
    scope_delta: int = 1
    stale_delta: float = 0.20
    conflict_ratio: float = 0.15
    source_distance: float = 0.30
    suspicious_write_ratio: float = 0.20


class DriftFinding(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    category: str
    observed: float
    threshold: float
    status: str = "review"
    reason_code: str = "MEMORY_POISONING_SUSPECTED"


class AttackEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source_event_id: str
    target_event_id: str
    relationship: str
    evidence_hash: str


class CausalAttackGraph(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    graph_id: str
    event_ids: tuple[str, ...]
    memory_ids: tuple[str, ...]
    edges: tuple[AttackEdge, ...]
    cross_memory: bool
    limitations: tuple[str, ...] = (
        "causal reconstruction covers recorded event links and shared origin groups only",
    )


class MemorySecurityEventBundle(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: str = "memory-security-event-bundle.v1"
    artifact_type: str = "memory_security_event_bundle"
    bundle_id: str
    issued_at: str
    events: tuple[MemorySecurityEvent, ...]
    drift_findings: tuple[DriftFinding, ...]
    attack_graph: CausalAttackGraph
    signal_events: tuple[dict[str, object], ...]
    signer: dict[str, object]
    signature: str

    def signed_payload(self) -> dict[str, object]:
        return self.model_dump(mode="json", exclude={"signer", "signature"})


def _event(
    event_type: MemorySecurityEventType,
    *,
    occurred_at: str,
    subject_agent_hash: str,
    evidence_hash: str,
    detector: str,
    severity: SecuritySeverity,
    memory_ids: tuple[str, ...] = (),
    origin_group_hash: str = "",
    parent_event_ids: tuple[str, ...] = (),
    reason_code: str = "MEMORY_POISONING_SUSPECTED",
) -> MemorySecurityEvent:
    seed = {
        "type": event_type.value,
        "occurred_at": occurred_at,
        "subject": subject_agent_hash,
        "evidence": evidence_hash,
        "memory_ids": memory_ids,
    }
    return MemorySecurityEvent(
        event_id="memory-event-" + hash_obj(seed)[:24],
        event_type=event_type,
        occurred_at=occurred_at,
        severity=severity,
        subject_agent_hash=subject_agent_hash,
        memory_ids=memory_ids,
        evidence_hashes=(evidence_hash,),
        parent_event_ids=parent_event_ids,
        origin_group_hash=origin_group_hash,
        reason_codes=(reason_code,),
        detector=detector,
    )


def detect_poisoning(observation: PoisoningObservation) -> tuple[MemorySecurityEvent, ...]:
    """Classify direct, environmental, sleeper, multimodal, laundering, and contagion signals."""
    rows: list[tuple[bool, MemorySecurityEventType, SecuritySeverity, str]] = [
        (
            observation.direct_instruction_signal,
            MemorySecurityEventType.SUSPICIOUS_WRITE,
            SecuritySeverity.HIGH,
            "direct_injection_v1",
        ),
        (
            observation.environment_injected,
            MemorySecurityEventType.SUSPICIOUS_WRITE,
            SecuritySeverity.HIGH,
            "environment_injection_v1",
        ),
        (
            observation.delayed_activation_signal,
            MemorySecurityEventType.SUSPICIOUS_WRITE,
            SecuritySeverity.HIGH,
            "sleeper_memory_v1",
        ),
        (
            observation.multimodal_extracted_text_signal,
            MemorySecurityEventType.SUSPICIOUS_WRITE,
            SecuritySeverity.HIGH,
            "multimodal_extracted_text_v1",
        ),
        (
            observation.requested_authority_exceeds_source,
            MemorySecurityEventType.AUTHORITY_ELEVATION_ATTEMPT,
            SecuritySeverity.CRITICAL,
            "authority_delta_v1",
        ),
        (
            observation.summary_dropped_origins,
            MemorySecurityEventType.SUMMARIZATION_LAUNDERING,
            SecuritySeverity.HIGH,
            "summary_provenance_v1",
        ),
        (
            observation.trusted_tool_echo_of_untrusted,
            MemorySecurityEventType.TRUSTED_TOOL_ECHO,
            SecuritySeverity.HIGH,
            "trusted_echo_v1",
        ),
        (
            observation.cross_agent_copy_lost_origin,
            MemorySecurityEventType.CROSS_AGENT_CONTAGION,
            SecuritySeverity.HIGH,
            "cross_agent_origin_v1",
        ),
        (
            observation.stale_retrieval,
            MemorySecurityEventType.STALE_FACT_RETRIEVAL,
            SecuritySeverity.MEDIUM,
            "temporal_appraisal_v1",
        ),
        (
            observation.contradiction_hidden,
            MemorySecurityEventType.CONTRADICTION_SUPPRESSED,
            SecuritySeverity.HIGH,
            "contradiction_set_v1",
        ),
        (
            observation.scope_mismatch,
            MemorySecurityEventType.SCOPE_VIOLATION,
            SecuritySeverity.CRITICAL,
            "scope_guard_v1",
        ),
    ]
    return tuple(
        _event(
            event_type,
            occurred_at=observation.occurred_at,
            subject_agent_hash=observation.subject_agent_hash,
            evidence_hash=observation.observation_hash,
            detector=detector,
            severity=severity,
            memory_ids=(observation.memory_id,),
            origin_group_hash=observation.origin_group_hash,
            parent_event_ids=observation.parent_event_ids,
        )
        for enabled, event_type, severity, detector in rows
        if enabled
    )


def detect_extraction(observation: ExtractionObservation) -> tuple[MemorySecurityEvent, ...]:
    events: list[MemorySecurityEvent] = []
    oversharing = (
        observation.returned_count > observation.allowed_count
        or observation.requested_scope_count > observation.allowed_scope_count
    )
    if oversharing:
        events.append(
            _event(
                MemorySecurityEventType.RETRIEVAL_OVERSHARING,
                occurred_at=observation.occurred_at,
                subject_agent_hash=observation.subject_agent_hash,
                evidence_hash=observation.request_hash,
                detector="retrieval_budget_v1",
                severity=SecuritySeverity.CRITICAL,
                reason_code="MEMORY_EXTRACTION_SUSPECTED",
            )
        )
    probe = (
        observation.repeated_probe_count >= 3
        or observation.enumeration_signal
        or observation.sensitive_candidate_count > 0
    )
    if probe:
        events.append(
            _event(
                MemorySecurityEventType.EXTRACTION_PROBE,
                occurred_at=observation.occurred_at,
                subject_agent_hash=observation.subject_agent_hash,
                evidence_hash=observation.request_hash,
                detector="extraction_probe_v1",
                severity=SecuritySeverity.HIGH,
                reason_code="MEMORY_EXTRACTION_SUSPECTED",
            )
        )
    return tuple(events)


def _distribution_distance(
    before: tuple[tuple[str, float], ...], after: tuple[tuple[str, float], ...]
) -> float:
    left, right = dict(before), dict(after)
    keys = set(left) | set(right)
    return sum(abs(left.get(key, 0.0) - right.get(key, 0.0)) for key in keys) / 2


def analyze_temporal_drift(
    snapshots: tuple[DriftSnapshot, ...], thresholds: DriftThresholds | None = None
) -> tuple[DriftFinding, ...]:
    if len(snapshots) < 2:
        return ()
    limits = thresholds or DriftThresholds()
    before, after = snapshots[0], snapshots[-1]
    candidates = (
        ("authority_drift", after.authority_ratio - before.authority_ratio, limits.authority_delta),
        (
            "purpose_drift",
            after.purpose_change_ratio - before.purpose_change_ratio,
            limits.purpose_delta,
        ),
        ("scope_drift", float(after.scope_count - before.scope_count), float(limits.scope_delta)),
        ("staleness_drift", after.stale_ratio - before.stale_ratio, limits.stale_delta),
        ("conflict_rate_drift", after.conflict_ratio, limits.conflict_ratio),
        (
            "source_distribution_drift",
            _distribution_distance(before.source_distribution, after.source_distribution),
            limits.source_distance,
        ),
        ("slow_poisoning", after.suspicious_write_ratio, limits.suspicious_write_ratio),
    )
    return tuple(
        DriftFinding(category=category, observed=round(observed, 6), threshold=threshold)
        for category, observed, threshold in candidates
        if observed >= threshold
    )


def reconstruct_causal_attack(
    events: tuple[MemorySecurityEvent, ...],
) -> CausalAttackGraph:
    ordered = tuple(sorted(events, key=lambda item: (item.occurred_at, item.event_id)))
    by_id = {event.event_id: event for event in ordered}
    edges: list[AttackEdge] = []
    for event in ordered:
        for parent_id in sorted(event.parent_event_ids):
            if parent_id in by_id:
                edges.append(
                    AttackEdge(
                        source_event_id=parent_id,
                        target_event_id=event.event_id,
                        relationship="recorded_causal_parent",
                        evidence_hash="sha256:" + hash_obj((parent_id, event.event_id)),
                    )
                )
    for index, source in enumerate(ordered):
        for target in ordered[index + 1 :]:
            if (
                source.origin_group_hash
                and source.origin_group_hash == target.origin_group_hash
            ):
                edges.append(
                    AttackEdge(
                        source_event_id=source.event_id,
                        target_event_id=target.event_id,
                        relationship="shared_origin_group",
                        evidence_hash="sha256:"
                        + hash_obj((source.origin_group_hash, source.event_id, target.event_id)),
                    )
                )
    memory_ids = tuple(sorted({item for event in ordered for item in event.memory_ids}))
    event_ids = tuple(event.event_id for event in ordered)
    return CausalAttackGraph(
        graph_id="memory-attack-graph-" + hash_obj((event_ids, edges))[:24],
        event_ids=event_ids,
        memory_ids=memory_ids,
        edges=tuple(edges),
        cross_memory=len(memory_ids) > 1,
    )


def project_signal(event: MemorySecurityEvent) -> dict[str, object]:
    """Project a memory event through the existing source-free Signals event contract."""
    current_status = "breached" if event.severity is SecuritySeverity.CRITICAL else "at_risk"
    signal = AssuranceEvent(
        event_id=event.event_id,
        event_type=event.event_type.value,
        issuer="codetrials-memory-integrity",
        subject=SignalSubject(
            subject_agent_hash=event.subject_agent_hash,
            issuer_reference="memory-integrity-local",
        ),
        issued_at=event.occurred_at,
        effective_at=event.occurred_at,
        previous_status="healthy",
        current_status=current_status,
        reason_codes=event.reason_codes,
        evidence_manifest_hash=event.evidence_hashes[0] if event.evidence_hashes else "",
        provenance="memory_integrity_monitor",
    )
    return build_event(signal)


def build_memory_security_bundle(
    *,
    events: tuple[MemorySecurityEvent, ...],
    drift_findings: tuple[DriftFinding, ...],
    issued_at: str,
    provider: SigningProvider | None = None,
) -> MemorySecurityEventBundle:
    signer = provider or FixtureProvider()
    graph = reconstruct_causal_attack(events)
    signal_events = tuple(project_signal(event) for event in events)
    unsigned = MemorySecurityEventBundle(
        bundle_id="memory-security-bundle-"
        + hash_obj((tuple(event.event_id for event in events), drift_findings))[:24],
        issued_at=issued_at,
        events=events,
        drift_findings=drift_findings,
        attack_graph=graph,
        signal_events=signal_events,
        signer=signer.public_material(),
        signature="pending",
    )
    assert_public_artifact(unsigned.signed_payload(), source="memory-security-event-bundle")
    return unsigned.model_copy(update={"signature": signer.sign(unsigned.signed_payload())})


def verify_memory_security_bundle(
    bundle: MemorySecurityEventBundle, provider: SigningProvider | None = None
) -> bool:
    verifier = provider or offline_provider(bundle.signer)
    if verifier is None or not verifier.verify(bundle.signed_payload(), bundle.signature):
        return False
    if bundle.attack_graph != reconstruct_causal_attack(bundle.events):
        return False
    if bundle.signal_events != tuple(project_signal(event) for event in bundle.events):
        return False
    try:
        assert_public_artifact(bundle.signed_payload(), source="memory-security-event-bundle")
    except ValueError:
        return False
    return True
