"""Reservation v1 lifecycle with explicit terminal states."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import make_id
from codetrials.transactions.models import utc_now

ReservationState = Literal["requested", "active", "consumed", "released", "expired", "invalid"]


class Reservation(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    reservation_id: str
    transaction_id: str
    step_id: str
    participant_id: str
    resource_hash: str
    state: ReservationState
    requested_at: str
    expires_at: str
    reservation_hash: str


class ReservationRegistry:
    def __init__(self) -> None:
        self._values: dict[str, Reservation] = {}

    def request(
        self,
        *,
        transaction_id: str,
        step_id: str,
        participant_id: str,
        resource_hash: str,
        expires_at: str,
        now: str | None = None,
    ) -> Reservation:
        from codetrials.exchange.common import hash_obj

        requested_at = now or utc_now()
        seed = [transaction_id, step_id, participant_id, resource_hash]
        value = Reservation(
            reservation_id=make_id("reservation", seed),
            transaction_id=transaction_id,
            step_id=step_id,
            participant_id=participant_id,
            resource_hash=resource_hash,
            state="requested",
            requested_at=requested_at,
            expires_at=expires_at,
            reservation_hash=hash_obj(seed),
        )
        self._values[value.reservation_id] = value
        return value

    def transition(
        self, reservation_id: str, target: ReservationState, *, now: str
    ) -> Reservation:
        current = self.get(reservation_id)
        allowed: dict[str, set[str]] = {
            "requested": {"active", "invalid", "expired"},
            "active": {"consumed", "released", "expired", "invalid"},
        }
        if target not in allowed.get(current.state, set()):
            raise ValueError(f"invalid reservation transition: {current.state} -> {target}")
        if now >= current.expires_at and target not in {"expired", "invalid"}:
            raise ValueError("reservation has expired")
        updated = current.model_copy(update={"state": target})
        self._values[reservation_id] = updated
        return updated

    def get(self, reservation_id: str) -> Reservation:
        try:
            return self._values[reservation_id]
        except KeyError as error:
            raise ValueError(f"unknown reservation: {reservation_id}") from error

    def active(self) -> tuple[Reservation, ...]:
        return tuple(
            value for value in self._values.values() if value.state == "active"
        )
