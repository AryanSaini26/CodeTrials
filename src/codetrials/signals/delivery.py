"""Push/poll delivery, retry/backoff, and dead-letter handling (v4.4, Trials 025-029).

Delivery is **dry-run by default**; a live push requires an explicitly confirmed config and a safe
endpoint (:func:`codetrials.signals.transmitter.metadata.assert_safe_endpoint` blocks non-HTTPS,
loopback, link-local, private, and non-443 endpoints — SSRF protection). Delivery records are
source-free (event hash, stream hash, status, attempt) and never contain endpoint URLs or tokens. A
delivery failure can never weaken the receiver's existing access restrictions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

from codetrials.exchange.common import hash_obj

# Failure categories.
_RETRYABLE = frozenset({"timeout", "connection", "server_5xx", "rate_limited"})
_PERMANENT = frozenset({"unsafe_endpoint", "unauthorized", "client_4xx", "malformed"})


def _token_hash(token: object) -> str:
    return "sha256:" + hash_obj(token)


@dataclass(frozen=True, slots=True)
class DeliveryRecord:
    event_hash: str
    stream_hash: str
    status: str  # dry_run | delivered | retry | dead_letter | blocked
    attempt: int
    reason_codes: tuple[str, ...]

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "event_hash": self.event_hash,
            "stream_hash": self.stream_hash,
            "delivery_status": self.status,
            "attempt": self.attempt,
            "reason_codes": list(self.reason_codes),
            "label": "local_demo",
        }


def push_delivery(
    token: object, *, stream: dict[str, object], endpoint: str = "", dry_run: bool = True,
    production: bool = False, allow_loopback: bool = False, attempt: int = 1,
) -> DeliveryRecord:
    """Record a push delivery. Dry-run by default; live push validates the endpoint (SSRF)."""
    stream_hash = str(stream.get("stream_hash", hash_obj(stream)))
    event_hash = _token_hash(token)
    if dry_run or not endpoint:
        return DeliveryRecord(event_hash, stream_hash, "dry_run", attempt,
                              ("SIGNAL_POLICY_NO_CHANGE",))
    # Live push: the endpoint must be safe. (Network I/O is out of scope / mocked in tests.)
    from codetrials.signals.transmitter.metadata import assert_safe_endpoint

    try:
        assert_safe_endpoint(endpoint, production=production, allow_loopback=allow_loopback)
    except ValueError:
        return DeliveryRecord(event_hash, stream_hash, "blocked", attempt,
                              ("SIGNAL_DELIVERY_BLOCKED",))
    return DeliveryRecord(event_hash, stream_hash, "delivered", attempt,
                          ("SIGNAL_EVENT_VERIFIED",))


def retry_delay_seconds(attempt: int, *, base: float = 1.0, cap: float = 60.0,
                        jitter: float = 0.0) -> float:
    """Bounded exponential backoff with optional deterministic jitter."""
    delay = min(cap, base * (2 ** max(0, attempt - 1)))
    return delay + jitter


def is_retryable(failure_category: str) -> bool:
    return failure_category in _RETRYABLE


def next_delivery_state(failure_category: str, *, attempt: int, max_attempts: int = 5) -> str:
    """Decide the next delivery state after a failure (fail closed to dead_letter)."""
    if failure_category in _PERMANENT:
        return "dead_letter"
    if failure_category in _RETRYABLE and attempt < max_attempts:
        return "retry"
    return "dead_letter"


@dataclass(frozen=True, slots=True)
class DeadLetter:
    event_hash: str
    stream_hash: str
    failure_category: str
    attempt_count: int
    final_status: str
    reason_codes: tuple[str, ...]
    next_operator_action: str

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "event_hash": self.event_hash,
            "stream_hash": self.stream_hash,
            "failure_category": self.failure_category,
            "attempt_count": self.attempt_count,
            "final_status": self.final_status,
            "reason_codes": list(self.reason_codes),
            "next_operator_action": self.next_operator_action,
            "label": "local_demo",
        }


def dead_letter(record: DeliveryRecord, failure_category: str) -> DeadLetter:
    """Build a source-free dead-letter record (no raw tokens or endpoints)."""
    return DeadLetter(
        event_hash=record.event_hash, stream_hash=record.stream_hash,
        failure_category=failure_category, attempt_count=record.attempt,
        final_status="dead_letter", reason_codes=("SIGNAL_DELIVERY_DEAD_LETTER",),
        next_operator_action="inspect the stream and re-poll after resolving the receiver endpoint")


def poll_fixture(queue: object, *, cursor: int = 0, batch_size: int = 10) -> dict[str, object]:
    """Return an ordered batch from a fixture poll queue (replay-safe; no live network)."""
    items = cast("list[object]", queue) if isinstance(queue, list) else []
    batch = items[cursor: cursor + max(1, batch_size)]
    return {
        "schema_version": "1.0",
        "batch": batch,
        "next_cursor": cursor + len(batch),
        "exhausted": cursor + len(batch) >= len(items),
        "label": "local_demo",
    }
