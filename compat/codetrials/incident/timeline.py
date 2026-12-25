"""Public-safe incident timeline builder."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.incident.linkage import IncidentReleaseLinkResult
from codetrials.incident.model import IncidentSignal
from codetrials.risk.secrets import scan_and_redact


class IncidentTimelineError(ValueError):
    """Raised when an incident timeline cannot be built or loaded."""


@dataclass(frozen=True, slots=True)
class IncidentTimelineEvent:
    event_id: str
    timestamp: str
    category: str
    source: str
    public_safe_summary: str
    artifact_hash: str

    def to_dict(self) -> dict[str, object]:
        return {
            "event_id": self.event_id,
            "timestamp": self.timestamp,
            "category": self.category,
            "source": self.source,
            "public_safe_summary": self.public_safe_summary,
            "artifact_hash": self.artifact_hash,
        }


@dataclass(frozen=True, slots=True)
class IncidentTimeline:
    incident_id: str
    schema_version: str
    events: tuple[IncidentTimelineEvent, ...]
    explanation: str

    def to_dict(self) -> dict[str, object]:
        return {
            "incident_id": self.incident_id,
            "schema_version": self.schema_version,
            "events": [event.to_dict() for event in self.events],
            "explanation": self.explanation,
        }


def build_timeline(
    signal: IncidentSignal,
    *,
    linked_release: IncidentReleaseLinkResult | None = None,
    incident_artifact: Path | None = None,
    linked_release_artifact: Path | None = None,
) -> IncidentTimeline:
    incident_hash = _artifact_hash(incident_artifact)
    events = [
        _event(
            signal.incident_id,
            "incident_started",
            signal.started_at,
            "incident",
            "incident_fixture",
            f"Incident started: {signal.public_safe_summary}",
            incident_hash,
        ),
        _event(
            signal.incident_id,
            "incident_detected",
            signal.detected_at,
            "monitor",
            "incident_fixture",
            f"Incident detected with {', '.join(signal.signal_categories)} signals.",
            incident_hash,
        ),
    ]
    if signal.resolved_at is not None:
        events.append(
            _event(
                signal.incident_id,
                "incident_resolved",
                signal.resolved_at,
                "recovery",
                "incident_fixture",
                "Incident signal marked resolved.",
                incident_hash,
            )
        )
    if linked_release is not None and linked_release.linked_release_id is not None:
        events.append(
            _event(
                signal.incident_id,
                "release_linked",
                signal.started_at,
                "release",
                "release_assurance",
                f"Incident linked to release {linked_release.linked_release_id}.",
                _artifact_hash(linked_release_artifact),
            )
        )
    sorted_events = tuple(
        sorted(events, key=lambda event: (_parse_sort_time(event.timestamp), event.event_id))
    )
    return IncidentTimeline(
        incident_id=signal.incident_id,
        schema_version="1.0",
        events=sorted_events,
        explanation=explain_timeline(signal.incident_id, sorted_events),
    )


def timeline_to_json(timeline: IncidentTimeline) -> str:
    return json.dumps(timeline.to_dict(), indent=2, sort_keys=True) + "\n"


def load_timeline_file(path: Path) -> IncidentTimeline:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentTimelineError(f"incident timeline not found: {path}") from error
    if not isinstance(data, dict):
        raise IncidentTimelineError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    events_raw = payload.get("events", [])
    events: list[IncidentTimelineEvent] = []
    if isinstance(events_raw, list):
        for item in cast(list[object], events_raw):
            if isinstance(item, dict):
                record = cast(Mapping[str, object], item)
                events.append(
                    IncidentTimelineEvent(
                        event_id=str(record.get("event_id", "")),
                        timestamp=str(record.get("timestamp", "")),
                        category=str(record.get("category", "")),
                        source=str(record.get("source", "")),
                        public_safe_summary=str(record.get("public_safe_summary", "")),
                        artifact_hash=str(record.get("artifact_hash", "")),
                    )
                )
    return IncidentTimeline(
        incident_id=str(payload.get("incident_id", "")),
        schema_version=str(payload.get("schema_version", "1.0")),
        events=tuple(events),
        explanation=str(payload.get("explanation", "")),
    )


def explain_timeline(incident_id: str, events: tuple[IncidentTimelineEvent, ...]) -> str:
    lines = [
        "# Incident timeline",
        "",
        f"Incident: {incident_id}",
        f"Events: {len(events)}",
    ]
    if not events:
        lines.append("No timeline events were available.")
    for event in events:
        lines.append(
            f"- {event.timestamp} · {event.category}/{event.source}: "
            f"{event.public_safe_summary}"
        )
    return "\n".join(lines) + "\n"


def _event(
    incident_id: str,
    suffix: str,
    timestamp: str,
    category: str,
    source: str,
    summary: str,
    artifact_hash: str,
) -> IncidentTimelineEvent:
    event_id = f"ctevt_{_sha(f'{incident_id}:{suffix}:{timestamp}')[:16]}"
    sanitized = scan_and_redact(summary, f"incident.timeline.{suffix}").text
    return IncidentTimelineEvent(
        event_id=event_id,
        timestamp=timestamp,
        category=category,
        source=source,
        public_safe_summary=sanitized,
        artifact_hash=artifact_hash,
    )


def _artifact_hash(path: Path | None) -> str:
    if path is None or not path.is_file():
        return ""
    return f"sha256:{hashlib.sha256(path.read_bytes()).hexdigest()}"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parse_sort_time(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return datetime.max.replace(tzinfo=UTC)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed
