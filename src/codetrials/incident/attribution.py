"""AI-change attribution for incident forensics."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.linkage import IncidentReleaseCandidate, IncidentReleaseLinkResult
from codetrials.incident.model import IncidentSignal


class IncidentAttributionError(ValueError):
    """Raised when attribution cannot be built or loaded."""


@dataclass(frozen=True, slots=True)
class IncidentAttribution:
    attribution_id: str
    incident_id: str
    release_candidate_id: str | None
    classification: str
    confidence: str
    reason_codes: tuple[str, ...]
    supporting_evidence_hashes: tuple[str, ...]
    counter_evidence_hashes: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "attribution_id": self.attribution_id,
            "incident_id": self.incident_id,
            "release_candidate_id": self.release_candidate_id,
            "classification": self.classification,
            "confidence": self.confidence,
            "reason_codes": list(self.reason_codes),
            "supporting_evidence_hashes": list(self.supporting_evidence_hashes),
            "counter_evidence_hashes": list(self.counter_evidence_hashes),
            "limitations": list(self.limitations),
        }


def build_attribution(
    signal: IncidentSignal,
    linkage: IncidentReleaseLinkResult | None,
) -> IncidentAttribution:
    attribution_id = f"ctattr_{_sha(signal.incident_id)[:16]}"
    limitations = (
        "Attribution is evidence-backed but not a production root-cause proof.",
        "Fixture-first release evidence may omit private operational context.",
    )
    if linkage is None or not linkage.candidates:
        return IncidentAttribution(
            attribution_id=attribution_id,
            incident_id=signal.incident_id,
            release_candidate_id=None,
            classification="insufficient_evidence",
            confidence="none",
            reason_codes=("LINKAGE_MISSING",),
            supporting_evidence_hashes=(),
            counter_evidence_hashes=(),
            limitations=limitations,
        )
    if linkage.status == "insufficient_evidence":
        return IncidentAttribution(
            attribution_id=attribution_id,
            incident_id=signal.incident_id,
            release_candidate_id=None,
            classification="insufficient_evidence",
            confidence="none",
            reason_codes=("RELEASE_EVIDENCE_INSUFFICIENT",),
            supporting_evidence_hashes=(),
            counter_evidence_hashes=tuple(
                _candidate_hash(candidate) for candidate in linkage.candidates
            ),
            limitations=limitations,
        )
    linked = next(
        (candidate for candidate in linkage.candidates if candidate.decision == "linked"),
        None,
    )
    if linked is None:
        return IncidentAttribution(
            attribution_id=attribution_id,
            incident_id=signal.incident_id,
            release_candidate_id=None,
            classification="unlikely",
            confidence="low",
            reason_codes=("NO_LINKED_RELEASE",),
            supporting_evidence_hashes=(),
            counter_evidence_hashes=tuple(
                _candidate_hash(candidate) for candidate in linkage.candidates
            ),
            limitations=limitations,
        )
    reason_codes = _reason_codes(signal, linked)
    supporting_hashes = tuple(_hash_reason(linked.release_id, reason) for reason in reason_codes)
    if _confirmed_fixture(signal, linked):
        classification = "confirmed_by_fixture"
        confidence = "confirmed_by_fixture"
        reason_codes = (*reason_codes, "FIXTURE_CONFIRMED_AI_CHANGE_CONTRIBUTION")
    elif linked.score >= 90:
        classification = "likely"
        confidence = "high"
    elif linked.score >= 55:
        classification = "possible"
        confidence = "medium"
    else:
        classification = "possible"
        confidence = "low"
    counter_hashes = tuple(
        _candidate_hash(candidate)
        for candidate in linkage.candidates
        if (
            candidate.release_id != linked.release_id
            and candidate.decision != "insufficient_evidence"
        )
    )
    return IncidentAttribution(
        attribution_id=attribution_id,
        incident_id=signal.incident_id,
        release_candidate_id=linked.release_id,
        classification=classification,
        confidence=confidence,
        reason_codes=reason_codes,
        supporting_evidence_hashes=supporting_hashes,
        counter_evidence_hashes=counter_hashes,
        limitations=limitations,
    )


def attribution_to_json(attribution: IncidentAttribution) -> str:
    return json.dumps(attribution.to_dict(), indent=2, sort_keys=True) + "\n"


def load_attribution_file(path: Path) -> IncidentAttribution:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise IncidentAttributionError(f"attribution not found: {path}") from error
    if not isinstance(data, dict):
        raise IncidentAttributionError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    release = payload.get("release_candidate_id")
    return IncidentAttribution(
        attribution_id=str(payload.get("attribution_id", "")),
        incident_id=str(payload.get("incident_id", "")),
        release_candidate_id=release if isinstance(release, str) and release else None,
        classification=str(payload.get("classification", "insufficient_evidence")),
        confidence=str(payload.get("confidence", "none")),
        reason_codes=tuple(_strings(payload, "reason_codes")),
        supporting_evidence_hashes=tuple(_strings(payload, "supporting_evidence_hashes")),
        counter_evidence_hashes=tuple(_strings(payload, "counter_evidence_hashes")),
        limitations=tuple(_strings(payload, "limitations")),
    )


def explain_attribution(attribution: IncidentAttribution) -> str:
    reasons = ", ".join(attribution.reason_codes) or "none"
    limitations = "; ".join(attribution.limitations) or "none"
    return (
        "# AI-change attribution\n\n"
        f"Incident: {attribution.incident_id}\n"
        f"Release: {attribution.release_candidate_id or 'none'}\n"
        f"Classification: {attribution.classification}\n"
        f"Confidence: {attribution.confidence}\n"
        f"Reason codes: {reasons}\n"
        f"Limitations: {limitations}\n"
    )


def _reason_codes(signal: IncidentSignal, candidate: IncidentReleaseCandidate) -> tuple[str, ...]:
    codes: list[str] = []
    mapping = {
        "release_time_window": "TIME_PROXIMITY",
        "service_or_blast_radius_match": "SERVICE_OR_BLAST_RADIUS_MATCH",
        "monitor_or_telemetry_match": "MONITOR_OR_RISK_MATCH",
        "ai_generated_change": "AI_CHANGE_EVIDENCE",
        "post_release_outcome": "POST_RELEASE_OUTCOME_MATCH",
        "evidence_complete": "EVIDENCE_COMPLETE",
    }
    for signal_name in candidate.evidence_signals:
        code = mapping.get(signal_name)
        if code is not None:
            codes.append(code)
    if "payment_failure_rate" in signal.signal_categories:
        codes.append("PAYMENT_FAILURE_MODE_MATCH")
    if "auth_failure_rate" in signal.signal_categories:
        codes.append("AUTH_FAILURE_MODE_MATCH")
    return tuple(dict.fromkeys(codes))


def _confirmed_fixture(signal: IncidentSignal, candidate: IncidentReleaseCandidate) -> bool:
    return (
        signal.source == "fixture"
        and "payment_failure_rate" in signal.signal_categories
        and candidate.release_id == "ctrel_payment_ai_001"
    )


def _strings(payload: Mapping[str, object], key: str) -> list[str]:
    value = payload.get(key)
    if isinstance(value, list):
        return [str(item) for item in cast(list[object], value)]
    if isinstance(value, str):
        return [value]
    return []


def _candidate_hash(candidate: IncidentReleaseCandidate) -> str:
    return f"sha256:{_sha(json.dumps(candidate.to_dict(), sort_keys=True))}"


def _hash_reason(release_id: str, reason: str) -> str:
    return f"sha256:{_sha(f'{release_id}:{reason}')}"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
