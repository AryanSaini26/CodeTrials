from __future__ import annotations

import pytest

from codetrials.exchange.signing import FixtureProvider
from codetrials.transactions.reconciliation import (
    FixtureReconciliationProbe,
    build_reconciliation_record,
    build_repair_plan,
    reconcile_outcome,
    verify_reconciliation_record,
)
from codetrials.transactions.reconciliation.operator import resolve_by_operator
from codetrials.transactions.reconciliation.retry import require_safe_retry


def _decision(**kwargs: object):
    probe = FixtureReconciliationProbe(**kwargs)  # type: ignore[arg-type]
    evidence = probe.inspect(
        transaction_id="transaction-1",
        step_id="release",
        participant_id="release-service",
        fingerprint="sha256:fingerprint",
    )
    return reconcile_outcome(evidence)


@pytest.mark.parametrize(
    ("kwargs", "expected"),
    [
        ({"state": "not_applied"}, "definitely_not_applied"),
        ({"state": "applied", "effect_hash": "sha256:effect"}, "definitely_applied"),
        ({"partial_indicators": ["one_of_two"]}, "partially_applied"),
        ({"duplicate_prevented": True}, "duplicate_prevented"),
        ({"compensated": True}, "compensated"),
        ({"state": "unclassified"}, "unknown"),
        ({"reachable": False}, "participant_unreachable"),
        ({"state": "operator_review"}, "professional_or_operator_review_required"),
    ],
)
def test_all_outcome_categories(kwargs: dict[str, object], expected: str) -> None:
    assert _decision(**kwargs).outcome == expected


def test_unknown_outcome_blocks_retry_and_generates_operator_repair() -> None:
    decision = _decision(state="unclassified")
    assert not decision.retry_allowed
    with pytest.raises(ValueError, match="unsafe retry"):
        require_safe_retry(decision)
    plan = build_repair_plan(decision)
    assert plan[0].kind == "request_evidence"
    assert plan[0].requires_operator
    resolution = resolve_by_operator(
        decision,
        operator_hash="sha256:operator",
        resolution_category="confirmed_not_applied",
        additional_evidence_hashes=["sha256:evidence"],
        resolved_at="2026-08-01T13:00:00Z",
    )
    assert len(resolution.resolution_hash) == 64


def test_definitely_not_applied_allows_retry_and_record_is_signed() -> None:
    decision = _decision(state="not_applied")
    require_safe_retry(decision)
    plan = build_repair_plan(decision)
    assert plan[0].kind == "retry_safely"
    provider = FixtureProvider()
    record = build_reconciliation_record(
        plan_hash="sha256:plan",
        decision=decision,
        repair_plan=plan,
        recorded_at="2026-08-01T13:00:00Z",
        provider=provider,
    )
    assert verify_reconciliation_record(record, provider)
