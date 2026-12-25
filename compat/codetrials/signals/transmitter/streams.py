"""Shared-Signals stream lifecycle and subject management (v4.4, Trials 015-016).

A stream is a receiver-scoped subscription restricted to the *intersection* of mutually supported
event types and an explicit subject set. Streams are source-free (stream hash, receiver reference,
event-type categories, subject hashes, status). Lifecycle is create → pause/resume → update →
delete, and every transition fails closed on an unknown status.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import cast

from codetrials.exchange.common import hash_obj
from codetrials.signals.events.registry import is_known_event
from codetrials.signals.privacy import assert_signal_public_artifact

STREAM_SCHEMA_VERSION = "1.0"
STREAM_STATES: frozenset[str] = frozenset({"enabled", "paused", "disabled"})


@dataclass(frozen=True, slots=True)
class Stream:
    stream_id: str
    receiver_reference: str
    event_types: tuple[str, ...]
    subjects: tuple[str, ...] = ()
    status: str = "enabled"
    delivery_method: str = "push"

    def stream_hash(self) -> str:
        return hash_obj({
            "stream_id": self.stream_id, "receiver": self.receiver_reference,
            "event_types": sorted(self.event_types), "subjects": sorted(self.subjects)})

    def to_public_dict(self) -> dict[str, object]:
        return {
            "schema_version": STREAM_SCHEMA_VERSION,
            "stream_id": self.stream_id,
            "receiver_reference": self.receiver_reference,
            "event_types": sorted(self.event_types),
            "subjects": sorted(self.subjects),
            "status": self.status,
            "delivery_method": self.delivery_method,
            "stream_hash": self.stream_hash(),
            "label": "local_demo",
        }

    def supports(self, event_type: str) -> bool:
        return self.status == "enabled" and event_type in self.event_types

    def has_subject(self, subject_hash: str) -> bool:
        # An empty subject set means the stream is scoped to all subjects the receiver may see.
        return not self.subjects or subject_hash in self.subjects


@dataclass(frozen=True, slots=True)
class StreamResult:
    stream: Stream | None
    reason_codes: tuple[str, ...] = field(default_factory=tuple)

    @property
    def ok(self) -> bool:
        return self.stream is not None and not self.reason_codes


def create_stream(
    *, stream_id: str, receiver_reference: str, requested_event_types: tuple[str, ...],
    transmitter_supported: tuple[str, ...], delivery_method: str = "push",
    subjects: tuple[str, ...] = (),
) -> StreamResult:
    """Create a stream restricted to the intersection of requested and supported events."""
    known = tuple(e for e in requested_event_types if is_known_event(e))
    mutual = tuple(sorted(set(known) & set(transmitter_supported)))
    if not mutual:
        return StreamResult(None, ("SIGNAL_EVENT_UNSUPPORTED",))
    stream = Stream(
        stream_id=stream_id, receiver_reference=receiver_reference, event_types=mutual,
        subjects=subjects, status="enabled", delivery_method=delivery_method)
    assert_signal_public_artifact(stream.to_public_dict(), source="stream.json")
    return StreamResult(stream)


def set_status(stream: Stream, status: str) -> StreamResult:
    if status not in STREAM_STATES:
        return StreamResult(None, ("SIGNAL_EVENT_MALFORMED",))
    return StreamResult(replace(stream, status=status))


def pause(stream: Stream) -> StreamResult:
    return set_status(stream, "paused")


def resume(stream: Stream) -> StreamResult:
    return set_status(stream, "enabled")


def add_subject(stream: Stream, subject_hash: str) -> Stream:
    return replace(stream, subjects=tuple(sorted({*stream.subjects, subject_hash})))


def remove_subject(stream: Stream, subject_hash: str) -> Stream:
    return replace(stream, subjects=tuple(s for s in stream.subjects if s != subject_hash))


def verify_stream(payload: object) -> tuple[bool, list[str]]:
    """Validate a stored stream artifact (hash intact, known events, valid status)."""
    errors: list[str] = []
    if not isinstance(payload, dict):
        return (False, ["stream is not a mapping"])
    data = cast("dict[str, object]", payload)
    stream = parse_stream(data)
    if stream.stream_hash() != str(data.get("stream_hash", "")):
        errors.append("stream hash mismatch")
    if stream.status not in STREAM_STATES:
        errors.append(f"unknown status: {stream.status}")
    if not stream.event_types:
        errors.append("stream has no event types")
    for event in stream.event_types:
        if not is_known_event(event):
            errors.append(f"unknown event type: {event}")
    return (not errors, errors)


def parse_stream(payload: object) -> Stream:
    data = cast("dict[str, object]", payload) if isinstance(payload, dict) else {}
    return Stream(
        stream_id=str(data.get("stream_id", "")),
        receiver_reference=str(data.get("receiver_reference", "")),
        event_types=_str_tuple(data.get("event_types")),
        subjects=_str_tuple(data.get("subjects")),
        status=str(data.get("status", "enabled")),
        delivery_method=str(data.get("delivery_method", "push")),
    )


def _str_tuple(value: object) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(v) for v in cast("list[object]", value))
    return ()
