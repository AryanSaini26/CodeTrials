"""Deterministic posture change detection and event generation (v4.4, Trials 021-024).

Consumes existing v4.3 source-free posture sources (passport lifecycle, contract objectives, MCP
freshness, identity/authority changes, tool/MCP posture, Agent Card fields, issuer key status) and
emits an Agent Assurance Event **only when a material field changes**. The same change always
produces the same normalized event, event id, reason codes, and default impact — the event id is a
deterministic hash of the subject, type, and previous/current status, so regenerating is idempotent.
Severity/impact are *categories*, not remote commands.
"""

from __future__ import annotations

from codetrials.exchange.common import hash_obj
from codetrials.signals.events.model import AssuranceEvent
from codetrials.signals.events.registry import event_type
from codetrials.signals.subjects import SignalSubject


def _event_id(subject: SignalSubject, event_type_name: str, previous: str, current: str) -> str:
    return "evt-" + hash_obj({
        "subject": subject.subject_agent_hash, "issuer": subject.issuer_reference,
        "type": event_type_name, "prev": previous, "cur": current})[:16]


def _impact_reason(event_type_name: str) -> str:
    entry = event_type(event_type_name)
    impact = entry.default_impact if entry else "re_evaluate"
    return {
        "informational": "SIGNAL_POLICY_NO_CHANGE",
        "re_evaluate": "SIGNAL_POLICY_REEVALUATE",
        "narrow_access": "SIGNAL_POLICY_NARROW",
        "require_approval": "SIGNAL_POLICY_APPROVAL",
        "revoke_active_permits": "SIGNAL_POLICY_REVOKE",
        "suspend_passport": "SIGNAL_POLICY_SUSPEND_PASSPORT",
        "issuer_quarantine": "SIGNAL_POLICY_SUSPEND_ISSUER",
    }.get(impact, "SIGNAL_POLICY_REEVALUATE")


def generate_event(
    *,
    event_type_name: str,
    subject: SignalSubject,
    issuer: str,
    previous_status: str,
    current_status: str,
    issued_at: str = "2026-08-01T12:05:00Z",
    effective_at: str = "2026-08-01T12:05:00Z",
    passport_hash: str = "",
    evidence_manifest_hash: str = "",
    authority_hash: str = "",
    agent_card_hash: str = "",
    action_profiles: tuple[str, ...] = (),
    provenance: str = "local_demo",
) -> AssuranceEvent:
    """Build a normalized, deterministic assurance event."""
    return AssuranceEvent(
        event_id=_event_id(subject, event_type_name, previous_status, current_status),
        event_type=event_type_name, issuer=issuer, subject=subject, issued_at=issued_at,
        effective_at=effective_at, previous_status=previous_status, current_status=current_status,
        reason_codes=(_impact_reason(event_type_name),), passport_hash=passport_hash,
        evidence_manifest_hash=evidence_manifest_hash, authority_hash=authority_hash,
        agent_card_hash=agent_card_hash, action_profiles=action_profiles, provenance=provenance)


def _changed(previous: str, current: str) -> bool:
    return previous != current and bool(current)


def from_passport(
    *, subject: SignalSubject, issuer: str, previous_status: str, current_status: str,
    passport_hash: str = "", evidence_manifest_hash: str = "", authority_hash: str = "",
    event_type_name: str = "passport-revoked",
) -> AssuranceEvent | None:
    """Emit a passport-lifecycle event when the passport status materially changes."""
    if not _changed(previous_status, current_status):
        return None
    return generate_event(
        event_type_name=event_type_name, subject=subject, issuer=issuer,
        previous_status=previous_status, current_status=current_status,
        passport_hash=passport_hash, evidence_manifest_hash=evidence_manifest_hash,
        authority_hash=authority_hash)


def from_evidence_freshness(
    *, subject: SignalSubject, issuer: str, previous_freshness: str, current_freshness: str,
    evidence_manifest_hash: str = "", passport_hash: str = "",
) -> AssuranceEvent | None:
    """Emit an evidence-freshness-change event when freshness materially changes."""
    if not _changed(previous_freshness, current_freshness):
        return None
    return generate_event(
        event_type_name="evidence-freshness-change", subject=subject, issuer=issuer,
        previous_status=previous_freshness, current_status=current_freshness,
        evidence_manifest_hash=evidence_manifest_hash, passport_hash=passport_hash)


def from_contract(
    *, subject: SignalSubject, issuer: str, previous_objective: str, current_objective: str,
    passport_hash: str = "",
) -> AssuranceEvent | None:
    """Emit an assurance-objective-change event when an objective status changes."""
    if not _changed(previous_objective, current_objective):
        return None
    return generate_event(
        event_type_name="assurance-objective-change", subject=subject, issuer=issuer,
        previous_status=previous_objective, current_status=current_objective,
        passport_hash=passport_hash)


def from_identity(
    *, subject: SignalSubject, issuer: str, previous_status: str, current_status: str,
    authority_hash: str = "",
) -> AssuranceEvent | None:
    """Emit a delegated-authority-change event when authority materially changes."""
    if not _changed(previous_status, current_status):
        return None
    return generate_event(
        event_type_name="delegated-authority-change", subject=subject, issuer=issuer,
        previous_status=previous_status, current_status=current_status,
        authority_hash=authority_hash)


def from_mcp(
    *, subject: SignalSubject, issuer: str, previous_status: str, current_status: str,
) -> AssuranceEvent | None:
    """Emit an mcp-posture-change event when MCP authorization posture changes."""
    if not _changed(previous_status, current_status):
        return None
    return generate_event(
        event_type_name="mcp-posture-change", subject=subject, issuer=issuer,
        previous_status=previous_status, current_status=current_status)


def from_agent_card(
    *, subject: SignalSubject, issuer: str, previous_card_hash: str, current_card_hash: str,
) -> AssuranceEvent | None:
    """Emit an agent-card-change event when a verified Agent Card hash changes."""
    if not _changed(previous_card_hash, current_card_hash):
        return None
    return generate_event(
        event_type_name="agent-card-change", subject=subject, issuer=issuer,
        previous_status="changed", current_status="changed",
        agent_card_hash=current_card_hash)


def from_key_status(
    *, subject: SignalSubject, issuer: str, compromised: bool,
) -> AssuranceEvent | None:
    """Emit an issuer-key-compromise event when a signing key is reported compromised."""
    if not compromised:
        return None
    return generate_event(
        event_type_name="issuer-key-compromise", subject=subject, issuer=issuer,
        previous_status="valid", current_status="compromised")


def diff(previous: dict[str, str], current: dict[str, str]) -> list[str]:
    """Return the source-free field categories that materially changed."""
    keys = set(previous) | set(current)
    return sorted(k for k in keys if previous.get(k, "") != current.get(k, ""))
