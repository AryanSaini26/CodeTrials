"""Project model drift through the existing Agent Assurance Signals system."""

from __future__ import annotations

from codetrials.signals.events.model import AssuranceEvent
from codetrials.signals.generator import generate_event
from codetrials.signals.subjects import SignalSubject


def model_drift_signal(
    *,
    subject_agent_hash: str,
    issuer_reference: str,
    previous_status: str,
    current_status: str,
    model_hash: str,
    issued_at: str,
) -> AssuranceEvent:
    return generate_event(
        event_type_name="conformance-status-change",
        subject=SignalSubject(subject_agent_hash, issuer_reference),
        issuer=issuer_reference,
        previous_status=previous_status,
        current_status=current_status,
        issued_at=issued_at,
        effective_at=issued_at,
        evidence_manifest_hash=model_hash,
        provenance="operational_twin_conformance",
    )
