# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false, reportPrivateUsage=false, reportOptionalMemberAccess=false, reportCallIssue=false
"""v4.4 Phases 12-13: signal proof/bundle, API, Python SDK, standalone verifier."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from codetrials.exchange import signing
from codetrials.external_verify import _verify_artifact
from codetrials.signals import proof
from codetrials.signals.api import create_signals_api

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "sdk" / "python"))


def _bundle():
    return proof.build_evidence_bundle(
        original_evidence_hash="sha256:ev", previous_state_hash="sha256:prev",
        current_state_hash="sha256:cur", event_hash="sha256:evt", set_hash="sha256:set",
        stream_hash="sha256:stream", delivery_hash="sha256:del",
        receiver_decision_hash="sha256:dec", permit_impact_hash="sha256:imp",
        response_receipt_hash="sha256:rc")


def test_signal_proof_tamper_detection() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    bundle = _bundle()
    assert proof.bundle_intact(bundle)
    signed = proof.build_signal_proof(bundle, signer)
    ok, _ = proof.verify_signal_proof(signed, bundle, signer.verifier_only())
    assert ok
    # Tampering with any linked hash breaks the bundle -> proof fails.
    tampered = dict(bundle)
    links = dict(tampered["links"])
    links["event_hash"] = "sha256:evil"
    tampered["links"] = links
    bad, codes = proof.verify_signal_proof(signed, tampered, signer.verifier_only())
    assert not bad and "SIGNAL_PROOF_TAMPERED" in codes
    # Tampering with the proof signature fails.
    bad_proof = dict(signed)
    bad_proof["bundle_hash"] = "sha256:other"
    assert not proof.verify_signal_proof(bad_proof, bundle, signer.verifier_only())[0]


def _client() -> TestClient:
    return TestClient(create_signals_api(_REPO))


def test_signals_api() -> None:
    client = _client()
    assert client.get("/api/signals/v1/health").json()["transmitter_reports_facts_only"] is True
    assert "https://" not in str(client.get("/api/signals/v1/transmitter").json())
    events = client.get("/api/signals/v1/events").json()["event_types"]
    assert any(e["event_type"] == "evidence-freshness-change" for e in events)
    apply = client.post("/api/signals/v1/receiver/apply", json={}).json()
    assert apply["local_decision"] in ("narrow_future_permits", "revoke_active_permits")
    readiness = client.get("/api/signals/v1/readiness").json()
    assert readiness["conformance_all_passed"] is True
    assert readiness["adversarial_all_blocked"] is True


def test_python_sdk_local() -> None:
    from codetrials_signals import SignalClient

    client = SignalClient(repo_root=str(_REPO))
    assert "https://" not in str(client.transmitter())
    assert any(e["event_type"] == "passport-revoked" for e in client.event_types())
    demo = client.run_demo()
    assert demo["response_receipt_verified"] is True
    conf = client.conformance()
    assert conf["conformance"]["all_passed"] is True


def test_standalone_verifier_signal_set(tmp_path: Path) -> None:
    from codetrials.signals.events.model import AssuranceEvent, build_event
    from codetrials.signals.set import token as set_token
    from codetrials.signals.subjects import SignalSubject

    signer = signing.dev_signer(bytes(range(32)))
    event = build_event(AssuranceEvent(
        event_id="e1", event_type="evidence-freshness-change", issuer="vendor-a",
        subject=SignalSubject("sha256:agent", "vendor-a"), issued_at="t", effective_at="t",
        previous_status="fresh", current_status="stale",
        reason_codes=("SIGNAL_POLICY_REEVALUATE",)))
    claims = set_token.build_claims(event, issuer="vendor-a", audience="ent", jti="j",
                                    issued_at_epoch=1000)
    tok = set_token.sign_set(claims, signer)
    path = tmp_path / "event.set.jwt"
    path.write_text(tok, encoding="utf-8")
    pub = str(signer.public_material()["public_key_hex"])
    # Recognized but not verified without a key.
    assert _verify_artifact(path).artifact_type == "codetrials-signal-security-event-token"
    assert not _verify_artifact(path).ok
    # Verified offline with the public key only.
    assert _verify_artifact(path, public_key=pub).ok
    # Wrong key fails.
    other = signing.dev_signer(bytes(range(1, 33)))
    assert not _verify_artifact(
        path, public_key=str(other.public_material()["public_key_hex"])).ok


def test_standalone_verifier_signal_proof(tmp_path: Path) -> None:
    signer = signing.dev_signer(bytes(range(32)))
    signed = proof.build_signal_proof(_bundle(), signer)
    path = tmp_path / "signal-proof.json"
    path.write_text(json.dumps(signed), encoding="utf-8")
    pub = str(signer.public_material()["public_key_hex"])
    assert _verify_artifact(path, public_key=pub).ok
    assert not _verify_artifact(
        path, public_key=str(signing.dev_signer(bytes(range(2, 34))).public_material()[
            "public_key_hex"])).ok
