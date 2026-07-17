"""Receiver ingestion, deduplication, ordering, and journal (v4.4, Trials 030-034).

The enterprise receiver ingests SETs (from push, poll, fixture, or replay), verifies them
independently (reusing the SET verifier and the v4.3 replay ledger for ``jti`` dedup), handles
ordering and stale/superseded events, and appends every event and decision to a source-free,
hash-chained journal. Duplicate, stale, reordered, or conflicting events **can never restore access
accidentally** — access only ever narrows unless a strictly newer, verified event says otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import cast

from codetrials.exchange.common import hash_obj
from codetrials.exchange.replay import ReplayLedger
from codetrials.exchange.signing import SigningProvider
from codetrials.signals.set import token as set_token


@dataclass(frozen=True, slots=True)
class ReceivedEvent:
    ok: bool
    reason_codes: tuple[str, ...]
    event: dict[str, object] = field(default_factory=dict[str, object])
    jti: str = ""
    effective_at: str = ""

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "verified": self.ok,
            "reason_codes": list(self.reason_codes),
            "event_type": self.event.get("event_type", ""),
            "jti": self.jti,
            "effective_at": self.effective_at,
            "label": "local_demo",
        }


def ingest(
    token: object,
    provider: SigningProvider,
    *,
    audience: str,
    issuer: str,
    now_epoch: int,
    supported_events: tuple[str, ...] = (),
    replay_ledger: ReplayLedger | None = None,
) -> ReceivedEvent:
    """Verify and ingest one SET. Fails closed; verification failure is never an allow."""
    result = set_token.verify_set(
        token, provider, audience=audience, issuer=issuer, now_epoch=now_epoch,
        supported_events=supported_events, replay_ledger=replay_ledger)
    jti = str(result.claims.get("jti", "")) if result.claims else ""
    effective = str(result.event.get("effective_at", "")) if result.event else ""
    return ReceivedEvent(result.ok, result.reason_codes, result.event, jti, effective)


def ingest_batch(
    tokens: list[object],
    provider: SigningProvider,
    *,
    audience: str,
    issuer: str,
    now_epoch: int,
    supported_events: tuple[str, ...] = (),
    replay_ledger: ReplayLedger | None = None,
) -> list[ReceivedEvent]:
    """Ingest a batch of SETs (each independently verified; dedup shared across the batch)."""
    ledger = replay_ledger if replay_ledger is not None else ReplayLedger()
    return [
        ingest(token, provider, audience=audience, issuer=issuer, now_epoch=now_epoch,
               supported_events=supported_events, replay_ledger=ledger)
        for token in tokens
    ]


def is_superseded(candidate_effective: str, current_effective: str) -> bool:
    """Whether a candidate event is stale relative to the current state (older effective time)."""
    return bool(current_effective) and candidate_effective <= current_effective


# --- Receiver journal (append-only, hash-chained) ---------------------------


@dataclass(frozen=True, slots=True)
class JournalEntry:
    index: int
    entry_hash: str
    previous_hash: str
    kind: str  # event | decision
    payload_hash: str

    def to_public_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "entry_hash": self.entry_hash,
            "previous_hash": self.previous_hash,
            "kind": self.kind,
            "payload_hash": self.payload_hash,
        }


def append_journal(
    entries: list[JournalEntry], *, kind: str, payload: object,
) -> list[JournalEntry]:
    """Append a source-free hash-chained entry (event or decision) to the journal."""
    previous_hash = entries[-1].entry_hash if entries else "genesis"
    index = len(entries)
    payload_hash = "sha256:" + hash_obj(payload)
    entry_hash = "sha256:" + hash_obj({
        "index": index, "previous": previous_hash, "kind": kind, "payload": payload_hash})
    return [*entries, JournalEntry(index, entry_hash, previous_hash, kind, payload_hash)]


def verify_journal(entries: list[dict[str, object]]) -> tuple[bool, list[str]]:
    """Verify the journal chain is intact (any tampering breaks the chain)."""
    errors: list[str] = []
    previous_hash = "genesis"
    for i, raw in enumerate(entries):
        index = raw.get("index")
        if index != i:
            errors.append(f"entry {i} index mismatch")
        if str(raw.get("previous_hash", "")) != previous_hash:
            errors.append(f"entry {i} broken chain")
        recomputed = "sha256:" + hash_obj({
            "index": i, "previous": previous_hash, "kind": raw.get("kind"),
            "payload": raw.get("payload_hash")})
        if recomputed != str(raw.get("entry_hash", "")):
            errors.append(f"entry {i} tampered")
        previous_hash = str(raw.get("entry_hash", ""))
    return (not errors, errors)


def journal_public(entries: list[JournalEntry]) -> list[dict[str, object]]:
    return [e.to_public_dict() for e in entries]


def parse_journal(payload: object) -> list[dict[str, object]]:
    if isinstance(payload, list):
        return [cast("dict[str, object]", e) for e in cast("list[object]", payload)
                if isinstance(e, dict)]
    return []
