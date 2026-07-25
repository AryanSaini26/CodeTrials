from __future__ import annotations

from codetrials.attestation.identity import AttestedWorkloadIdentity, IdentityRegistry
from codetrials.attestation.manifests import RuntimeManifestInput, build_runtime_manifest
from codetrials.attestation.manifests.runtime import ModelIdentity, ToolBundleIdentity
from codetrials.attestation.monitoring import (
    ReattestationSchedule,
    RuntimeSnapshot,
    apply_drift_enforcement,
    approve_drift,
    compare_runtime_state,
    drift_signals,
    run_scheduled_reattest,
)
from codetrials.attestation.providers import (
    DeterministicFixtureProvider,
    EvidenceRequest,
)
from codetrials.attestation.secrets import FixtureSecretStore, SecretReleaseBroker
from codetrials.exchange.common import hash_obj
from codetrials.exchange.signing import FixtureProvider
from codetrials.signals.events.model import validate_event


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
            configuration={},
            policy={},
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


def _identity(key_hash: str = "sha256:" + "a" * 64) -> AttestedWorkloadIdentity:
    signer = FixtureProvider()
    unsigned = AttestedWorkloadIdentity(
        identity_id="identity-" + key_hash[-4:],
        deployment_id_hash="sha256:" + "b" * 64,
        agent_identity_hash="sha256:" + "1" * 64,
        runtime_id="runtime",
        runtime_manifest_hash=hash_obj(_manifest().signed_payload()),
        attestation_result_hash="sha256:" + "c" * 64,
        passport_hash="sha256:" + "7" * 64,
        agent_card_hash="sha256:" + "8" * 64,
        authority_hash="sha256:" + "9" * 64,
        workload_public_key_hex="ab" * 32,
        workload_public_key_hash=key_hash,
        valid_from="2026-01-01T00:00:00Z",
        valid_until="2026-01-01T01:00:00Z",
        audience=["broker"],
        signer=signer.public_material(),
        signature="pending",
    )
    return unsigned.model_copy(
        update={"signature": signer.sign(unsigned.signed_payload())}
    )


def _snapshot(identity: AttestedWorkloadIdentity) -> RuntimeSnapshot:
    provider = DeterministicFixtureProvider()
    request = EvidenceRequest(
        nonce="0123456789abcdef",
        expected_measurements={"artifact": "sha256:" + "2" * 64},
    )
    evidence = provider.normalize_claims(provider.request_evidence(request), request)
    return RuntimeSnapshot(
        snapshot_id="snapshot-" + identity.identity_id,
        captured_at="2026-01-01T00:10:00Z",
        evidence=evidence,
        manifest=_manifest(),
        workload_identity_hash=hash_obj(identity.model_dump(mode="json")),
        workload_key_hash=identity.workload_public_key_hash,
    )


def test_scheduled_reattestation_collects_when_due() -> None:
    snapshot = run_scheduled_reattest(
        ReattestationSchedule(
            schedule_id="schedule",
            interval_seconds=60,
            last_attested_at="2026-01-01T00:09:00Z",
            next_attestation_at="2026-01-01T00:10:00Z",
        ),
        DeterministicFixtureProvider(),
        EvidenceRequest(
            nonce="0123456789abcdef",
            expected_measurements={"artifact": "sha256:" + "2" * 64},
        ),
        _manifest(),
        _identity(),
        captured_at="2026-01-01T00:10:00Z",
    )
    assert snapshot.available
    assert snapshot.evidence is not None


def test_expected_key_rotation_and_approved_update_are_nonblocking() -> None:
    previous = _snapshot(_identity())
    current = _snapshot(_identity("sha256:" + "d" * 64))
    rotation = compare_runtime_state(
        previous,
        current,
        expected_key_rotation=True,
    )
    assert rotation.status == "expected_rotation"
    approved = compare_runtime_state(
        previous,
        current,
        approved_changes=["workload_key_change"],
    )
    assert approved.status == "approved_update"


def test_debug_drift_suspends_identity_and_revokes_secret_release() -> None:
    identity = _identity()
    previous = _snapshot(identity)
    current = _snapshot(identity)
    assert current.evidence is not None
    current.evidence.debug = True
    report = compare_runtime_state(previous, current)
    assert report.status == "compromise_suspected"
    registry = IdentityRegistry()
    registry.register(identity)
    broker = SecretReleaseBroker(FixtureSecretStore({"fixture": b"private"}))
    enforcement = apply_drift_enforcement(
        report,
        identity,
        registry,
        broker,
        attestation_result_hash="sha256:" + "c" * 64,
    )
    assert registry.status(identity.identity_id) == "suspended"
    assert enforcement.permit_action == "revoke"
    assert enforcement.secret_action == "revoke_future_release"


def test_drift_emits_valid_v44_signal_and_recovery_requires_approval() -> None:
    previous = _snapshot(_identity())
    current = _snapshot(_identity("sha256:" + "d" * 64))
    report = compare_runtime_state(previous, current)
    events = drift_signals(report, current)
    assert events
    assert all(validate_event(item.to_public_dict())["valid"] for item in events)
    assert not approve_drift(report, approval_hash=None).new_baseline_allowed
    assert approve_drift(
        report,
        approval_hash="sha256:" + "e" * 64,
    ).new_baseline_allowed


def test_unavailable_provider_fails_closed() -> None:
    class UnavailableFixture(DeterministicFixtureProvider):
        def detect_availability(self) -> bool:
            return False

    snapshot = run_scheduled_reattest(
        ReattestationSchedule(
            schedule_id="schedule",
            interval_seconds=60,
            last_attested_at="2026-01-01T00:09:00Z",
            next_attestation_at="2026-01-01T00:10:00Z",
        ),
        UnavailableFixture(),
        EvidenceRequest(nonce="0123456789abcdef"),
        _manifest(),
        _identity(),
        captured_at="2026-01-01T00:10:00Z",
    )
    previous = _snapshot(_identity())
    report = compare_runtime_state(previous, snapshot)
    assert report.status == "evidence_unavailable"
