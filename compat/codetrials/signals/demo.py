"""North-star signal-exchange demos (v4.4).

Runs the end-to-end continuous-assurance flow on deterministic, offline, source-free fixtures: a
vendor detects a posture change, emits a signed SET over a stream, an independent enterprise
verifies it, local policy attenuates or revokes the permit, and a signed Signal Response Receipt
proves why. Scenarios: ``evidence-degrades-after-admission`` (revoke via stale/breach),
``trusted-event`` (healthy, access retained), and ``revoke-after-admission`` (passport revoked).
"""

from __future__ import annotations

from codetrials.exchange import signing
from codetrials.exchange.replay import ReplayLedger, RevocationStore
from codetrials.signals import generator, impact, receiver
from codetrials.signals.events.model import build_event
from codetrials.signals.privacy import assert_signal_public_artifact
from codetrials.signals.set import token as set_token
from codetrials.signals.subjects import SignalSubject

_ISSUER = "vendor-a"
_AUD = "fixture-enterprise"
_SUBJECT = SignalSubject("sha256:agent", _ISSUER, passport_id_hash="sha256:pp")

_SCENARIOS: dict[str, tuple[str, str, str]] = {
    # scenario -> (event_type, previous_status, current_status)
    "evidence-degrades-after-admission": ("evidence-freshness-change", "fresh", "stale"),
    "trusted-event": ("passport-refreshed", "healthy", "healthy"),
    "revoke-after-admission": ("passport-revoked", "valid", "revoked"),
}


def run_demo(scenario: str = "evidence-degrades-after-admission") -> dict[str, object]:
    """Run one north-star scenario end to end and return a source-free summary."""
    event_type_name, previous, current = _SCENARIOS.get(
        scenario, _SCENARIOS["evidence-degrades-after-admission"])
    vendor = signing.dev_signer(bytes(range(32)))
    enterprise = signing.dev_signer(bytes(range(100, 132)))
    verifier = vendor.verifier_only()

    # 1) Vendor detects a change and signs a SET.
    event = build_event(generator.generate_event(
        event_type_name=event_type_name, subject=_SUBJECT, issuer=_ISSUER,
        previous_status=previous, current_status=current, passport_hash="sha256:pp"))
    claims = set_token.build_claims(
        event, issuer=_ISSUER, audience=_AUD, jti=f"jti-{scenario}", issued_at_epoch=1000)
    token = set_token.sign_set(claims, vendor)

    # 2) Enterprise receiver verifies independently (public key only).
    ledger = ReplayLedger()
    received = receiver.ingest(token, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050,
                               replay_ledger=ledger)

    # 3) Local policy decides; only local policy changes local access.
    policy = impact.SignalPolicy(
        policy_id="enterprise-strict", strict=(scenario != "trusted-event"))
    decision = impact.evaluate_impact(
        event=received.event, verified=received.ok,
        verification_reason_codes=received.reason_codes, policy=policy)

    # 4) Apply to the reused v4.3 revocation store (does not touch the vendor passport).
    revocations = impact.apply_impact(decision, revocations=RevocationStore(), passport_id="p-1")
    revoked = "p-1" in revocations.revoked_passport_ids

    # 5) A replay of the same SET cannot restore access.
    replayed = receiver.ingest(token, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050,
                               replay_ledger=ledger)

    # 6) Signed Signal Response Receipt.
    from codetrials.exchange.common import hash_obj

    receipt = impact.build_response_receipt(
        event_hash="sha256:" + hash_obj(event), verified=received.ok, decision=decision,
        relying_party_issuer="enterprise", affected_permit_bucket="one_to_ten",
        provider=enterprise)
    receipt_ok = impact.verify_response_receipt(receipt, enterprise.verifier_only())

    summary: dict[str, object] = {
        "schema_version": "1.0",
        "scenario": scenario,
        "event_type": event_type_name,
        "event_verified_public_key_only": received.ok,
        "local_decision": decision.decision,
        "previous_local_status": decision.previous_local_status,
        "new_local_status": decision.new_local_status,
        "permit_revoked": revoked,
        "replay_blocked": not replayed.ok,
        "response_receipt_verified": receipt_ok,
        "no_shared_signing_secret": vendor.key_id() != enterprise.key_id(),
        "transmitter_reports_facts_only": True,
        "label": "local_demo",
        "sample": True,
        "privacy": "source-free signal-exchange demo; hashes, buckets, and reason codes only",
    }
    assert_signal_public_artifact(summary, source="signal-demo.json")
    return summary
