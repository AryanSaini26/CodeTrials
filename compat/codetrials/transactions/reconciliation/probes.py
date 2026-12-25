"""Participant reconciliation probe protocol and deterministic fixture."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from codetrials.exchange.common import hash_obj
from codetrials.transactions.reconciliation.outcomes import ReconciliationEvidence


@runtime_checkable
class ReconciliationProbe(Protocol):
    def inspect(
        self,
        *,
        transaction_id: str,
        step_id: str,
        participant_id: str,
        fingerprint: str,
    ) -> ReconciliationEvidence: ...


class FixtureReconciliationProbe:
    def __init__(
        self,
        *,
        reachable: bool = True,
        state: str = "not_applied",
        effect_hash: str = "",
        duplicate_prevented: bool = False,
        compensated: bool = False,
        partial_indicators: list[str] | None = None,
    ) -> None:
        self.reachable = reachable
        self.state = state
        self.effect_hash = effect_hash
        self.duplicate_prevented = duplicate_prevented
        self.compensated = compensated
        self.partial_indicators = partial_indicators or []

    def inspect(
        self,
        *,
        transaction_id: str,
        step_id: str,
        participant_id: str,
        fingerprint: str,
    ) -> ReconciliationEvidence:
        values = {
            "transaction_id": transaction_id,
            "step_id": step_id,
            "participant_id": participant_id,
            "fingerprint": fingerprint,
            "reachable": self.reachable,
            "state": self.state,
            "effect_hash": self.effect_hash,
            "duplicate_prevented": self.duplicate_prevented,
            "compensated": self.compensated,
            "partial_indicators": self.partial_indicators,
        }
        return ReconciliationEvidence(
            transaction_id=transaction_id,
            step_id=step_id,
            participant_id=participant_id,
            fingerprint=fingerprint,
            reachable=self.reachable,
            observed_effect_hash=self.effect_hash,
            observed_state_category=self.state,
            duplicate_prevented=self.duplicate_prevented,
            compensation_confirmed=self.compensated,
            partial_indicators=self.partial_indicators,
            evidence_hash=hash_obj(values),
        )

