"""No-network Python TwinClient matching the local API semantics."""

from pathlib import Path

from codetrials.twin.api import TWIN_API_AREAS
from codetrials.twin.commercial import recommended_verification_pilot
from codetrials.twin.pilot import twin_pilot_appliance
from codetrials.twin.readiness import (
    overall_status,
    readiness_summary,
    twin_readiness,
)
from codetrials.twin.verifier import verify_twin_payload


class TwinClient:
    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root

    def areas(self) -> list[str]:
        return list(TWIN_API_AREAS)

    def readiness(self) -> dict[str, object]:
        checks = twin_readiness(self.repo_root)
        return {
            "status": overall_status(self.repo_root, checks),
            "summary": readiness_summary(checks),
            "checks": [check.to_public_dict() for check in checks],
        }

    def area(self, name: str) -> dict[str, object]:
        if name not in TWIN_API_AREAS:
            raise ValueError("unknown Twin API area")
        return {
            "area": name,
            "status": "available",
            "mode": "offline_first",
        }

    def verify(self, payload: dict[str, object]) -> dict[str, object]:
        result = verify_twin_payload(payload)
        return {
            "ok": result.ok,
            "artifact_type": result.artifact_type,
            "summary": result.summary,
            "details": list(result.details),
        }

    def pilot_appliance(self) -> dict[str, object]:
        return twin_pilot_appliance()

    def commercial_offer(self) -> dict[str, object]:
        return recommended_verification_pilot().model_dump(mode="json")
