# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""v4.4 Phases 7-9: delivery, receiver ingestion/journal, policy impact + response receipt."""

from __future__ import annotations

from codetrials.exchange import signing
from codetrials.exchange.replay import ReplayLedger, RevocationStore
from codetrials.signals import delivery, generator, impact, receiver
from codetrials.signals.events.model import build_event
from codetrials.signals.privacy import assert_signal_public_artifact
from codetrials.signals.set import token as set_token
from codetrials.signals.subjects import SignalSubject

_ISSUER = "vendor-a"
_AUD = "fixture-enterprise"
_SUBJECT = SignalSubject("sha256:agent", _ISSUER)


def _signed_event(signer, *, event_type_name="evidence-freshness-change",
                  previous="fresh", current="stale"):
    event = generator.generate_event(
        event_type_name=event_type_name, subject=_SUBJECT, issuer=_ISSUER,
        previous_status=previous, current_status=current, passport_hash="sha256:pp")
    payload = build_event(event)
    claims = set_token.build_claims(
        payload, issuer=_ISSUER, audience=_AUD, jti=f"jti-{event.event_id}", issued_at_epoch=1000)
    return set_token.sign_set(claims, signer)


# --- Phase 7: delivery ------------------------------------------------------


def test_delivery_dry_run_by_default_and_blocks_ssrf() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    tok = _signed_event(signer)
    stream = {"stream_hash": "sha256:stream"}
    dry = delivery.push_delivery(tok, stream=stream)
    assert dry.status == "dry_run"
    assert_signal_public_artifact(dry.to_public_dict(), source="delivery.json")
    # A live push to an unsafe (loopback) endpoint is blocked, not delivered.
    blocked = delivery.push_delivery(
        tok, stream=stream, endpoint="https://127.0.0.1/events", dry_run=False, production=True)
    assert blocked.status == "blocked"
    assert "SIGNAL_DELIVERY_BLOCKED" in blocked.reason_codes


def test_retry_backoff_and_dead_letter() -> None:
    assert delivery.retry_delay_seconds(1) == 1.0
    assert delivery.retry_delay_seconds(10, cap=60) == 60.0
    assert delivery.is_retryable("timeout")
    assert not delivery.is_retryable("unsafe_endpoint")
    assert delivery.next_delivery_state("unsafe_endpoint", attempt=1) == "dead_letter"
    assert delivery.next_delivery_state("timeout", attempt=1, max_attempts=5) == "retry"
    assert delivery.next_delivery_state("timeout", attempt=5, max_attempts=5) == "dead_letter"
    record = delivery.push_delivery(
        "tok", stream={"stream_hash": "sha256:s"}, endpoint="", dry_run=True)
    dl = delivery.dead_letter(record, "timeout")
    assert_signal_public_artifact(dl.to_public_dict(), source="dead-letter.json")


# --- Phase 8: receiver ------------------------------------------------------


def test_receiver_ingest_and_dedup() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    verifier = signer.verifier_only()
    tok = _signed_event(signer)
    ledger = ReplayLedger()
    first = receiver.ingest(tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050,
                            replay_ledger=ledger)
    assert first.ok
    # Re-ingesting the same SET is a replay and cannot restore access.
    dup = receiver.ingest(tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050,
                          replay_ledger=ledger)
    assert not dup.ok and "SIGNAL_REPLAY_DETECTED" in dup.reason_codes


def test_receiver_journal_is_tamper_evident() -> None:
    entries: list[receiver.JournalEntry] = []
    entries = receiver.append_journal(entries, kind="event", payload={"a": 1})
    entries = receiver.append_journal(entries, kind="decision", payload={"b": 2})
    public = receiver.journal_public(entries)
    ok, errors = receiver.verify_journal(public)
    assert ok, errors
    # Tampering with a payload hash breaks the chain.
    public[0]["payload_hash"] = "sha256:evil"
    assert not receiver.verify_journal(public)[0]


# --- Phase 9: impact + response receipt -------------------------------------


def test_unverified_event_never_changes_status() -> None:
    policy = impact.SignalPolicy(policy_id="rp-1")
    decision = impact.evaluate_impact(
        event={"event_type": "passport-revoked"}, verified=False,
        verification_reason_codes=("SIGNAL_SIGNATURE_INVALID",), policy=policy,
        previous_local_status="admitted")
    # A forged revoke cannot revoke; status is unchanged and it only triggers re-evaluation.
    assert decision.decision == "re_evaluate"
    assert decision.new_local_status == "admitted"
    assert not decision.revoke


def test_verified_revoke_event_revokes_and_receipt_verifies() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    verifier = signer.verifier_only()
    tok = _signed_event(signer, event_type_name="passport-revoked", previous="valid",
                        current="revoked")
    received = receiver.ingest(tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050)
    assert received.ok
    policy = impact.SignalPolicy(policy_id="rp-1")
    decision = impact.evaluate_impact(
        event=received.event, verified=received.ok,
        verification_reason_codes=received.reason_codes, policy=policy)
    assert decision.decision == "revoke_active_permits" and decision.revoke
    assert decision.new_local_status == "revoked"
    # Applying it revokes the passport in the reused v4.3 store, not the vendor passport.
    revocations = impact.apply_impact(decision, revocations=RevocationStore(), passport_id="p-1")
    assert "p-1" in revocations.revoked_passport_ids
    # The Signal Response Receipt verifies with the receiver's public key.
    receipt = impact.build_response_receipt(
        event_hash="sha256:evt", verified=True, decision=decision,
        relying_party_issuer="enterprise", affected_permit_bucket="one_to_ten", provider=signer)
    assert impact.verify_response_receipt(receipt, verifier)
    assert_signal_public_artifact(receipt, source="response-receipt.json")
    # Tampering fails verification.
    tampered = dict(receipt)
    tampered["decision"] = "no_change"
    assert not impact.verify_response_receipt(tampered, verifier)


def test_strict_policy_escalates_and_most_restrictive_wins() -> None:
    strict = impact.SignalPolicy(policy_id="rp-strict", strict=True)
    signer = signing.dev_signer(bytes(range(32)))
    decision = impact.evaluate_impact(
        event={"event_type": "evidence-freshness-change"}, verified=True,
        verification_reason_codes=("SIGNAL_EVENT_VERIFIED",), policy=strict)
    # A strict policy escalates a re_evaluate default to narrowing.
    assert decision.decision == "narrow_future_permits"
    # An override can only make impact more restrictive.
    override = impact.SignalPolicy(
        policy_id="rp-o", overrides={"evidence-freshness-change": "revoke_active_permits"})
    escalated = impact.evaluate_impact(
        event={"event_type": "evidence-freshness-change"}, verified=True,
        verification_reason_codes=("SIGNAL_EVENT_VERIFIED",), policy=override)
    assert escalated.decision == "revoke_active_permits"
    _ = signer
