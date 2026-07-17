# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""v4.4 Phase 5: Security Event Token signing and verification (reuse v4.3 signing)."""

from __future__ import annotations

from codetrials.exchange import signing
from codetrials.exchange.replay import ReplayLedger
from codetrials.signals.events.model import AssuranceEvent, build_event
from codetrials.signals.set import token
from codetrials.signals.subjects import SignalSubject

_ISSUER = "vendor-a"
_AUD = "fixture-enterprise"


def _event(**over):
    base = {
        "event_id": "e1", "event_type": "evidence-freshness-change", "issuer": _ISSUER,
        "subject": SignalSubject("sha256:agent", _ISSUER), "issued_at": "t", "effective_at": "t",
        "previous_status": "fresh", "current_status": "stale",
        "reason_codes": ("SIGNAL_POLICY_REEVALUATE",),
    }
    base.update(over)
    return build_event(AssuranceEvent(**base))


def _token(signer, **claim_over):
    claims = token.build_claims(
        _event(), issuer=_ISSUER, audience=_AUD, jti="jti-1", issued_at_epoch=1000, **claim_over)
    return token.sign_set(claims, signer)


def test_set_cross_org_verify_public_key_only() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    tok = _token(signer)
    assert tok.count(".") == 2  # header.claims.signature
    verifier = signing.verifier_from_public_hex(str(signer.public_material()["public_key_hex"]))
    result = token.verify_set(tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050)
    assert result.ok
    assert result.event["event_type"] == "evidence-freshness-change"
    # The SET carries the RFC 8417 token type in its header.
    parts = token.parse_set(tok)
    assert parts is not None and parts.header["typ"] == "secevent+jwt"


def test_set_rejects_forgery_and_confusion() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    tok = _token(signer)
    verifier = signer.verifier_only()
    # Wrong audience / issuer.
    assert token.verify_set(tok, verifier, audience="other", issuer=_ISSUER,
                            now_epoch=1050).reason_codes == ("SIGNAL_AUDIENCE_MISMATCH",)
    assert token.verify_set(tok, verifier, audience=_AUD, issuer="stranger",
                            now_epoch=1050).reason_codes == ("SIGNAL_ISSUER_UNKNOWN",)
    # Forged signer (wrong key).
    other = signing.dev_signer(bytes(range(1, 33))).verifier_only()
    assert token.verify_set(tok, other, audience=_AUD, issuer=_ISSUER,
                            now_epoch=1050).reason_codes == ("SIGNAL_KEY_UNKNOWN",)
    # Tampered signature.
    tampered = tok[:-4] + "0000"
    assert token.verify_set(tampered, verifier, audience=_AUD, issuer=_ISSUER,
                            now_epoch=1050).reason_codes == ("SIGNAL_SIGNATURE_INVALID",)
    # Malformed token.
    assert token.verify_set("not.a.jwt.at.all", verifier, audience=_AUD, issuer=_ISSUER,
                            now_epoch=1050).reason_codes == ("SIGNAL_EVENT_MALFORMED",)


def test_set_time_window_and_replay() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    tok = _token(signer)
    verifier = signer.verifier_only()
    assert token.verify_set(tok, verifier, audience=_AUD, issuer=_ISSUER,
                            now_epoch=10).reason_codes == ("SIGNAL_EVENT_FUTURE",)
    assert token.verify_set(tok, verifier, audience=_AUD, issuer=_ISSUER,
                            now_epoch=10_000_000).reason_codes == ("SIGNAL_EVENT_EXPIRED",)
    ledger = ReplayLedger()
    assert token.verify_set(tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050,
                            replay_ledger=ledger).ok
    assert token.verify_set(tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050,
                            replay_ledger=ledger).reason_codes == ("SIGNAL_REPLAY_DETECTED",)


def test_set_unsupported_event_rejected() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    tok = _token(signer)
    verifier = signer.verifier_only()
    # A stream that does not carry this event type rejects it.
    result = token.verify_set(tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050,
                              supported_events=("passport-revoked",))
    assert result.reason_codes == ("SIGNAL_EVENT_UNSUPPORTED",)
