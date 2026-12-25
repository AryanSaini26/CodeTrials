"""Replay prevention, revocation, and posture invalidation (v4.3, Trial 020).

Permits and passports must stop being usable after trust changes. This module provides an atomic
``jti`` replay ledger (single-use and bounded max-use permits, with idempotency-key support), a
revocation store (permits, passports, issuers, keys), and posture-event ingestion (critical finding,
objective breach, evidence expiry, identity revocation, permission expansion, MCP descriptor drift,
tampered evidence, key compromise). The ledger persists to the managed exchange store so it survives
a process restart, and concurrent reuse can never consume a single-use permit twice.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import cast

# Posture events that reduce or invalidate trust.
POSTURE_EVENTS: frozenset[str] = frozenset({
    "critical_finding",
    "assurance_objective_breach",
    "evidence_expiration",
    "identity_revocation",
    "permission_expansion",
    "mcp_descriptor_drift",
    "tampered_evidence",
    "issuer_key_compromise",
})


def _empty_int_map() -> dict[str, int]:
    return {}


def _empty_str_map() -> dict[str, str]:
    return {}


@dataclass(slots=True)
class ReplayLedger:
    """An atomic, restart-safe consume ledger keyed by permit ``jti``."""

    path: Path | None = None
    _consumed: dict[str, int] = field(default_factory=_empty_int_map)
    _idempotency: dict[str, str] = field(default_factory=_empty_str_map)
    _lock: Lock = field(default_factory=Lock)

    def __post_init__(self) -> None:
        if self.path is not None and self.path.is_file():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                raw = {}
            if isinstance(raw, dict):
                data = cast("dict[str, object]", raw)
                consumed = data.get("consumed")
                if isinstance(consumed, dict):
                    self._consumed = {str(k): v if isinstance(v, int) else 0
                                      for k, v in cast("dict[object, object]", consumed).items()}
                idem = data.get("idempotency")
                if isinstance(idem, dict):
                    self._idempotency = {str(k): str(v)
                                         for k, v in cast("dict[object, object]", idem).items()}

    def consume(self, jti: str, *, max_use: int = 1) -> bool:
        """Atomically consume one use of ``jti``; returns ``False`` once the limit is reached."""
        with self._lock:
            used = self._consumed.get(jti, 0)
            if used >= max_use:
                return False
            self._consumed[jti] = used + 1
            self._persist()
            return True

    def is_consumed(self, jti: str, *, max_use: int = 1) -> bool:
        with self._lock:
            return self._consumed.get(jti, 0) >= max_use

    def idempotent(self, idempotency_key: str, result_ref: str) -> str:
        """Return the original result reference for a repeated idempotency key (idempotent)."""
        with self._lock:
            if idempotency_key in self._idempotency:
                return self._idempotency[idempotency_key]
            self._idempotency[idempotency_key] = result_ref
            self._persist()
            return result_ref

    def _persist(self) -> None:
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps({"consumed": self._consumed, "idempotency": self._idempotency},
                       sort_keys=True),
            encoding="utf-8")
        tmp.replace(self.path)  # atomic rename


@dataclass(frozen=True, slots=True)
class RevocationStore:
    revoked_permit_ids: frozenset[str] = frozenset()
    revoked_passport_ids: frozenset[str] = frozenset()
    revoked_issuers: frozenset[str] = frozenset()
    revoked_key_ids: frozenset[str] = frozenset()

    def with_permit(self, permit_id: str) -> RevocationStore:
        return RevocationStore(
            self.revoked_permit_ids | {permit_id}, self.revoked_passport_ids,
            self.revoked_issuers, self.revoked_key_ids)

    def with_passport(self, passport_id: str) -> RevocationStore:
        return RevocationStore(
            self.revoked_permit_ids, self.revoked_passport_ids | {passport_id},
            self.revoked_issuers, self.revoked_key_ids)

    def with_issuer(self, issuer_id: str) -> RevocationStore:
        return RevocationStore(
            self.revoked_permit_ids, self.revoked_passport_ids,
            self.revoked_issuers | {issuer_id}, self.revoked_key_ids)

    def with_key(self, key_id: str) -> RevocationStore:
        return RevocationStore(
            self.revoked_permit_ids, self.revoked_passport_ids,
            self.revoked_issuers, self.revoked_key_ids | {key_id})

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "revoked_permit_ids": sorted(self.revoked_permit_ids),
            "revoked_passport_ids": sorted(self.revoked_passport_ids),
            "revoked_issuers": sorted(self.revoked_issuers),
            "revoked_key_ids": sorted(self.revoked_key_ids),
            "label": "local_demo",
        }


@dataclass(frozen=True, slots=True)
class PostureEvent:
    event_type: str
    subject_hash: str
    severity_bucket: str = "high"

    def invalidates(self) -> bool:
        """Whether this posture event should revoke outstanding permits (fail closed)."""
        return self.event_type in POSTURE_EVENTS

    def to_public_dict(self) -> dict[str, object]:
        return {"event_type": self.event_type, "subject_hash": self.subject_hash,
                "severity_bucket": self.severity_bucket}


def apply_posture_event(
    revocations: RevocationStore, event: PostureEvent, *, passport_id: str = "",
) -> RevocationStore:
    """Fold a posture event into the revocation store (revoke the affected passport)."""
    if event.invalidates() and passport_id:
        return revocations.with_passport(passport_id)
    return revocations
