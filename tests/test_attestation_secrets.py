from __future__ import annotations

import json

from codetrials.attestation.appraisal import RuntimeAttestationResult
from codetrials.attestation.identity import (
    AttestedWorkloadIdentity,
    IdentityRegistry,
)
from codetrials.attestation.secrets import (
    FixtureSecretStore,
    SecretReleaseBroker,
    SecretReleasePolicy,
    build_sealed_configuration,
    verify_secret_release_receipt,
)
from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider


def _result() -> RuntimeAttestationResult:
    signer = FixtureProvider()
    unsigned = RuntimeAttestationResult(
        result_id="result",
        evidence_hash="sha256:" + "1" * 64,
        policy_hash="sha256:" + "2" * 64,
        reference_set_hash="sha256:" + "3" * 64,
        status="verified",
        verified_claims=[],
        failed_claims=[],
        missing_evidence=[],
        trusted_endorsements=[],
        reference_values=[],
        limitations=[],
        required_next_action="issue_attested_workload_identity",
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(
        update={"signature": signer.sign(unsigned.signed_payload())}
    )


def _identity(registry: IdentityRegistry) -> AttestedWorkloadIdentity:
    signer = FixtureProvider()
    unsigned = AttestedWorkloadIdentity(
        identity_id="identity",
        deployment_id_hash="sha256:" + "4" * 64,
        agent_identity_hash="sha256:" + "5" * 64,
        runtime_id="runtime",
        runtime_manifest_hash="sha256:" + "6" * 64,
        attestation_result_hash=hash_obj(_result().signed_payload()),
        passport_hash="sha256:" + "7" * 64,
        agent_card_hash="sha256:" + "8" * 64,
        authority_hash="sha256:" + "9" * 64,
        workload_public_key_hex="ab" * 32,
        workload_public_key_hash="sha256:" + "a" * 64,
        valid_from="2026-01-01T00:00:00Z",
        valid_until="2026-01-01T01:00:00Z",
        audience=["secret-broker"],
        signer=signer.public_material(),
        signature="pending",
    )
    identity = unsigned.model_copy(
        update={"signature": signer.sign(unsigned.signed_payload())}
    )
    registry.register(identity)
    return identity


def _policy(identity: AttestedWorkloadIdentity) -> SecretReleasePolicy:
    return SecretReleasePolicy(
        policy_id="fixture-secret-policy",
        secret_category="api_credential",
        required_runtime_policy_hash=_result().policy_hash,
        required_manifest_hash=identity.runtime_manifest_hash,
        allowed_audiences=["secret-broker"],
        maximum_lease_seconds=60,
    )


def test_dry_run_receipt_is_signed_and_contains_no_secret() -> None:
    registry = IdentityRegistry()
    identity = _identity(registry)
    broker = SecretReleaseBroker(
        FixtureSecretStore({"fixture-api-credential": b"super-private-value"})
    )
    outcome = broker.release(
        "fixture-api-credential",
        identity,
        _result(),
        _policy(identity),
        registry,
        FixtureProvider(),
        now="2026-01-01T00:10:00Z",
        lease_expires_at="2026-01-01T00:11:00Z",
    )
    assert outcome.receipt.decision == "dry_run_allowed"
    assert outcome.secret_value is None
    assert verify_secret_release_receipt(outcome.receipt, FixtureProvider())
    serialized = outcome.receipt.model_dump_json()
    assert "super-private-value" not in serialized
    assert "fixture-api-credential" not in serialized


def test_real_release_requires_configuration_and_confirmation() -> None:
    registry = IdentityRegistry()
    identity = _identity(registry)
    store = FixtureSecretStore({"fixture": b"private"})
    denied = SecretReleaseBroker(store).release(
        "fixture",
        identity,
        _result(),
        _policy(identity),
        registry,
        FixtureProvider(),
        now="2026-01-01T00:10:00Z",
        lease_expires_at="2026-01-01T00:11:00Z",
        dry_run=False,
    )
    assert denied.receipt.decision == "denied"
    released = SecretReleaseBroker(store, allow_real_release=True).release(
        "fixture",
        identity,
        _result(),
        _policy(identity),
        registry,
        FixtureProvider(),
        now="2026-01-01T00:10:00Z",
        lease_expires_at="2026-01-01T00:11:00Z",
        dry_run=False,
        confirm_real_release=True,
    )
    assert released.receipt.decision == "released"
    assert released.secret_value == b"private"
    assert "private" not in released.receipt.model_dump_json()


def test_drift_revokes_all_future_release() -> None:
    registry = IdentityRegistry()
    identity = _identity(registry)
    result = _result()
    broker = SecretReleaseBroker(FixtureSecretStore({"fixture": b"private"}))
    broker.revoke_after_drift(
        identity_id=identity.identity_id,
        attestation_result_hash=hash_obj(result.model_dump(mode="json")),
    )
    outcome = broker.release(
        "fixture",
        identity,
        result,
        _policy(identity),
        registry,
        FixtureProvider(),
        now="2026-01-01T00:10:00Z",
        lease_expires_at="2026-01-01T00:11:00Z",
    )
    assert outcome.receipt.decision == "denied"
    assert "identity_revoked_after_drift" in outcome.receipt.reasons


def test_lease_cannot_exceed_policy_maximum() -> None:
    registry = IdentityRegistry()
    identity = _identity(registry)
    outcome = SecretReleaseBroker(
        FixtureSecretStore({"fixture": b"private"})
    ).release(
        "fixture",
        identity,
        _result(),
        _policy(identity),
        registry,
        FixtureProvider(),
        now="2026-01-01T00:10:00Z",
        lease_expires_at="2026-01-01T00:12:00Z",
    )
    assert outcome.receipt.decision == "denied"
    assert "secret_lease_exceeds_policy" in outcome.receipt.reasons


def test_sealed_configuration_contains_bindings_not_values() -> None:
    bundle = build_sealed_configuration(
        {"mode": "strict"},
        sealed_payload_hash="sha256:" + "b" * 64,
        workload_public_key_hash="sha256:" + "c" * 64,
        secret_references=["fixture-api-credential"],
    )
    serialized = json.dumps(bundle.model_dump(mode="json"))
    assert "fixture-api-credential" not in serialized
    assert bundle.workload_public_key_hash == "sha256:" + "c" * 64
