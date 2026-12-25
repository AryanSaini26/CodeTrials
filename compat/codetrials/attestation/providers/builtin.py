"""Offline-first fixture, emulated, and generic TPM providers."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Literal, cast

from codetrials.attestation.providers.models import (
    AttestationEvidence,
    AttestationEvidenceProvider,
    EvidenceRequest,
    ProviderCapabilities,
)
from codetrials.exchange.common import hash_obj


def _now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _mapping(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("evidence must be an object")
    return cast("dict[str, object]", value)


def _measurements(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {
        str(key): str(item)
        for key, item in cast("dict[object, object]", value).items()
    }


def _tcb_status(
    value: object,
) -> Literal["current", "out_of_date", "revoked", "unknown"]:
    if value in {"current", "out_of_date", "revoked"}:
        return cast("Literal['current', 'out_of_date', 'revoked']", value)
    return "unknown"


class DeterministicFixtureProvider:
    """Deterministic evidence for conformance tests; never production evidence."""

    name = "fixture"

    def __init__(self, *, issued_at: str = "2026-01-01T00:00:00Z") -> None:
        self.issued_at = issued_at

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider=self.name,
            status="fixture_validated",
            hardware_backed=False,
            evidence_types=["codetrials-fixture-v1"],
            platform_categories=["fixture-runtime"],
            supports_nonce=True,
            supports_endorsements=True,
            supports_offline_verification=True,
            limitations=["fixture_only", "not_hardware_backed"],
        )

    def detect_availability(self) -> bool:
        return True

    def request_evidence(self, request: EvidenceRequest) -> dict[str, object]:
        claims = {
            "provider": self.name,
            "evidence_type": "codetrials-fixture-v1",
            "nonce": request.nonce,
            "issued_at": self.issued_at,
            "platform": "fixture-runtime",
            "measurements": dict(sorted(request.expected_measurements.items())),
            "workload_key_hash": request.workload_key_hash,
            "debug": False,
            "tcb_status": "current",
            "signature_valid": True,
            "certificate_chain_valid": True,
        }
        return {**claims, "fixture_signature": hash_obj(claims)}

    def retrieve_endorsements(self, raw_evidence: object) -> list[dict[str, str]]:
        del raw_evidence
        return [{"category": "fixture", "status": "test_only"}]

    def verify_signature(self, raw_evidence: object) -> bool:
        raw = _mapping(raw_evidence)
        signature = raw.get("fixture_signature")
        claims = {key: value for key, value in raw.items() if key != "fixture_signature"}
        return signature == hash_obj(claims)

    def verify_certificate_chain(self, raw_evidence: object) -> bool:
        return _mapping(raw_evidence).get("certificate_chain_valid") is True

    def normalize_claims(
        self,
        raw_evidence: object,
        request: EvidenceRequest,
    ) -> AttestationEvidence:
        raw = _mapping(raw_evidence)
        issued_at = str(raw.get("issued_at", self.issued_at))
        return AttestationEvidence(
            provider=self.name,
            evidence_type=str(raw.get("evidence_type", "codetrials-fixture-v1")),
            nonce=str(raw.get("nonce", "")),
            issued_at=issued_at,
            platform_identity_category=str(raw.get("platform", "fixture-runtime")),
            measurements=_measurements(raw.get("measurements")),
            endorsements=self.retrieve_endorsements(raw),
            signature_verified=self.verify_signature(raw),
            certificate_chain_verified=self.verify_certificate_chain(raw),
            tcb_status=_tcb_status(raw.get("tcb_status")),
            debug=bool(raw.get("debug", False)),
            freshness_seconds=0,
            workload_key_hash=(
                str(raw["workload_key_hash"])
                if raw.get("workload_key_hash") is not None
                else None
            ),
            hardware_backed=False,
            limitations=self.capabilities().limitations,
            raw_evidence_hash=hash_obj(raw),
        )


class SoftwareEmulatedProvider(DeterministicFixtureProvider):
    """Local software evidence, explicitly incapable of hardware-backed claims."""

    name = "software-emulated"

    def __init__(self) -> None:
        super().__init__(issued_at=_now())

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider=self.name,
            status="experimental",
            hardware_backed=False,
            evidence_types=["software-emulated-v1"],
            platform_categories=["local-process"],
            supports_nonce=True,
            supports_endorsements=False,
            supports_offline_verification=True,
            limitations=[
                "software_emulated",
                "not_hardware_backed",
                "not_eligible_for_production_admission",
            ],
        )

    def request_evidence(self, request: EvidenceRequest) -> dict[str, object]:
        raw = _mapping(super().request_evidence(request))
        raw["provider"] = self.name
        raw["evidence_type"] = "software-emulated-v1"
        raw["platform"] = "local-process"
        claims = {key: value for key, value in raw.items() if key != "fixture_signature"}
        raw["fixture_signature"] = hash_obj(claims)
        return raw

    def retrieve_endorsements(self, raw_evidence: object) -> list[dict[str, str]]:
        del raw_evidence
        return []


class TpmQuoteProvider(DeterministicFixtureProvider):
    """Generic TPM quote adapter with fixture-backed signature verification."""

    name = "tpm-quote"

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider=self.name,
            status="fixture_validated",
            hardware_backed=False,
            evidence_types=["tpm-quote-v1"],
            platform_categories=["tpm"],
            supports_nonce=True,
            supports_endorsements=True,
            supports_offline_verification=True,
            limitations=["fixture_quote_signature", "live_tpm_collection_not_enabled"],
        )

    def request_evidence(self, request: EvidenceRequest) -> dict[str, object]:
        pcrs = request.expected_measurements or {"pcr0": "sha256:" + "0" * 64}
        claims = {
            "provider": self.name,
            "evidence_type": "tpm-quote-v1",
            "nonce": request.nonce,
            "issued_at": self.issued_at,
            "platform": "tpm",
            "measurements": pcrs,
            "pcr_selection": sorted(pcrs),
            "event_log_hash": hash_obj(pcrs),
            "attestation_key_reference": "fixture-ak",
            "workload_key_hash": request.workload_key_hash,
            "debug": False,
            "tcb_status": "current",
            "certificate_chain_valid": True,
        }
        return {**claims, "fixture_signature": hash_obj(claims)}


def provider_compatibility(
    providers: Sequence[AttestationEvidenceProvider],
) -> list[dict[str, object]]:
    return [
        provider.capabilities().model_dump(mode="json")
        for provider in sorted(
            providers,
            key=lambda item: item.capabilities().provider,
        )
    ]
