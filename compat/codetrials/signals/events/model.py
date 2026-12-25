"""Agent Assurance Event schema, construction, validation, and explanation (v4.4, T009+012).

A source-free trust-status fact: previous/current status category, reason codes, and the passport /
evidence-manifest / authority / agent-card hashes it references. Public artifacts carry the short
``event_type`` category and hashes only — never a raw token, URL, identity, or the full event URI.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.signals.events.registry import event_type, is_known_event
from codetrials.signals.privacy import assert_signal_public_artifact
from codetrials.signals.subjects import SignalSubject, parse_subject

EVENT_SCHEMA_VERSION = "1.0"

# Allowed source-free status categories.
STATUS_CATEGORIES: frozenset[str] = frozenset({
    "healthy", "at_risk", "breached", "insufficient_evidence", "not_applicable",
    "fresh", "current", "stale", "expired", "missing",
    "valid", "revoked", "suspended", "compromised", "changed", "unknown"})


@dataclass(frozen=True, slots=True)
class AssuranceEvent:
    event_id: str
    event_type: str
    issuer: str  # issuer category or id hash, never a URL
    subject: SignalSubject
    issued_at: str
    effective_at: str
    previous_status: str
    current_status: str
    reason_codes: tuple[str, ...]
    passport_hash: str = ""
    evidence_manifest_hash: str = ""
    authority_hash: str = ""
    agent_card_hash: str = ""
    action_profiles: tuple[str, ...] = ()
    provenance: str = "local_demo"
    limitations: tuple[str, ...] = field(default_factory=lambda: (
        "a source-free trust fact, not a remote command",
        "only the receiver's local policy changes enterprise access",
    ))

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": EVENT_SCHEMA_VERSION,
            "event_id": self.event_id,
            "event_type": self.event_type,
            "issuer": self.issuer,
            "subject": self.subject.to_public_dict(),
            "issued_at": self.issued_at,
            "effective_at": self.effective_at,
            "previous_status": self.previous_status,
            "current_status": self.current_status,
            "reason_codes": list(self.reason_codes),
            "passport_hash": self.passport_hash,
            "evidence_manifest_hash": self.evidence_manifest_hash,
            "authority_hash": self.authority_hash,
            "agent_card_hash": self.agent_card_hash,
            "action_profiles": list(self.action_profiles),
            "privacy_profile": "source_free",
            "provenance": self.provenance,
            "limitations": list(self.limitations),
            "label": "local_demo",
        }

    def event_uri(self) -> str:
        entry = event_type(self.event_type)
        return entry.uri if entry else self.event_type

    def default_impact(self) -> str:
        entry = event_type(self.event_type)
        return entry.default_impact if entry else "re_evaluate"


def build_event(event: AssuranceEvent) -> dict[str, object]:
    """Build and privacy-check a source-free assurance event artifact."""
    payload = event.to_public_dict()
    assert_signal_public_artifact(payload, source="assurance-event.json")
    return payload


def validate_event(payload: object, *, strict: bool = True) -> dict[str, object]:
    """Validate an assurance-event artifact; returns ``{valid, errors, reason_code}``."""
    errors: list[str] = []
    if not isinstance(payload, dict):
        return _result(False, ["event is not a mapping"])
    data = cast("dict[str, object]", payload)
    if strict and str(data.get("schema_version")) != EVENT_SCHEMA_VERSION:
        errors.append("unsupported schema version")
    for required in ("event_id", "event_type", "issuer", "subject", "issued_at", "effective_at",
                     "current_status", "reason_codes"):
        if not data.get(required) and data.get(required) != 0:
            errors.append(f"missing {required}")
    et = str(data.get("event_type", ""))
    if et and not is_known_event(et):
        errors.append(f"unknown event_type: {et}")
    for status_key in ("previous_status", "current_status"):
        status = str(data.get(status_key, ""))
        if status and status not in STATUS_CATEGORIES:
            errors.append(f"unknown {status_key}: {status}")
    subject = parse_subject(data.get("subject"))
    if not subject.subject_agent_hash:
        errors.append("subject missing subject_agent_hash")
    if str(data.get("privacy_profile", "source_free")) != "source_free":
        errors.append("privacy_profile must be source_free")
    return _result(not errors, errors)


def explain_event(payload: object) -> str:
    """A human-readable, source-free explanation of an event and its default impact."""
    if not isinstance(payload, dict):
        return "not a valid event"
    data = cast("dict[str, object]", payload)
    et = str(data.get("event_type", "unknown"))
    entry = event_type(et)
    impact = entry.default_impact if entry else "re_evaluate"
    source = entry.source if entry else "unknown"
    return (
        f"event {et} ({source}) — {data.get('previous_status', '?')} -> "
        f"{data.get('current_status', '?')}; default local impact: {impact}. "
        "This is a fact; only local policy changes access.")


def _result(ok: bool, errors: list[str]) -> dict[str, object]:
    return {
        "valid": ok,
        "errors": errors,
        "reason_code": "SIGNAL_EVENT_VERIFIED" if ok else "SIGNAL_EVENT_MALFORMED",
    }
