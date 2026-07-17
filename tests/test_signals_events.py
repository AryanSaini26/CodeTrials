# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOptionalMemberAccess=false
"""v4.4 Phase 3: Agent Assurance Event model, subjects, event-type registry."""

from __future__ import annotations

from codetrials.signals.events.model import (
    AssuranceEvent,
    build_event,
    explain_event,
    validate_event,
)
from codetrials.signals.events.registry import (
    EVENT_TYPE_NAMES,
    event_type,
    extension_events,
    official_events,
)
from codetrials.exchange.privacy import find_raw_exchange_keys
from codetrials.signals.privacy import assert_signal_public_artifact
from codetrials.signals.subjects import SignalSubject, parse_subject


def _subject(**over) -> SignalSubject:
    base = {"subject_agent_hash": "sha256:agent", "issuer_reference": "vendor-a"}
    base.update(over)
    return SignalSubject(**base)


def _event(**over) -> AssuranceEvent:
    base = {
        "event_id": "evt-1", "event_type": "evidence-freshness-change", "issuer": "vendor-a",
        "subject": _subject(), "issued_at": "2026-08-01T12:00:00Z",
        "effective_at": "2026-08-01T12:00:00Z", "previous_status": "fresh",
        "current_status": "stale", "reason_codes": ("SIGNAL_POLICY_REEVALUATE",),
        "passport_hash": "sha256:pp", "evidence_manifest_hash": "sha256:ev",
    }
    base.update(over)
    return AssuranceEvent(**base)


def test_event_registry_official_vs_extension() -> None:
    assert "session-revoked" in EVENT_TYPE_NAMES
    assert "evidence-freshness-change" in EVENT_TYPE_NAMES
    assert event_type("session-revoked").is_official
    assert not event_type("evidence-freshness-change").is_official
    # Extension URIs are namespaced under codetrials.dev, never the OpenID namespace.
    for entry in extension_events():
        assert "codetrials.dev" in entry.uri
        assert "schemas.openid.net" not in entry.uri
    for entry in official_events():
        assert "schemas.openid.net" in entry.uri


def test_event_build_is_source_free() -> None:
    payload = build_event(_event())
    assert payload["privacy_profile"] == "source_free"
    assert payload["event_type"] == "evidence-freshness-change"
    # The full https URI is not embedded in the public artifact.
    assert "https://" not in str(payload)
    assert find_raw_exchange_keys(payload) == []
    assert_signal_public_artifact(payload, source="event.json")


def test_event_validation() -> None:
    assert validate_event(build_event(_event()))["valid"]
    # Unknown event type and status are rejected.
    assert not validate_event({"schema_version": "1.0", "event_id": "e", "event_type": "made-up",
                               "issuer": "v", "subject": {"subject_agent_hash": "a"},
                               "issued_at": "t", "effective_at": "t", "current_status": "healthy",
                               "reason_codes": []})["valid"]
    bad_status = _event(current_status="mystery")
    assert not validate_event(bad_status.to_public_dict())["valid"]
    # Missing subject agent hash is rejected.
    assert not validate_event({"schema_version": "1.0", "event_id": "e",
                               "event_type": "passport-revoked", "issuer": "v",
                               "subject": {}, "issued_at": "t", "effective_at": "t",
                               "current_status": "revoked", "reason_codes": []})["valid"]


def test_event_explain_and_default_impact() -> None:
    text = explain_event(build_event(_event(event_type="passport-revoked",
                                            current_status="revoked")))
    assert "revoke_active_permits" in text
    assert "only local policy changes access" in text
    assert _event().default_impact() == "re_evaluate"
    assert _event(event_type="issuer-key-compromise").default_impact() == "issuer_quarantine"


def test_subject_matching_and_parse() -> None:
    a = _subject()
    assert a.matches(parse_subject(a.to_public_dict()))
    assert not a.matches(_subject(subject_agent_hash="sha256:other"))
    assert not a.matches(_subject(issuer_reference="vendor-b"))
