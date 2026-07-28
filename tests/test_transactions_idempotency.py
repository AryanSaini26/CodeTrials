from __future__ import annotations

import pytest

from codetrials.transactions.idempotency import (
    ParticipantInbox,
    TransactionalOutbox,
    build_fingerprint,
)
from codetrials.transactions.idempotency.dedup import (
    may_execute,
    must_return_cached_result,
)
from codetrials.transactions.idempotency.expiry import IdempotencyRetention
from codetrials.transactions.idempotency.receipts import build_result_receipt


def _fingerprint(arguments_hash: str = "sha256:args"):
    return build_fingerprint(
        transaction_id="transaction-1",
        step_id="step-1",
        participant_id="participant-1",
        operation_category="create_check",
        resource_hash="sha256:resource",
        arguments_hash=arguments_hash,
        plan_version=1,
    )


def test_fingerprint_is_deterministic_and_binds_arguments_and_plan() -> None:
    first = _fingerprint()
    assert first == _fingerprint()
    assert first.fingerprint != _fingerprint("sha256:changed").fingerprint
    changed_plan = first.model_copy(update={"plan_version": 2, "fingerprint": ""})
    rebuilt = build_fingerprint(
        **changed_plan.model_dump(exclude={"fingerprint", "schema_version"})
    )
    assert rebuilt.fingerprint != first.fingerprint


def test_inbox_prevents_duplicate_and_returns_verified_cached_result() -> None:
    inbox = ParticipantInbox()
    fingerprint = _fingerprint()
    assert may_execute(inbox.accept(fingerprint, now="2026-08-01T12:00:00Z"))
    pending = inbox.accept(fingerprint, now="2026-08-01T12:00:01Z")
    assert pending.status == "duplicate_pending"
    receipt = build_result_receipt(
        fingerprint=fingerprint.fingerprint,
        result={"outcome_category": "check_created"},
        outcome_category="definitely_applied",
        recorded_at="2026-08-01T12:00:02Z",
        expires_at="2026-08-02T12:00:00Z",
        verified=True,
    )
    inbox.record_result(receipt)
    duplicate = inbox.accept(fingerprint, now="2026-08-01T12:01:00Z")
    assert must_return_cached_result(duplicate)
    assert duplicate.cached_receipt == receipt


def test_payload_mismatch_fails_closed() -> None:
    inbox = ParticipantInbox()
    inbox.accept(_fingerprint(), now="2026-08-01T12:00:00Z")
    mismatch = inbox.accept(
        _fingerprint("sha256:different"), now="2026-08-01T12:00:01Z"
    )
    assert mismatch.status == "payload_mismatch"
    assert "TRANSACTION_IDEMPOTENCY_PAYLOAD_MISMATCH" in mismatch.reason_codes


def test_transactional_outbox_deduplicates_and_confirms() -> None:
    outbox = TransactionalOutbox()
    def stage(message: object):
        return outbox.stage(
            transaction_id="transaction-1",
            step_id="step-1",
            participant_id="participant-1",
            fingerprint=_fingerprint().fingerprint,
            message=message,
            created_at="2026-08-01T12:00:00Z",
        )

    entry = stage({"operation": "create_check"})
    assert stage({"operation": "create_check"}) == entry
    with pytest.raises(ValueError, match="payload mismatch"):
        stage({"operation": "different"})
    assert outbox.transition(entry.outbox_id, "sent").state == "sent"
    assert outbox.transition(entry.outbox_id, "confirmed").state == "confirmed"
    assert not outbox.pending()


def test_retention_and_unverified_cache_fail_closed() -> None:
    policy = IdempotencyRetention()
    policy.validate(86_400)
    with pytest.raises(ValueError, match="outside"):
        policy.validate(60)
    inbox = ParticipantInbox()
    fingerprint = _fingerprint()
    inbox.accept(fingerprint, now="2026-08-01T12:00:00Z")
    receipt = build_result_receipt(
        fingerprint=fingerprint.fingerprint,
        result={},
        outcome_category="unknown",
        recorded_at="2026-08-01T12:00:01Z",
        expires_at="2026-08-02T12:00:00Z",
        verified=False,
    )
    with pytest.raises(ValueError, match="unverified"):
        inbox.record_result(receipt)
