"""Local Python SDK facade for v4.8 attestation semantics."""

from __future__ import annotations

from pathlib import Path

from codetrials.attestation.api import ATTESTATION_API_AREAS
from codetrials.attestation.commercial import recommended_attested_runtime_pilot
from codetrials.attestation.providers import (
    DeterministicFixtureProvider,
    SoftwareEmulatedProvider,
    TpmQuoteProvider,
    provider_compatibility,
)
from codetrials.attestation.readiness import (
    attestation_readiness,
    overall_status,
    readiness_summary,
)
from codetrials.attestation.verifier import (
    attestation_verifier_dict,
    verify_attestation_payload,
)


class AttestationClient:
    """No-network client with the same area and result vocabulary as the local API."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root

    def areas(self) -> list[str]:
        return list(ATTESTATION_API_AREAS)

    def readiness(self) -> dict[str, object]:
        checks = attestation_readiness(self.repo_root)
        return {
            "status": overall_status(self.repo_root, checks),
            "summary": readiness_summary(checks),
            "checks": [check.to_public_dict() for check in checks],
        }

    def provider_status(self) -> list[dict[str, object]]:
        return provider_compatibility(
            [
                DeterministicFixtureProvider(),
                SoftwareEmulatedProvider(),
                TpmQuoteProvider(),
            ]
        )

    def verify(self, payload: dict[str, object]) -> dict[str, object]:
        result = verify_attestation_payload(payload)
        if result is None:
            raise ValueError("unrecognized attestation artifact")
        return attestation_verifier_dict(result)

    def area(self, name: str) -> dict[str, object]:
        if name not in ATTESTATION_API_AREAS:
            raise ValueError("unknown attestation area")
        return {
            "area": name,
            "status": "available",
            "mode": "offline_first",
        }

    def commercial_offer(self) -> dict[str, object]:
        return recommended_attested_runtime_pilot().model_dump(mode="json")


__all__ = ["AttestationClient"]
