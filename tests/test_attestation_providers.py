from __future__ import annotations

import json
from pathlib import Path
from typing import cast

from codetrials.attestation.providers import (
    DeterministicFixtureProvider,
    EvidenceRequest,
    SoftwareEmulatedProvider,
    TpmQuoteProvider,
    provider_compatibility,
)


def _request() -> EvidenceRequest:
    return EvidenceRequest(
        nonce="0123456789abcdef",
        expected_measurements={"artifact": "sha256:" + "2" * 64},
    )


def test_fixture_provider_collects_and_normalizes_golden_evidence() -> None:
    provider = DeterministicFixtureProvider()
    raw = provider.request_evidence(_request())
    evidence = provider.normalize_claims(raw, _request())
    assert evidence.signature_verified
    assert evidence.certificate_chain_verified
    assert evidence.nonce == _request().nonce
    assert evidence.hardware_backed is False


def test_software_emulation_never_claims_hardware_backing() -> None:
    provider = SoftwareEmulatedProvider()
    evidence = provider.normalize_claims(provider.request_evidence(_request()), _request())
    assert provider.capabilities().hardware_backed is False
    assert evidence.hardware_backed is False
    assert "not_eligible_for_production_admission" in evidence.limitations


def test_tpm_fixture_binds_pcr_nonce_event_log_and_key_reference() -> None:
    provider = TpmQuoteProvider()
    raw = provider.request_evidence(_request())
    assert raw["pcr_selection"] == ["artifact"]
    assert raw["nonce"] == _request().nonce
    assert provider.verify_signature(raw)


def test_provider_compatibility_is_stable_and_source_free() -> None:
    matrix = provider_compatibility(
        [SoftwareEmulatedProvider(), DeterministicFixtureProvider(), TpmQuoteProvider()]
    )
    assert [item["provider"] for item in matrix] == [
        "fixture",
        "software-emulated",
        "tpm-quote",
    ]
    assert "secret" not in json.dumps(matrix).lower()


def test_golden_vector_is_offline_and_matches_contract() -> None:
    payload = cast(
        "dict[str, object]",
        json.loads(
            Path("fixtures/attestation/evidence/fixture-golden.json").read_text(
                encoding="utf-8"
            )
        ),
    )
    request = _request()
    payload["fixture_signature"] = DeterministicFixtureProvider().request_evidence(
        request
    )["fixture_signature"]
    evidence = DeterministicFixtureProvider().normalize_claims(payload, request)
    assert evidence.measurements == request.expected_measurements
