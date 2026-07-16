# pyright: reportMissingParameterType=false, reportUnknownParameterType=false, reportArgumentType=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportIndexIssue=false, reportGeneralTypeIssues=false
"""v4.3 Phase 1: public-key signing, Envelope v2, issuer metadata, trust bundles."""

from __future__ import annotations

import base64
import json

from codetrials.exchange import ed25519_ref as ed
from codetrials.exchange import envelope, issuers, signing, trust_bundle
from codetrials.exchange.privacy import assert_exchange_public_artifact


def test_ed25519_roundtrip_and_tamper() -> None:
    seed = bytes(range(32))
    pk = ed.publickey(seed)
    assert len(pk) == 32
    sig = ed.sign(b"cross-org", seed, pk)
    assert len(sig) == 64
    assert ed.verify(sig, b"cross-org", pk)
    assert not ed.verify(sig, b"other", pk)
    assert not ed.verify(bytes([sig[0] ^ 1]) + sig[1:], b"cross-org", pk)
    # Deterministic: same seed + message -> same signature.
    assert ed.sign(b"cross-org", seed, pk) == sig


def test_cross_org_verify_with_public_key_only() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    material = signer.public_material()
    assert material["independently_verifiable"] is True
    assert "seed" not in material and "private_key" not in material
    verifier = signing.verifier_from_public_hex(str(material["public_key_hex"]))
    payload = {"passport_id": "p1", "posture": "healthy"}
    env = envelope.wrap("assurance_passport", payload, signer)
    assert envelope.verify_envelope(env, verifier)  # no shared secret
    # A wrong public key fails.
    other = signing.dev_signer(bytes(range(1, 33)))
    wrong = signing.verifier_from_public_hex(str(other.public_material()["public_key_hex"]))
    assert not envelope.verify_envelope(env, wrong)


def test_envelope_type_confusion_and_tamper() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    verifier = signer.verifier_only()
    env = envelope.wrap("assurance_passport", {"passport_id": "p1"}, signer)
    assert envelope.open_verified(env, verifier, expected_type="assurance_passport")
    # Same bytes cannot be opened as a different type.
    assert envelope.payload_of(env, expected_type="decision_receipt") is None
    # Tampering with the payload invalidates the signature.
    bad = dict(env)
    bad["payload_b64"] = base64.b64encode(json.dumps({"passport_id": "evil"}).encode()).decode()
    assert not envelope.verify_envelope(bad, verifier)
    # Unknown critical field fails closed.
    extra = dict(env)
    extra["unexpected"] = "x"
    assert not envelope.verify_envelope(extra, verifier)


def test_algorithm_allowlist_and_hmac_compat() -> None:
    assert signing.is_supported_algorithm("ed25519")
    assert not signing.is_supported_algorithm("none")
    assert not signing.is_supported_algorithm("RS256")
    # HMAC still works for v4.2 compatibility, but is not independently verifiable.
    hmac_provider = signing.HmacProvider()
    assert not hmac_provider.independently_verifiable()
    env = envelope.wrap("decision_receipt", {"decision": "allow"}, hmac_provider)
    assert envelope.verify_envelope(env, signing.HmacProvider())


def test_issuer_metadata_is_public_and_validated() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    metadata = issuers.build_issuer_metadata(
        issuer_id="vendor-a", display_category="ai_code_review_vendor", provider=signer)
    assert_exchange_public_artifact(metadata, source="issuer.json")
    ok, errors = issuers.validate_issuer_metadata(metadata)
    assert ok, errors
    # Private material is rejected.
    leaky = dict(metadata)
    leaky_keys = [dict(k) for k in metadata["keys"]]
    leaky_keys[0]["seed"] = "deadbeef"
    leaky["keys"] = leaky_keys
    assert not issuers.validate_issuer_metadata(leaky)[0]
    # Insecure discovery is rejected.
    insecure = dict(metadata)
    insecure["endpoints"] = {
        "discovery": "http://vendor.example/keys", "status": "", "revocation": ""}
    assert not issuers.validate_issuer_metadata(insecure)[0]


def test_trust_bundle_key_lifecycle_and_resolution() -> None:
    signer = signing.dev_signer(bytes(range(32)))
    metadata = issuers.build_issuer_metadata(
        issuer_id="vendor-a", display_category="ai_code_review_vendor", provider=signer)
    bundle = trust_bundle.import_issuer(trust_bundle.TrustBundle(bundle_id="ent-1"), metadata)
    key_id = signer.key_id()

    # Resolve a usable verifier and verify a real envelope through it.
    provider, reason = trust_bundle.verifier_for(
        bundle, issuer_id="vendor-a", key_id=key_id, algorithm="ed25519")
    assert provider is not None and reason == ""
    env = envelope.wrap("assurance_passport", {"passport_id": "p1"}, signer)
    assert envelope.verify_envelope(env, provider)

    # Unknown issuer / unknown key / unsupported algorithm fail closed with stable codes.
    assert trust_bundle.verifier_for(
        bundle, issuer_id="stranger", key_id=key_id, algorithm="ed25519")[1] == (
        "EXCHANGE_ISSUER_UNKNOWN")
    assert trust_bundle.verifier_for(
        bundle, issuer_id="vendor-a", key_id="ed25519:deadbeef", algorithm="ed25519")[1] == (
        "EXCHANGE_KEY_UNKNOWN")
    assert trust_bundle.verifier_for(
        bundle, issuer_id="vendor-a", key_id=key_id, algorithm="RS256")[1] == (
        "EXCHANGE_ALGORITHM_UNSUPPORTED")

    # Revoking the key refuses it immediately.
    revoked = trust_bundle.revoke_key(bundle, key_id)
    assert trust_bundle.verifier_for(
        revoked, issuer_id="vendor-a", key_id=key_id, algorithm="ed25519")[1] == (
        "EXCHANGE_KEY_REVOKED")
    # Revoking the issuer refuses everything from it.
    revoked_issuer = trust_bundle.revoke_issuer(bundle, "vendor-a")
    assert trust_bundle.verifier_for(
        revoked_issuer, issuer_id="vendor-a", key_id=key_id, algorithm="ed25519")[1] == (
        "EXCHANGE_ISSUER_REVOKED")


def test_trust_bundle_rotation_preserves_old_key() -> None:
    old = signing.dev_signer(bytes(range(32)))
    new = signing.dev_signer(bytes(range(1, 33)))
    metadata = issuers.build_issuer_metadata(
        issuer_id="vendor-a", display_category="vendor", provider=old)
    bundle = trust_bundle.import_issuer(trust_bundle.TrustBundle(bundle_id="ent-1"), metadata)
    bundle = trust_bundle.rotate_key(bundle, "vendor-a", issuers.issuer_key_from_provider(new))
    # Both the old and the rotated-in key remain verifiable (rotation does not revoke).
    for provider_signer in (old, new):
        p, reason = trust_bundle.verifier_for(
            bundle, issuer_id="vendor-a", key_id=provider_signer.key_id(), algorithm="ed25519")
        assert p is not None and reason == ""


def test_trust_bundle_is_offline_and_fail_closed_by_default() -> None:
    bundle = trust_bundle.TrustBundle(bundle_id="ent-1")
    public = bundle.to_public_dict()
    assert public["offline_only"] is True
    assert public["fail_closed_discovery"] is True
    assert_exchange_public_artifact(public, source="trust-bundle.json")
    # Round-trips through parse.
    parsed = trust_bundle.parse_trust_bundle(public)
    assert parsed.offline_only and parsed.fail_closed_discovery
