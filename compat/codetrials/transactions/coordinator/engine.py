"""Small deterministic coordinator facade; durable backends may schedule this semantic core."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from codetrials.transactions.coordinator.commit import commit_prepared
from codetrials.transactions.coordinator.prepare import prepare_transaction
from codetrials.transactions.coordinator.protocol import (
    CommitResult,
    PrepareResult,
    TransactionParticipant,
)
from codetrials.transactions.coordinator.state_machine import finalize_transaction
from codetrials.transactions.plans.schema import TransactionPlan


@dataclass(frozen=True, slots=True)
class CoordinationResult:
    transaction_id: str
    final_state: str
    prepared: dict[str, PrepareResult]
    committed: dict[str, CommitResult]
    reason_codes: tuple[str, ...]


class TransactionCoordinator:
    def __init__(
        self,
        plan: TransactionPlan,
        plan_hash: str,
        participants: Mapping[str, TransactionParticipant],
    ) -> None:
        self.plan = plan
        self.plan_hash = plan_hash
        self.participants = participants

    def execute_fixture(
        self,
        *,
        transaction_id: str,
        fingerprints: dict[str, str],
        permit_hashes: dict[str, str],
        approvals: set[str],
        requested_at: str,
    ) -> CoordinationResult:
        prepared = prepare_transaction(
            transaction_id=transaction_id,
            plan=self.plan,
            plan_hash=self.plan_hash,
            participants=self.participants,
            fingerprints=fingerprints,
            requested_at=requested_at,
        )
        committed = commit_prepared(
            transaction_id=transaction_id,
            plan=self.plan,
            plan_hash=self.plan_hash,
            participants=self.participants,
            prepared=prepared,
            fingerprints=fingerprints,
            permit_hashes=permit_hashes,
            approvals=approvals,
            requested_at=requested_at,
        )
        final_state, reasons = finalize_transaction(self.plan, committed)
        return CoordinationResult(
            transaction_id=transaction_id,
            final_state=final_state,
            prepared=prepared,
            committed=committed,
            reason_codes=reasons,
        )
