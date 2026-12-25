"""Participant inbox deduplication with payload-mismatch detection."""

from __future__ import annotations

from dataclasses import dataclass

from codetrials.transactions.idempotency.fingerprints import IdempotencyFingerprint
from codetrials.transactions.idempotency.receipts import EffectResultReceipt


@dataclass(frozen=True, slots=True)
class InboxDecision:
    status: str
    reason_codes: tuple[str, ...]
    cached_receipt: EffectResultReceipt | None = None


class ParticipantInbox:
    def __init__(self) -> None:
        self._fingerprints: dict[str, IdempotencyFingerprint] = {}
        self._operation_keys: dict[str, str] = {}
        self._results: dict[str, EffectResultReceipt] = {}

    def accept(
        self, fingerprint: IdempotencyFingerprint, *, now: str
    ) -> InboxDecision:
        operation_key = fingerprint.operation_key()
        prior_fingerprint = self._operation_keys.get(operation_key)
        if prior_fingerprint and prior_fingerprint != fingerprint.fingerprint:
            return InboxDecision(
                "payload_mismatch", ("TRANSACTION_IDEMPOTENCY_PAYLOAD_MISMATCH",)
            )
        prior = self._fingerprints.get(fingerprint.fingerprint)
        if prior is not None:
            receipt = self._results.get(fingerprint.fingerprint)
            if receipt and receipt.verified and now < receipt.expires_at:
                return InboxDecision(
                    "duplicate_cached",
                    ("TRANSACTION_DUPLICATE_EFFECT_PREVENTED",),
                    receipt,
                )
            return InboxDecision(
                "duplicate_pending", ("TRANSACTION_DUPLICATE_EFFECT_PREVENTED",)
            )
        self._fingerprints[fingerprint.fingerprint] = fingerprint
        self._operation_keys[operation_key] = fingerprint.fingerprint
        return InboxDecision("accepted", ("TRANSACTION_IDEMPOTENCY_ACCEPTED",))

    def record_result(self, receipt: EffectResultReceipt) -> None:
        if receipt.fingerprint not in self._fingerprints:
            raise ValueError("cannot cache a result for an unseen fingerprint")
        if not receipt.verified:
            raise ValueError("cannot cache an unverified effect result")
        self._results[receipt.fingerprint] = receipt

    def expire(self, *, now: str) -> int:
        expired = [
            fingerprint
            for fingerprint, receipt in self._results.items()
            if now >= receipt.expires_at
        ]
        for fingerprint in expired:
            self._results.pop(fingerprint, None)
        return len(expired)
