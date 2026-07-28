"""No-network Python TransactionsClient matching the local API semantics."""

from pathlib import Path

from codetrials.transactions.api import TRANSACTION_API_AREAS
from codetrials.transactions.commercial import recommended_transaction_pilot
from codetrials.transactions.pilot import transaction_pilot_appliance
from codetrials.transactions.readiness import (
    overall_status,
    readiness_summary,
    transaction_readiness,
)
from codetrials.transactions.verifier import verify_transaction_payload


class TransactionsClient:
    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root

    def areas(self) -> list[str]:
        return list(TRANSACTION_API_AREAS)

    def readiness(self) -> dict[str, object]:
        checks = transaction_readiness(self.repo_root)
        return {
            "status": overall_status(self.repo_root, checks),
            "summary": readiness_summary(checks),
            "checks": [check.to_public_dict() for check in checks],
        }

    def area(self, name: str) -> dict[str, object]:
        if name not in TRANSACTION_API_AREAS:
            raise ValueError("unknown transaction area")
        return {"area": name, "status": "available", "mode": "offline_first"}

    def verify(self, payload: dict[str, object]) -> dict[str, object]:
        result = verify_transaction_payload(payload)
        if result is None:
            raise ValueError("unrecognized transaction artifact")
        return {
            "ok": result.ok,
            "artifact_type": result.artifact_type,
            "summary": result.summary,
            "details": list(result.details),
        }

    def pilot_appliance(self) -> dict[str, object]:
        return transaction_pilot_appliance()

    def commercial_offer(self) -> dict[str, object]:
        return recommended_transaction_pilot().model_dump(mode="json")

