"""Signal evidence bundle, signed proof, tamper detection, and reports (v4.4, Trials 048-051).

Links the whole continuous-assurance flow into a tamper-evident evidence bundle — the original v4.3
evidence hash, the previous/current state hashes, the event and SET hashes, the stream and delivery
hashes, the receiver-decision hash, the permit-impact hash, and the Signal Response Receipt hash —
then signs a Signal Exchange Proof over the bundle hash with the reused v4.3 signing provider.
Tampering with any linked artifact changes the bundle hash and fails proof verification. Reports are
source-free: facts, observed measurements, and limitations only — no fabricated business outcomes.
"""

from __future__ import annotations

from typing import cast

from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import SigningProvider
from codetrials.signals.privacy import assert_signal_public_artifact

PROOF_TOKEN_TYPE = "codetrials-signal-exchange-proof"


def build_evidence_bundle(
    *,
    original_evidence_hash: str,
    previous_state_hash: str,
    current_state_hash: str,
    event_hash: str,
    set_hash: str,
    stream_hash: str,
    delivery_hash: str,
    receiver_decision_hash: str,
    permit_impact_hash: str,
    response_receipt_hash: str,
) -> dict[str, object]:
    """Build a source-free, deterministic signal evidence bundle linking every artifact hash."""
    links = {
        "original_evidence_hash": original_evidence_hash,
        "previous_state_hash": previous_state_hash,
        "current_state_hash": current_state_hash,
        "event_hash": event_hash,
        "set_hash": set_hash,
        "stream_hash": stream_hash,
        "delivery_hash": delivery_hash,
        "receiver_decision_hash": receiver_decision_hash,
        "permit_impact_hash": permit_impact_hash,
        "response_receipt_hash": response_receipt_hash,
    }
    bundle: dict[str, object] = {
        "schema_version": "1.0",
        "links": links,
        "bundle_hash": hash_obj(links),
        "label": "local_demo",
        "privacy": "source-free signal evidence bundle; linked artifact hashes only",
    }
    assert_signal_public_artifact(bundle, source="signal-bundle.json")
    return bundle


def bundle_intact(bundle: object) -> bool:
    """Whether the bundle's declared hash matches its links (tamper detection)."""
    if not isinstance(bundle, dict):
        return False
    data = cast("dict[str, object]", bundle)
    links = data.get("links")
    if not isinstance(links, dict):
        return False
    return str(data.get("bundle_hash", "")) == hash_obj(cast("dict[str, object]", links))


def build_signal_proof(bundle: dict[str, object], provider: SigningProvider) -> dict[str, object]:
    """Sign a Signal Exchange Proof over the bundle hash."""
    proof: dict[str, object] = {
        "schema_version": "1.0",
        "token_type": PROOF_TOKEN_TYPE,
        "bundle_hash": str(bundle.get("bundle_hash", "")),
        "algorithm": provider.algorithm(),
        "key_id": provider.key_id(),
        "label": "local_demo",
        "limitations": [
            "proves the linked artifacts are intact; not a business or compliance claim",
        ],
    }
    proof["signature"] = provider.sign({k: v for k, v in proof.items() if k != "signature"})
    return proof


def verify_signal_proof(
    proof: object, bundle: object, provider: SigningProvider,
) -> tuple[bool, tuple[str, ...]]:
    """Verify the proof signature and that the bundle is intact and matches. Fails closed."""
    if not isinstance(proof, dict):
        return (False, ("SIGNAL_PROOF_TAMPERED",))
    data = cast("dict[str, object]", proof)
    if data.get("token_type") != PROOF_TOKEN_TYPE:
        return (False, ("SIGNAL_PROOF_TAMPERED",))
    signature = data.get("signature")
    if not isinstance(signature, str):
        return (False, ("SIGNAL_PROOF_TAMPERED",))
    signed = {k: v for k, v in data.items() if k != "signature"}
    if not provider.verify(signed, signature):
        return (False, ("SIGNAL_SIGNATURE_INVALID",))
    if not bundle_intact(bundle):
        return (False, ("SIGNAL_PROOF_TAMPERED",))
    declared = str(cast("dict[str, object]", bundle).get("bundle_hash", "")) if isinstance(
        bundle, dict) else ""
    if declared != str(data.get("bundle_hash", "")):
        return (False, ("SIGNAL_PROOF_TAMPERED",))
    return (True, ("SIGNAL_EVENT_VERIFIED",))


# --- Reports ----------------------------------------------------------------


def continuous_assurance_report(demo_summary: dict[str, object]) -> dict[str, object]:
    """A source-free continuous-assurance report over a demo/loop summary."""
    report: dict[str, object] = {
        "schema_version": "1.0",
        "report": "continuous_assurance",
        "scenario": demo_summary.get("scenario", ""),
        "event_verified": demo_summary.get("event_verified_public_key_only", False),
        "local_decision": demo_summary.get("local_decision", ""),
        "permit_revoked": demo_summary.get("permit_revoked", False),
        "replay_blocked": demo_summary.get("replay_blocked", False),
        "response_receipt_verified": demo_summary.get("response_receipt_verified", False),
        "limitations": [
            "source-free facts and observed results only; no business outcomes",
            "the transmitter reports facts; only local policy changes access",
        ],
        "label": "local_demo",
    }
    assert_signal_public_artifact(report, source="continuous-assurance-report.json")
    return report
