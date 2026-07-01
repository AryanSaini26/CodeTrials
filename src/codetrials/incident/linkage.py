"""Incident-to-release linkage scoring."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from codetrials.incident.model import IncidentSignal


class IncidentLinkageError(ValueError):
    """Raised when release linkage cannot be computed."""


@dataclass(frozen=True, slots=True)
class IncidentReleaseCandidate:
    release_id: str
    rank: int
    score: int
    decision: str
    evidence_signals: tuple[str, ...]
    missing_evidence: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "release_id": self.release_id,
            "rank": self.rank,
            "score": self.score,
            "decision": self.decision,
            "evidence_signals": list(self.evidence_signals),
            "missing_evidence": list(self.missing_evidence),
        }


@dataclass(frozen=True, slots=True)
class IncidentReleaseLinkResult:
    incident_id: str
    status: str
    linked_release_id: str | None
    candidates: tuple[IncidentReleaseCandidate, ...]
    explanation: str

    def to_dict(self) -> dict[str, object]:
        return {
            "incident_id": self.incident_id,
            "status": self.status,
            "linked_release_id": self.linked_release_id,
            "candidates": [candidate.to_dict() for candidate in self.candidates],
            "explanation": self.explanation,
        }


def link_release_file(
    signal: IncidentSignal,
    path: Path,
    *,
    history: bool = False,
) -> IncidentReleaseLinkResult:
    if not path.is_file():
        raise IncidentLinkageError(f"no such release evidence file: {path}")
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise IncidentLinkageError(f"{path} is not valid JSON: {error}") from error
    if not isinstance(data, dict):
        raise IncidentLinkageError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    releases = _release_records(payload, history=history)
    if not releases:
        raise IncidentLinkageError("release evidence contains no candidate releases")
    return link_release_records(signal, releases)


def link_release_records(
    signal: IncidentSignal,
    releases: Iterable[Mapping[str, object]],
) -> IncidentReleaseLinkResult:
    scored = [_score_release(signal, release, index) for index, release in enumerate(releases)]
    ranked = sorted(scored, key=lambda candidate: (-candidate.score, candidate.release_id))
    candidates = tuple(
        IncidentReleaseCandidate(
            release_id=candidate.release_id,
            rank=index + 1,
            score=candidate.score,
            decision=candidate.decision,
            evidence_signals=candidate.evidence_signals,
            missing_evidence=candidate.missing_evidence,
        )
        for index, candidate in enumerate(ranked)
    )
    linked = next((candidate for candidate in candidates if candidate.decision == "linked"), None)
    if linked is not None:
        status = "linked"
        linked_release_id = linked.release_id
    elif candidates and all(
        candidate.decision == "insufficient_evidence" for candidate in candidates
    ):
        status = "insufficient_evidence"
        linked_release_id = None
    else:
        status = "not_linked"
        linked_release_id = None
    return IncidentReleaseLinkResult(
        incident_id=signal.incident_id,
        status=status,
        linked_release_id=linked_release_id,
        candidates=candidates,
        explanation=explain_linkage(signal.incident_id, status, linked_release_id, candidates),
    )


def linkage_result_to_json(result: IncidentReleaseLinkResult) -> str:
    return json.dumps(result.to_dict(), indent=2, sort_keys=True) + "\n"


def load_linkage_result_file(path: Path) -> IncidentReleaseLinkResult:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentLinkageError(f"release linkage not found: {path}") from error
    if not isinstance(data, dict):
        raise IncidentLinkageError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    candidates_raw = payload.get("candidates", [])
    candidates: list[IncidentReleaseCandidate] = []
    if isinstance(candidates_raw, list):
        for item in cast(list[object], candidates_raw):
            if isinstance(item, dict):
                record = cast(Mapping[str, object], item)
                candidates.append(
                    IncidentReleaseCandidate(
                        release_id=str(record.get("release_id", "")),
                        rank=_int_value(record, "rank"),
                        score=_int_value(record, "score"),
                        decision=str(record.get("decision", "")),
                        evidence_signals=tuple(_strings(record, "evidence_signals")),
                        missing_evidence=tuple(_strings(record, "missing_evidence")),
                    )
                )
    linked = payload.get("linked_release_id")
    return IncidentReleaseLinkResult(
        incident_id=str(payload.get("incident_id", "")),
        status=str(payload.get("status", "not_linked")),
        linked_release_id=linked if isinstance(linked, str) and linked else None,
        candidates=tuple(candidates),
        explanation=str(payload.get("explanation", "")),
    )


def explain_linkage(
    incident_id: str,
    status: str,
    linked_release_id: str | None,
    candidates: tuple[IncidentReleaseCandidate, ...],
) -> str:
    lines = [
        "# Incident release linkage",
        "",
        f"Incident: {incident_id}",
        f"Status: {status}",
    ]
    if linked_release_id is not None:
        lines.append(f"Linked release: {linked_release_id}")
    if not candidates:
        lines.append("No candidate releases were available.")
    for candidate in candidates:
        signals = ", ".join(candidate.evidence_signals) or "none"
        missing = ", ".join(candidate.missing_evidence) or "none"
        lines.append(
            f"- #{candidate.rank} {candidate.release_id}: {candidate.decision} "
            f"(score {candidate.score}; signals: {signals}; missing: {missing})"
        )
    return "\n".join(lines) + "\n"


def _int_value(payload: Mapping[str, object], key: str) -> int:
    value = payload.get(key)
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return 0


def _release_records(payload: Mapping[str, object], *, history: bool) -> list[Mapping[str, object]]:
    raw_releases = payload.get("releases")
    if history or isinstance(raw_releases, list):
        records: list[Mapping[str, object]] = []
        if isinstance(raw_releases, list):
            for item in cast(list[object], raw_releases):
                if isinstance(item, dict):
                    records.append(cast(Mapping[str, object], item))
        return records
    return [payload]


def _score_release(
    signal: IncidentSignal,
    release: Mapping[str, object],
    index: int,
) -> IncidentReleaseCandidate:
    release_id = _release_id(release, index)
    evidence_signals: list[str] = []
    missing: list[str] = []
    score = 0

    time_score = _time_score(signal, release)
    if time_score > 0:
        score += time_score
        evidence_signals.append("release_time_window")
    else:
        missing.append("release_time_window")

    services = _release_services(release)
    incident_services = set(signal.affected_service_categories)
    if services and incident_services.intersection(services):
        score += 30
        evidence_signals.append("service_or_blast_radius_match")
    elif services:
        evidence_signals.append("service_evidence_present")
    else:
        missing.append("service_or_blast_radius")

    monitors = _release_monitors(release)
    incident_signals = set(signal.signal_categories)
    if monitors and incident_signals.intersection(monitors):
        score += 20
        evidence_signals.append("monitor_or_telemetry_match")
    elif monitors:
        evidence_signals.append("monitor_evidence_present")
    else:
        missing.append("monitor_or_telemetry")

    if _ai_change(release):
        score += 10
        evidence_signals.append("ai_generated_change")
    else:
        missing.append("ai_change_evidence")

    outcome = str(release.get("outcome", release.get("release_outcome", ""))).lower()
    if outcome in {"degraded", "unsafe", "release_outcome_degraded", "release_outcome_unsafe"}:
        score += 10
        evidence_signals.append("post_release_outcome")

    if _evidence_complete(release):
        score += 5
        evidence_signals.append("evidence_complete")
    else:
        missing.append("evidence_complete")

    decision = _candidate_decision(score, missing)
    return IncidentReleaseCandidate(
        release_id=release_id,
        rank=0,
        score=score,
        decision=decision,
        evidence_signals=tuple(evidence_signals),
        missing_evidence=tuple(missing),
    )


def _candidate_decision(score: int, missing: list[str]) -> str:
    essential_missing = {"release_time_window", "service_or_blast_radius", "monitor_or_telemetry"}
    if len(essential_missing.intersection(missing)) >= 2 or "evidence_complete" in missing:
        return "insufficient_evidence"
    if score >= 55:
        return "linked"
    return "not_linked"


def _release_id(release: Mapping[str, object], index: int) -> str:
    for key in ("release_candidate_id", "release_id", "attestation_id", "id"):
        value = release.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return f"release_{index + 1}"


def _time_score(signal: IncidentSignal, release: Mapping[str, object]) -> int:
    release_time = _release_time(release)
    if release_time is None:
        return 0
    incident_time = _parse_time(signal.started_at) or _parse_time(signal.detected_at)
    if incident_time is None:
        return 0
    delta = (incident_time - release_time).total_seconds()
    if 0 <= delta <= 6 * 60 * 60:
        return 35
    if 0 <= delta <= 24 * 60 * 60:
        return 20
    return 0


def _release_time(release: Mapping[str, object]) -> datetime | None:
    for key in ("released_at", "deployed_at", "created_at", "started_at", "completed_at"):
        value = release.get(key)
        if isinstance(value, str):
            parsed = _parse_time(value)
            if parsed is not None:
                return parsed
    return None


def _parse_time(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _release_services(release: Mapping[str, object]) -> set[str]:
    values = set(_strings(release, "service_categories"))
    values.update(_strings(release, "changed_service_categories"))
    values.update(_strings(release, "sensitive_domains"))
    values.update(_strings(release, "routes_touched"))
    values.update(_strings(release, "affected_service_categories"))
    for key in ("service", "owner_category"):
        value = release.get(key)
        if isinstance(value, str):
            values.add(value)
    pr = release.get("pr")
    if isinstance(pr, dict):
        pr_map = cast(Mapping[str, object], pr)
        values.update(_strings(pr_map, "routes_touched"))
        values.update(_strings(pr_map, "sensitive_domains"))
    return {value.lower() for value in values if value}


def _release_monitors(release: Mapping[str, object]) -> set[str]:
    values = set(_strings(release, "monitor_categories"))
    values.update(_strings(release, "required_monitors"))
    values.update(_strings(release, "telemetry_categories"))
    values.update(_strings(release, "signal_categories"))
    monitor_pack = release.get("monitor_pack")
    if isinstance(monitor_pack, dict):
        values.update(_strings(cast(Mapping[str, object], monitor_pack), "monitors"))
    return {value.lower() for value in values if value}


def _strings(payload: Mapping[str, object], key: str) -> list[str]:
    value = payload.get(key)
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in cast(list[object], value) if str(item)]
    return []


def _ai_change(release: Mapping[str, object]) -> bool:
    change_type = str(release.get("change_type", "")).lower()
    agent_category = str(release.get("agent_category", "")).lower()
    pr = release.get("pr")
    if isinstance(pr, dict):
        pr_map = cast(Mapping[str, object], pr)
        change_type = change_type or str(pr_map.get("change_type", "")).lower()
        agent_category = agent_category or str(pr_map.get("agent_category", "")).lower()
    return "ai" in change_type or bool(agent_category)


def _evidence_complete(release: Mapping[str, object]) -> bool:
    value = release.get("evidence_complete")
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() == "true"
    evidence = release.get("evidence")
    return isinstance(evidence, dict)
