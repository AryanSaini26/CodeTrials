"""Expiring leases bound to reservations and fencing tokens."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict

from codetrials.exchange.common import make_id
from codetrials.transactions.resources.fencing import FencingRegistry
from codetrials.transactions.resources.reservations import Reservation


class ResourceLease(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal["1"] = "1"
    lease_id: str
    reservation_id: str
    resource_hash: str
    coordinator_hash: str
    fencing_token: int
    issued_at: str
    expires_at: str
    state: Literal["active", "released", "expired"] = "active"


class LeaseRegistry:
    def __init__(self, fencing: FencingRegistry | None = None) -> None:
        self.fencing = fencing or FencingRegistry()
        self._leases: dict[str, ResourceLease] = {}

    def issue(
        self,
        reservation: Reservation,
        *,
        coordinator_hash: str,
        now: str,
        expires_at: str,
    ) -> ResourceLease:
        if reservation.state != "active":
            raise ValueError("lease requires an active reservation")
        if now >= expires_at or expires_at > reservation.expires_at:
            raise ValueError("lease expiry must be within the active reservation")
        token = self.fencing.issue(reservation.resource_hash)
        lease = ResourceLease(
            lease_id=make_id(
                "lease", [reservation.reservation_id, coordinator_hash, token]
            ),
            reservation_id=reservation.reservation_id,
            resource_hash=reservation.resource_hash,
            coordinator_hash=coordinator_hash,
            fencing_token=token,
            issued_at=now,
            expires_at=expires_at,
        )
        self._leases[lease.lease_id] = lease
        return lease

    def renew(self, lease_id: str, *, now: str, expires_at: str) -> ResourceLease:
        lease = self.get(lease_id)
        if lease.state != "active" or now >= lease.expires_at or expires_at <= now:
            raise ValueError("cannot renew expired or inactive lease")
        renewed = lease.model_copy(update={"expires_at": expires_at})
        self._leases[lease_id] = renewed
        return renewed

    def require_commit_authority(self, lease_id: str, *, now: str) -> ResourceLease:
        lease = self.get(lease_id)
        if lease.state != "active" or now >= lease.expires_at:
            raise ValueError("lease expired")
        self.fencing.require_current(lease.resource_hash, lease.fencing_token)
        return lease

    def get(self, lease_id: str) -> ResourceLease:
        try:
            return self._leases[lease_id]
        except KeyError as error:
            raise ValueError(f"unknown lease: {lease_id}") from error
