from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest

from codetrials.attestation.providers import (
    AwsNitroProvider,
    AzureAttestationProvider,
    ConfidentialContainersProvider,
    EvidenceRequest,
    GcpAttestationProvider,
    NvidiaGpuProvider,
    SpiffeWorkloadProvider,
    provider_compatibility,
)
from codetrials.attestation.providers.cloud import OfflineClaimsProvider


def _request() -> EvidenceRequest:
    return EvidenceRequest(
        nonce="0123456789abcdef",
        workload_key_hash="sha256:" + "c" * 64,
    )


def _base(**updates: object) -> dict[str, object]:
    value: dict[str, object] = {
        "nonce": _request().nonce,
        "issued_at": "2026-01-01T00:00:00Z",
        "platform_category": "fixture",
        "measurements": {"image": "sha256:" + "a" * 64},
        "signature_valid": True,
        "certificate_chain_valid": True,
        "tcb_status": "current",
        "debug": False,
        "freshness_seconds": 3,
        "workload_key_hash": _request().workload_key_hash,
    }
    value.update(updates)
    return value


def test_aws_nitro_verifies_nonce_cose_pcrs_key_and_debug() -> None:
    fixture = cast(
        "dict[str, object]",
        json.loads(
            Path(
                "fixtures/attestation/evidence/cloud-adapter-vectors.json"
            ).read_text(encoding="utf-8")
        )["aws"],
    )
    provider = AwsNitroProvider(fixture)
    evidence = provider.normalize_claims(provider.request_evidence(_request()), _request())
    assert evidence.signature_verified
    assert evidence.certificate_chain_verified
    assert not evidence.debug
    assert evidence.workload_key_hash == _request().workload_key_hash


@pytest.mark.parametrize(
    ("provider", "extra"),
    [
        (
            GcpAttestationProvider,
            {
                "token_format": "eat",
                "eat_claims": {"submod": "confidential-vm"},
            },
        ),
        (
            AzureAttestationProvider,
            {"attestation_type": "sev-snp", "policy_claims": {"debug": False}},
        ),
        (
            NvidiaGpuProvider,
            {
                "firmware_measurement": "sha256:" + "d" * 64,
                "device_certificate_hash": "sha256:" + "e" * 64,
                "confidential_computing_mode": "enabled",
            },
        ),
        (
            ConfidentialContainersProvider,
            {
                "trustee_policy_hash": "sha256:" + "f" * 64,
                "container_image_digest": "sha256:" + "a" * 64,
            },
        ),
    ],
)
def test_offline_cloud_and_gpu_adapters_fail_closed_on_nonce_mismatch(
    provider: type[OfflineClaimsProvider],
    extra: dict[str, object],
) -> None:
    fixture = _base(**extra)
    instance = provider(fixture)
    good = instance.normalize_claims(fixture, _request())
    assert good.signature_verified
    bad_request = _request().model_copy(update={"nonce": "fedcba9876543210"})
    bad = instance.normalize_claims(fixture, bad_request)
    assert not bad.signature_verified
    assert "nonce_mismatch" in bad.limitations


def test_spiffe_binds_source_free_workload_selectors() -> None:
    fixture = _base(
        spiffe_id_hash="sha256:" + "1" * 64,
        svid_hash="sha256:" + "2" * 64,
        node_selectors_hash="sha256:" + "3" * 64,
        workload_selectors_hash="sha256:" + "4" * 64,
        namespace_hash="sha256:" + "5" * 64,
        service_account_hash="sha256:" + "6" * 64,
        container_image_digest="sha256:" + "7" * 64,
        process_identity_hash="sha256:" + "8" * 64,
    )
    evidence = SpiffeWorkloadProvider(fixture).normalize_claims(fixture, _request())
    assert evidence.signature_verified
    assert not evidence.hardware_backed


def test_compatibility_matrix_contains_every_adapter_status() -> None:
    fixture = _base()
    providers: list[OfflineClaimsProvider] = [
        AwsNitroProvider(fixture),
        GcpAttestationProvider(fixture),
        AzureAttestationProvider(fixture),
        SpiffeWorkloadProvider(fixture),
        NvidiaGpuProvider(fixture),
        ConfidentialContainersProvider(fixture),
    ]
    matrix = provider_compatibility(providers)
    assert len(matrix) == 6
    assert all(item["status"] in {
        "offline_verified",
        "fixture_validated",
        "experimental",
        "delegated_verification",
    } for item in matrix)
