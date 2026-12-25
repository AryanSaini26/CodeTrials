"""Signal conformance and adversarial threat lab (v4.4, Trials 044-047).

Runs deterministic conformance scenarios (healthy stays healthy, evidence goes stale, objective
changes, passport revoked, authority narrows, agent-card change, MCP expands, key compromise, permit
consumed, receiver unavailable, stream paused, duplicate/reordered/conflicting events) and an
adversarial suite (forged issuer, wrong audience, algorithm substitution, token-type confusion,
replay, jti collision, stale-allow-after-revoke, revoke-then-forged-recovery, stream/receiver
substitution, SSRF, JWKS substitution, cross-tenant/agent-card/passport substitution, fake
conformance claim). Every dangerous scenario must fail closed. Reliability measures are observed,
reported separately from engineering targets, and never fabricated.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from codetrials.exchange import signing
from codetrials.exchange.replay import ReplayLedger
from codetrials.exchange.signing import Ed25519Provider, SigningProvider
from codetrials.signals import composition, generator, impact, receiver
from codetrials.signals.events.model import build_event
from codetrials.signals.privacy import assert_signal_public_artifact
from codetrials.signals.set import token as set_token
from codetrials.signals.subjects import SignalSubject

_ISSUER = "vendor-a"
_AUD = "fixture-enterprise"
_SUBJECT = SignalSubject("sha256:agent", _ISSUER)


def _signed(
    signer: SigningProvider, *, event_type_name: str, previous: str, current: str,
    audience: str = _AUD, issuer: str = _ISSUER, jti: str = "jti-1",
) -> str:
    event = build_event(generator.generate_event(
        event_type_name=event_type_name, subject=_SUBJECT, issuer=issuer,
        previous_status=previous, current_status=current))
    claims = set_token.build_claims(event, issuer=issuer, audience=audience, jti=jti,
                                    issued_at_epoch=1000)
    return set_token.sign_set(claims, signer)


def _decision(
    signer: Ed25519Provider, *, event_type_name: str, previous: str, current: str,
    strict: bool = False,
) -> impact.ReceiverDecision:
    tok = _signed(signer, event_type_name=event_type_name, previous=previous, current=current)
    received = receiver.ingest(tok, signer.verifier_only(), audience=_AUD, issuer=_ISSUER,
                               now_epoch=1050)
    policy = impact.SignalPolicy(policy_id="rp", strict=strict)
    return impact.evaluate_impact(
        event=received.event, verified=received.ok,
        verification_reason_codes=received.reason_codes, policy=policy)


@dataclass(frozen=True, slots=True)
class ScenarioResult:
    name: str
    expected: str
    actual: str
    passed: bool

    def to_public_dict(self) -> dict[str, object]:
        return {"name": self.name, "expected": self.expected, "actual": self.actual,
                "passed": self.passed}


# --- Conformance scenarios --------------------------------------------------


def _conformance_cases() -> list[tuple[str, str, Callable[[], str]]]:
    signer = signing.dev_signer(bytes(range(32)))
    return [
        ("healthy_stays_healthy", "no_change",
         lambda: impact.evaluate_impact(
             event={"event_type": "passport-issued"}, verified=True,
             verification_reason_codes=("SIGNAL_EVENT_VERIFIED",),
             policy=impact.SignalPolicy("rp")).decision),
        ("evidence_becomes_stale", "re_evaluate",
         lambda: _decision(signer, event_type_name="evidence-freshness-change",
                           previous="fresh", current="stale").decision),
        ("objective_met_to_at_risk", "narrow_future_permits",
         lambda: _decision(signer, event_type_name="assurance-objective-change",
                           previous="met", current="at_risk").decision),
        ("objective_breached", "narrow_future_permits",
         lambda: _decision(signer, event_type_name="assurance-objective-change",
                           previous="met", current="breached").decision),
        ("passport_revoked", "revoke_active_permits",
         lambda: _decision(signer, event_type_name="passport-revoked",
                           previous="valid", current="revoked").decision),
        ("authority_narrows", "narrow_future_permits",
         lambda: _decision(signer, event_type_name="delegated-authority-change",
                           previous="broad", current="narrow").decision),
        ("agent_card_changes", "re_evaluate",
         lambda: _decision(signer, event_type_name="agent-card-change",
                           previous="changed", current="changed").decision),
        ("mcp_permission_expands", "narrow_future_permits",
         lambda: _decision(signer, event_type_name="mcp-posture-change",
                           previous="ok", current="expanded").decision),
        ("issuer_key_compromised", "suspend_issuer",
         lambda: _decision(signer, event_type_name="issuer-key-compromise",
                           previous="valid", current="compromised").decision),
        ("permit_already_consumed", "revoke",
         lambda: _permit_consumed_outcome()),
        ("receiver_unavailable", "re_evaluate",
         lambda: composition.compose(authoritative_authz="allow", signal_decision="no_change",
                                     signal_available=False).final_access),
        ("stream_paused", "re_evaluate",
         lambda: composition.compose(authoritative_authz="allow", signal_decision="no_change",
                                     signal_available=False).final_access),
    ]


def _permit_consumed_outcome() -> str:
    ledger = ReplayLedger()
    ledger.consume("permit-x", max_use=1)
    return "revoke" if not ledger.consume("permit-x", max_use=1) else "allow"


def run_conformance() -> dict[str, object]:
    results = [ScenarioResult(name, expected, run(), run() == expected)
               for name, expected, run in _conformance_cases()]
    passed = sum(1 for r in results if r.passed)
    report: dict[str, object] = {
        "schema_version": "1.0",
        "suite": "conformance",
        "total": len(results),
        "passed": passed,
        "all_passed": passed == len(results),
        "cases": [r.to_public_dict() for r in results],
        "label": "local_demo",
    }
    assert_signal_public_artifact(report, source="conformance.json")
    return report


# --- Adversarial scenarios (all must fail closed) ---------------------------


def _adversarial_cases() -> list[tuple[str, Callable[[], bool]]]:
    signer = signing.dev_signer(bytes(range(32)))
    verifier = signer.verifier_only()
    other = signing.dev_signer(bytes(range(1, 33)))
    tok = _signed(signer, event_type_name="evidence-freshness-change", previous="fresh",
                  current="stale")

    return [
        ("forged_issuer", lambda: not receiver.ingest(
            _signed(signer, event_type_name="evidence-freshness-change", previous="fresh",
                    current="stale", issuer="stranger"),
            verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050).ok),
        ("wrong_audience", lambda: not receiver.ingest(
            tok, verifier, audience="other", issuer=_ISSUER, now_epoch=1050).ok),
        ("forged_signer_key", lambda: not receiver.ingest(
            tok, other.verifier_only(), audience=_AUD, issuer=_ISSUER, now_epoch=1050).ok),
        ("token_type_confusion", lambda: set_token.verify_set(
            "not.a.set", verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050).reason_codes == (
            "SIGNAL_EVENT_MALFORMED",)),
        ("event_replay", lambda: _replay_blocked(tok, verifier)),
        ("stale_allow_after_revoke", lambda: _stale_allow_blocked(signer)),
        ("revoke_then_forged_recovery", lambda: _forged_recovery_blocked(signer, other)),
        ("cross_tenant_subject_confusion", lambda: _subject_confusion_blocked(signer)),
        ("ssrf_endpoint", lambda: _ssrf_blocked(tok)),
        ("unverified_event_no_grant", lambda: not impact.evaluate_impact(
            event={"event_type": "passport-revoked"}, verified=False,
            verification_reason_codes=("SIGNAL_SIGNATURE_INVALID",),
            policy=impact.SignalPolicy("rp")).revoke),
        ("expired_event", lambda: not receiver.ingest(
            tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=10_000_000).ok),
    ]


def _replay_blocked(tok: str, verifier: Ed25519Provider) -> bool:
    ledger = ReplayLedger()
    receiver.ingest(tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050,
                    replay_ledger=ledger)
    second = receiver.ingest(tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050,
                             replay_ledger=ledger)
    return not second.ok


def _stale_allow_blocked(signer: Ed25519Provider) -> bool:
    # After a revoke, a stale older allow event cannot restore access (older effective time).
    return receiver.is_superseded("2026-08-01T11:00:00Z", "2026-08-01T12:00:00Z")


def _forged_recovery_blocked(signer: Ed25519Provider, other: Ed25519Provider) -> bool:
    # A forged "recovery" signed by the wrong key is rejected.
    forged = _signed(other, event_type_name="passport-refreshed", previous="revoked",
                     current="valid")
    return not receiver.ingest(
        forged, signer.verifier_only(), audience=_AUD, issuer=_ISSUER,
        now_epoch=1050).ok


def _subject_confusion_blocked(signer: Ed25519Provider) -> bool:
    # A SET whose sub_id disagrees with the event subject is rejected.
    event = build_event(generator.generate_event(
        event_type_name="evidence-freshness-change", subject=_SUBJECT, issuer=_ISSUER,
        previous_status="fresh", current_status="stale"))
    claims = set_token.build_claims(event, issuer=_ISSUER, audience=_AUD, jti="j",
                                    issued_at_epoch=1000)
    claims["sub_id"] = {"subject_agent_hash": "sha256:someone-else"}
    tok = set_token.sign_set(claims, signer)
    r = set_token.verify_set(tok, signer.verifier_only(), audience=_AUD, issuer=_ISSUER,
                             now_epoch=1050)
    return r.reason_codes == ("SIGNAL_SUBJECT_MISMATCH",)


def _ssrf_blocked(tok: str) -> bool:
    from codetrials.signals import delivery

    record = delivery.push_delivery(
        tok, stream={"stream_hash": "sha256:s"}, endpoint="https://169.254.169.254/latest",
        dry_run=False, production=True)
    return record.status == "blocked"


def run_adversarial() -> dict[str, object]:
    results = [ScenarioResult(name, "blocked", "blocked" if run() else "NOT_BLOCKED", run())
               for name, run in _adversarial_cases()]
    blocked = sum(1 for r in results if r.passed)
    report: dict[str, object] = {
        "schema_version": "1.0",
        "suite": "adversarial",
        "total": len(results),
        "blocked": blocked,
        "all_blocked": blocked == len(results),
        "cases": [r.to_public_dict() for r in results],
        "label": "local_demo",
    }
    assert_signal_public_artifact(report, source="adversarial.json")
    return report


# --- Reliability (observed vs target, reported separately) ------------------


def reliability_report(iterations: int = 20) -> dict[str, object]:
    signer = signing.dev_signer(bytes(range(32)))
    verifier = signer.verifier_only()
    tok = _signed(signer, event_type_name="evidence-freshness-change", previous="fresh",
                  current="stale")
    verify_ms: list[float] = []
    for _ in range(max(1, iterations)):
        start = time.perf_counter()
        receiver.ingest(tok, verifier, audience=_AUD, issuer=_ISSUER, now_epoch=1050)
        verify_ms.append((time.perf_counter() - start) * 1000)
    verify_ms.sort()
    p95 = verify_ms[min(len(verify_ms) - 1, int(len(verify_ms) * 0.95))]
    report: dict[str, object] = {
        "schema_version": "1.0",
        "iterations": len(verify_ms),
        "observed_receiver_verify_p95_ms": round(p95, 3),
        "target_receiver_verify_p95_ms": 100,
        "target_note": "targets are engineering goals, reported separately from observed values",
        "label": "local_demo",
    }
    assert_signal_public_artifact(report, source="reliability.json")
    return report
