"""Technical and human-commercial readiness for v4.9."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast

TransactionReadinessState = Literal[
    "technically_incomplete",
    "fixture_research",
    "transaction_offer_ready",
    "qualified_pilot_workflow",
    "paid_transaction_pilot",
    "live_transaction_pilot",
    "annual_integration_proposed",
    "commercially_proven",
    "commercial_validation_failed",
]


@dataclass(frozen=True, slots=True)
class TransactionReadinessCheck:
    name: str
    status: Literal["ok", "warn", "fail"]
    detail: str
    required: bool = True

    def to_public_dict(self) -> dict[str, object]:
        return {
            "name": self.name,
            "status": self.status,
            "detail": self.detail,
            "required": self.required,
        }


_TECHNICAL_PATHS: tuple[tuple[str, str], ...] = (
    ("integration", "docs/v4.9/integration-map.md"),
    ("CLI", "compat/codetrials/transactions/cli.py"),
    ("storage", "compat/codetrials/transactions/storage.py"),
    ("intent", "compat/codetrials/transactions/intents"),
    ("plan", "compat/codetrials/transactions/plans"),
    ("effect contracts", "compat/codetrials/transactions/effects"),
    ("participants", "compat/codetrials/transactions/participants"),
    ("preconditions", "compat/codetrials/transactions/resources/preconditions.py"),
    ("reservations, leases, fencing", "compat/codetrials/transactions/resources"),
    ("journal and replay", "compat/codetrials/transactions/journal"),
    ("idempotency, inbox, outbox", "compat/codetrials/transactions/idempotency"),
    ("prepare, commit, abort", "compat/codetrials/transactions/coordinator"),
    ("compensation", "compat/codetrials/transactions/compensation"),
    ("invariants and approvals", "compat/codetrials/transactions/invariants"),
    ("reconciliation", "compat/codetrials/transactions/reconciliation"),
    ("multi-agent transactions", "compat/codetrials/transactions/multiagent"),
    ("MCP, A2A, participant protocols", "compat/codetrials/transactions/protocols"),
    ("durable backends", "compat/codetrials/transactions/backends"),
    ("telemetry", "compat/codetrials/transactions/telemetry"),
    ("transaction permits", "compat/codetrials/exchange/permits_v2.py"),
    ("transaction receipts", "compat/codetrials/transactions/receipts"),
    ("chaos", "compat/codetrials/transactions/chaos"),
    ("conformance and performance", "compat/codetrials/transactions/conformance"),
    ("API", "compat/codetrials/transactions/api.py"),
    ("SDKs", "sdk/typescript/src/transactions.ts"),
    ("verifier", "compat/codetrials/transactions/verifier.py"),
    ("frontend", "frontend/app/transactions/intent/page.tsx"),
    ("privacy", "compat/codetrials/transactions/privacy.py"),
    ("documentation", "docs/v4.9/architecture.md"),
)

_COMMERCIAL_DEFAULTS: dict[str, object] = {
    "agent_vendor_interviews": 0,
    "enterprise_platform_interviews": 0,
    "durable_execution_partner_interviews": 0,
    "qualified_agent_workflow": False,
    "qualified_enterprise": False,
    "signed_pilot_scope": False,
    "payment_commitment": False,
    "pilot_started": False,
    "pilot_completed": False,
    "annual_proposal": False,
    "annual_purchase_decision": False,
    "reference_permission": False,
    "second_qualified_workflow": False,
    "commercial_validation_failed": False,
}


def transaction_readiness(repo_root: Path) -> list[TransactionReadinessCheck]:
    checks = [
        TransactionReadinessCheck(
            name=f"technical: {name}",
            status="ok" if (repo_root / relative).exists() else "fail",
            detail="implemented" if (repo_root / relative).exists() else f"missing: {relative}",
        )
        for name, relative in _TECHNICAL_PATHS
    ]
    state = commercial_state(load_commercial_evidence(repo_root))
    checks.append(
        TransactionReadinessCheck(
            name="commercial (human): observed transaction pilot evidence",
            status="ok" if state == "commercially_proven" else "warn",
            detail=state,
            required=False,
        )
    )
    return checks


def readiness_summary(checks: list[TransactionReadinessCheck]) -> dict[str, int]:
    return {
        status: sum(check.status == status for check in checks)
        for status in ("ok", "warn", "fail")
    }


def overall_status(
    repo_root: Path, checks: list[TransactionReadinessCheck]
) -> TransactionReadinessState:
    if any(check.required and check.status == "fail" for check in checks):
        return "technically_incomplete"
    return commercial_state(load_commercial_evidence(repo_root))


def load_commercial_evidence(repo_root: Path) -> dict[str, object]:
    path = repo_root / ".codetrials/transactions/private/commercial-evidence.json"
    evidence = dict(_COMMERCIAL_DEFAULTS)
    if not path.is_file() or path.is_symlink():
        return evidence
    try:
        loaded: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return evidence
    if not isinstance(loaded, dict):
        return evidence
    incoming = cast("dict[str, object]", loaded)
    for key, default in _COMMERCIAL_DEFAULTS.items():
        value = incoming.get(key, default)
        if isinstance(default, bool) and isinstance(value, bool):
            evidence[key] = value
        elif isinstance(default, int) and isinstance(value, int) and not isinstance(value, bool):
            evidence[key] = max(0, value)
    return evidence


def commercial_state(evidence: Mapping[str, object]) -> TransactionReadinessState:
    if evidence["commercial_validation_failed"] is True:
        return "commercial_validation_failed"
    if all(
        evidence[key] is True
        for key in (
            "pilot_completed",
            "annual_purchase_decision",
            "reference_permission",
            "second_qualified_workflow",
        )
    ):
        return "commercially_proven"
    if evidence["annual_proposal"] is True:
        return "annual_integration_proposed"
    if evidence["pilot_started"] is True:
        return "live_transaction_pilot"
    if evidence["signed_pilot_scope"] is True and evidence["payment_commitment"] is True:
        return "paid_transaction_pilot"
    if (
        evidence["qualified_agent_workflow"] is True
        and evidence["qualified_enterprise"] is True
    ):
        return "qualified_pilot_workflow"
    if (
        int(cast("int", evidence["agent_vendor_interviews"])) >= 5
        and int(cast("int", evidence["enterprise_platform_interviews"])) >= 5
        and int(cast("int", evidence["durable_execution_partner_interviews"])) >= 3
    ):
        return "transaction_offer_ready"
    return "fixture_research"

