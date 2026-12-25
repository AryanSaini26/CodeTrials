"""No-network Python client for the Memory Integrity product surface."""

from pathlib import Path

from codetrials.memory_integrity.api import MEMORY_API_AREAS
from codetrials.memory_integrity.commercial import memory_security_offer
from codetrials.memory_integrity.pilot import memory_pilot_appliance
from codetrials.memory_integrity.readiness import memory_readiness
from codetrials.memory_integrity.verifier import verify_memory_payload


class MemoryIntegrityClient:
    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root.resolve()

    def areas(self) -> list[str]:
        return list(MEMORY_API_AREAS)

    def area(self, name: str) -> dict[str, object]:
        if name not in MEMORY_API_AREAS:
            raise ValueError("unknown Memory Integrity API area")
        return {"area": name, "status": "available", "mode": "offline_first"}

    def verify(self, payload: dict[str, object]) -> dict[str, object]:
        result = verify_memory_payload(payload)
        return {
            "ok": result.ok,
            "artifact_type": result.artifact_type,
            "summary": result.summary,
            "details": list(result.details),
        }

    def readiness(self) -> dict[str, object]:
        return memory_readiness(self.repo_root).model_dump(mode="json")

    def pilot_appliance(self) -> dict[str, object]:
        return memory_pilot_appliance()

    def commercial_offer(self) -> dict[str, object]:
        return memory_security_offer()
