from __future__ import annotations

import pytest

from codetrials.attestation.appraisal import RuntimeAttestationResult
from codetrials.attestation.identity import (
    IdentityRegistry,
    generate_ephemeral_workload_key,
    issue_workload_identity,
    rotate_workload_identity,
    verify_workload_identity,
)
from codetrials.attestation.manifests import RuntimeManifestInput, build_runtime_manifest
from codetrials.attestation.manifests.runtime import ModelIdentity, ToolBundleIdentity
from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider


def _manifest():  # type: ignore[no-untyped-def]
    return build_runtime_manifest(
        RuntimeManifestInput(
            agent_identity_hash="sha256:" + "1" * 64,
            artifact_digest="sha256:" + "2" * 64,
            model=ModelIdentity(
                provider_category="fixture",
                family_category="coding",
                artifact_digest="sha256:" + "3" * 64,
                runtime_engine_digest="sha256:" + "4" * 64,
            ),
            tools=ToolBundleIdentity(
                descriptor_hashes=["sha256:" + "5" * 64],
                allowed_categories=["source_control"],
                permission_profile="least_privilege",
            ),
            configuration={"mode": "strict"},
            policy={"profile": "enterprise"},
            dependency_manifest_digest="sha256:" + "6" * 64,
            passport_hash="sha256:" + "7" * 64,
            agent_card_hash="sha256:" + "8" * 64,
            authority_hash="sha256:" + "9" * 64,
            expected_platform="fixture-runtime",
            expected_tee="fixture-runtime",
            minimum_tcb="current",
            valid_from="2026-01-01T00:00:00Z",
            valid_until="2026-01-01T01:00:00Z",
        )
    )


def _result(status: str = "verified") -> RuntimeAttestationResult:
    signer = FixtureProvider()
    unsigned = RuntimeAttestationResult.model_validate(
        {
            "result_id": "result-fixture",
            "evidence_hash": "sha256:" + "a" * 64,
            "policy_hash": "sha256:" + "b" * 64,
            "reference_set_hash": "sha256:" + "c" * 64,
            "status": status,
            "verified_claims": [],
            "failed_claims": [],
            "missing_evidence": [],
            "trusted_endorsements": [],
            "reference_values": [],
            "limitations": [],
            "required_next_action": "issue_attested_workload_identity",
            "signer": signer.public_material(),
            "signature": "pending",
        }
    )
    return unsigned.model_copy(
        update={"signature": signer.sign(unsigned.signed_payload())}
    )


def _issue(registry: IdentityRegistry):  # type: ignore[no-untyped-def]
    return issue_workload_identity(
        _result(),
        _manifest(),
        generate_ephemeral_workload_key(b"k" * 32),
        deployment_id_hash="sha256:" + "d" * 64,
        audience=["secret-broker"],
        valid_from="2026-01-01T00:00:00Z",
        valid_until="2026-01-01T01:00:00Z",
        provider=FixtureProvider(),
        registry=registry,
    )


def test_identity_binds_manifest_passport_authority_key_and_audience() -> None:
    registry = IdentityRegistry()
    identity = _issue(registry)
    manifest = _manifest()
    verified = verify_workload_identity(
        identity,
        FixtureProvider(),
        registry,
        now="2026-01-01T00:30:00Z",
        audience="secret-broker",
        deployment_id_hash=identity.deployment_id_hash,
        agent_identity_hash=manifest.agent_identity_hash,
        runtime_manifest_hash=hash_obj(manifest.signed_payload()),
    )
    assert verified.valid
    assert identity.passport_hash == manifest.passport_hash


def test_denied_attestation_cannot_issue_identity() -> None:
    with pytest.raises(ValueError, match="verified attestation"):
        issue_workload_identity(
            _result("denied"),
            _manifest(),
            generate_ephemeral_workload_key(b"x" * 32),
            deployment_id_hash="sha256:" + "d" * 64,
            audience=["broker"],
            valid_from="2026-01-01T00:00:00Z",
            valid_until="2026-01-01T01:00:00Z",
        )


def test_tampered_attestation_cannot_issue_identity() -> None:
    tampered = _result().model_copy(update={"signature": "fixture:tampered"})
    with pytest.raises(ValueError, match="signature-valid attestation"):
        issue_workload_identity(
            tampered,
            _manifest(),
            generate_ephemeral_workload_key(b"t" * 32),
            deployment_id_hash="sha256:" + "d" * 64,
            audience=["broker"],
            valid_from="2026-01-01T00:00:00Z",
            valid_until="2026-01-01T01:00:00Z",
        )


def test_key_reuse_across_deployments_is_rejected() -> None:
    registry = IdentityRegistry()
    key = generate_ephemeral_workload_key(b"r" * 32)
    first = issue_workload_identity(
        _result(),
        _manifest(),
        key,
        deployment_id_hash="sha256:" + "1" * 64,
        audience=["broker"],
        valid_from="2026-01-01T00:00:00Z",
        valid_until="2026-01-01T01:00:00Z",
        registry=registry,
    )
    assert first
    with pytest.raises(ValueError, match="reuse"):
        issue_workload_identity(
            _result(),
            _manifest(),
            key,
            deployment_id_hash="sha256:" + "2" * 64,
            audience=["broker"],
            valid_from="2026-01-01T00:00:00Z",
            valid_until="2026-01-01T01:00:00Z",
            registry=registry,
        )


def test_rotation_revokes_old_identity_and_binds_fresh_key() -> None:
    registry = IdentityRegistry()
    current = _issue(registry)
    rotated = rotate_workload_identity(
        current,
        _result(),
        _manifest(),
        generate_ephemeral_workload_key(b"n" * 32),
        provider=FixtureProvider(),
        registry=registry,
    )
    assert registry.status(current.identity_id) == "revoked"
    assert rotated.rotation == 1
    assert rotated.supersedes_identity_id == current.identity_id
    assert rotated.workload_public_key_hash != current.workload_public_key_hash


def test_suspension_and_destroyed_private_key_fail_closed() -> None:
    registry = IdentityRegistry()
    identity = _issue(registry)
    registry.suspend(identity.identity_id)
    manifest = _manifest()
    result = verify_workload_identity(
        identity,
        FixtureProvider(),
        registry,
        now="2026-01-01T00:30:00Z",
        audience="secret-broker",
        deployment_id_hash=identity.deployment_id_hash,
        agent_identity_hash=identity.agent_identity_hash,
        runtime_manifest_hash=hash_obj(manifest.signed_payload()),
    )
    assert not result.valid
    assert result.status == "suspended"
    key = generate_ephemeral_workload_key(b"z" * 32)
    key.destroy()
    assert not any(key.private_seed)
