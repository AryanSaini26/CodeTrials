# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportOptionalMemberAccess=false
"""v4.4 Phase 6: deterministic posture change detection and event generation."""

from __future__ import annotations

from codetrials.signals import generator
from codetrials.signals.events.model import build_event, validate_event
from codetrials.signals.subjects import SignalSubject

_SUBJECT = SignalSubject("sha256:agent", "vendor-a")


def test_event_only_on_material_change() -> None:
    # No change -> no event.
    assert generator.from_evidence_freshness(
        subject=_SUBJECT, issuer="vendor-a", previous_freshness="fresh",
        current_freshness="fresh") is None
    # Material change -> an event.
    event = generator.from_evidence_freshness(
        subject=_SUBJECT, issuer="vendor-a", previous_freshness="fresh", current_freshness="stale")
    assert event is not None
    assert event.event_type == "evidence-freshness-change"
    assert validate_event(build_event(event))["valid"]


def test_generation_is_deterministic() -> None:
    a = generator.from_passport(
        subject=_SUBJECT, issuer="vendor-a", previous_status="valid", current_status="revoked")
    b = generator.from_passport(
        subject=_SUBJECT, issuer="vendor-a", previous_status="valid", current_status="revoked")
    assert a is not None and b is not None
    # Same material change -> identical event id and reason codes.
    assert a.event_id == b.event_id
    assert a.reason_codes == b.reason_codes


def test_impact_reason_matches_event_default() -> None:
    revoked = generator.from_passport(
        subject=_SUBJECT, issuer="vendor-a", previous_status="valid", current_status="revoked")
    assert "SIGNAL_POLICY_REVOKE" in revoked.reason_codes
    key = generator.from_key_status(subject=_SUBJECT, issuer="vendor-a", compromised=True)
    assert "SIGNAL_POLICY_SUSPEND_ISSUER" in key.reason_codes
    objective = generator.from_contract(
        subject=_SUBJECT, issuer="vendor-a", previous_objective="met", current_objective="breached")
    assert "SIGNAL_POLICY_NARROW" in objective.reason_codes


def test_source_dispatch_and_diff() -> None:
    assert generator.from_mcp(
        subject=_SUBJECT, issuer="vendor-a", previous_status="healthy",
        current_status="degraded").event_type == "mcp-posture-change"
    assert generator.from_agent_card(
        subject=_SUBJECT, issuer="vendor-a", previous_card_hash="sha256:a",
        current_card_hash="sha256:b").event_type == "agent-card-change"
    assert generator.from_key_status(
        subject=_SUBJECT, issuer="vendor-a", compromised=False) is None
    changed = generator.diff({"freshness": "fresh", "objective": "met"},
                             {"freshness": "stale", "objective": "met"})
    assert changed == ["freshness"]
