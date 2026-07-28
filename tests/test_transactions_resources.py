from __future__ import annotations

import pytest

from codetrials.transactions.resources.conflicts import detect_deadlock, reservation_conflicts
from codetrials.transactions.resources.fencing import FencingRegistry
from codetrials.transactions.resources.identifiers import identify_resource
from codetrials.transactions.resources.leases import LeaseRegistry
from codetrials.transactions.resources.preconditions import (
    capture_precondition,
    verify_precondition,
)
from codetrials.transactions.resources.reservations import Reservation, ReservationRegistry
from codetrials.transactions.resources.versions import capture_version


def test_all_precondition_kinds_capture_and_verify_source_free() -> None:
    resource = identify_resource("repository", {"anonymous": "release-repo"})
    kinds = (
        "version_equality",
        "etag",
        "commit_sha",
        "row_version",
        "object_generation",
        "state_category",
        "existence",
        "nonexistence",
        "capacity",
        "policy_state",
    )
    for kind in kinds:
        version = capture_version(
            resource, kind, {"value": kind}, captured_at="2026-08-01T12:00:00Z"
        )
        precondition = capture_precondition(version)
        assert verify_precondition(precondition, version)["status"] == "passed"
        changed = version.model_copy(update={"value_hash": "sha256:changed"})
        assert verify_precondition(precondition, changed)["status"] == "failed"


def test_reservation_lifecycle_and_expiry() -> None:
    registry = ReservationRegistry()
    value = registry.request(
        transaction_id="transaction-a",
        step_id="step-a",
        participant_id="participant-a",
        resource_hash="sha256:resource",
        now="2026-08-01T12:00:00Z",
        expires_at="2026-08-01T12:10:00Z",
    )
    active = registry.transition(value.reservation_id, "active", now="2026-08-01T12:00:01Z")
    assert active.state == "active"
    consumed = registry.transition(
        value.reservation_id, "consumed", now="2026-08-01T12:00:02Z"
    )
    assert consumed.state == "consumed"
    with pytest.raises(ValueError, match="invalid reservation transition"):
        registry.transition(value.reservation_id, "released", now="2026-08-01T12:00:03Z")


def test_lease_renewal_and_stale_fencing_token_rejected() -> None:
    reservations = ReservationRegistry()
    value = reservations.request(
        transaction_id="transaction-a",
        step_id="step-a",
        participant_id="participant-a",
        resource_hash="sha256:resource",
        now="2026-08-01T12:00:00Z",
        expires_at="2026-08-01T12:20:00Z",
    )
    active = reservations.transition(
        value.reservation_id, "active", now="2026-08-01T12:00:01Z"
    )
    fencing = FencingRegistry()
    leases = LeaseRegistry(fencing)
    first = leases.issue(
        active,
        coordinator_hash="sha256:coordinator-a",
        now="2026-08-01T12:00:02Z",
        expires_at="2026-08-01T12:10:00Z",
    )
    leases.renew(
        first.lease_id,
        now="2026-08-01T12:05:00Z",
        expires_at="2026-08-01T12:15:00Z",
    )
    second = leases.issue(
        active,
        coordinator_hash="sha256:coordinator-b",
        now="2026-08-01T12:06:00Z",
        expires_at="2026-08-01T12:16:00Z",
    )
    with pytest.raises(ValueError, match="stale fencing token"):
        leases.require_commit_authority(first.lease_id, now="2026-08-01T12:07:00Z")
    assert leases.require_commit_authority(
        second.lease_id, now="2026-08-01T12:07:00Z"
    ).fencing_token == 2


def test_concurrent_conflict_and_deadlock_detection() -> None:
    registry = ReservationRegistry()
    active: list[Reservation] = []
    for transaction in ("a", "b"):
        value = registry.request(
            transaction_id=transaction,
            step_id=f"step-{transaction}",
            participant_id="participant",
            resource_hash="sha256:shared",
            now="2026-08-01T12:00:00Z",
            expires_at="2026-08-01T12:10:00Z",
        )
        active.append(
            registry.transition(
                value.reservation_id, "active", now="2026-08-01T12:00:01Z"
            )
        )
    assert len(reservation_conflicts(tuple(active))) == 1
    assert detect_deadlock({"a": {"b"}, "b": {"a"}}) == ("a", "b")
    assert not detect_deadlock({"a": {"b"}, "b": set()})
