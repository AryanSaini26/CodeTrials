"""Incident failure-mode classifier v2."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from codetrials.incident.attribution import IncidentAttribution
from codetrials.incident.linkage import IncidentReleaseLinkResult
from codetrials.incident.model import IncidentSignal

FAILURE_CATEGORIES: tuple[str, ...] = (
    "test_gap",
    "validation_gap",
    "missing_monitor",
    "bad_rollback_plan",
    "dependency_runtime_failure",
    "auth_regression",
    "payment_regression",
    "latency_regression",
    "error_rate_regression",
    "data_migration_regression",
    "feature_flag_misconfiguration",
    "configuration_regression",
    "security_regression",
    "agent_outside_scope_change",
    "ai_patch_nonfix",
    "release_gate_gap",
    "observability_gap",
    "unknown",
)

_SIGNAL_TO_FAILURE: dict[str, str] = {
    "payment_failure_rate": "payment_regression",
    "auth_failure_rate": "auth_regression",
    "latency": "latency_regression",
    "error_rate": "error_rate_regression",
}


class IncidentFailureClassificationError(ValueError):
    """Raised when failure classification cannot be built or loaded."""


@dataclass(frozen=True, slots=True)
class IncidentFailureClassification:
    classification_id: str
    incident_id: str
    primary_category: str
    categories: tuple[str, ...]
    confidence: str
    reason_codes: tuple[str, ...]
    evidence_hashes: tuple[str, ...]
    limitations: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "classification_id": self.classification_id,
            "incident_id": self.incident_id,
            "primary_category": self.primary_category,
            "categories": list(self.categories),
            "confidence": self.confidence,
            "reason_codes": list(self.reason_codes),
            "evidence_hashes": list(self.evidence_hashes),
            "limitations": list(self.limitations),
        }


def classify_incident_failure(
    signal: IncidentSignal,
    *,
    linkage: IncidentReleaseLinkResult | None = None,
    attribution: IncidentAttribution | None = None,
) -> IncidentFailureClassification:
    categories: list[str] = []
    reason_codes: list[str] = []
    evidence_hashes: list[str] = []
    if signal.status == "unknown":
        categories.append("unknown")
        reason_codes.append("INCIDENT_STATUS_UNKNOWN")
    for signal_category in signal.signal_categories:
        mapped = _SIGNAL_TO_FAILURE.get(signal_category)
        if mapped is not None and "unknown" not in categories:
            categories.append(mapped)
            reason_codes.append(f"SIGNAL_{signal_category.upper()}")
    if linkage is None:
        reason_codes.append("RELEASE_LINKAGE_MISSING")
    else:
        for candidate in linkage.candidates:
            if "monitor_or_telemetry" in candidate.missing_evidence:
                categories.append("missing_monitor")
                reason_codes.append("MONITOR_EVIDENCE_MISSING")
            if "evidence_complete" in candidate.missing_evidence:
                categories.append("validation_gap")
                categories.append("release_gate_gap")
                reason_codes.append("RELEASE_EVIDENCE_INCOMPLETE")
            evidence_hashes.append(f"sha256:{_hash_json(candidate.to_dict())}")
    if attribution is None:
        reason_codes.append("ATTRIBUTION_MISSING")
    else:
        evidence_hashes.extend(attribution.supporting_evidence_hashes)
        if "AI_CHANGE_EVIDENCE" in attribution.reason_codes:
            reason_codes.append("AI_CHANGE_EVIDENCE_PRESENT")
        if attribution.classification == "insufficient_evidence":
            categories.append("observability_gap")
        if attribution.classification in {"likely", "confirmed_by_fixture"}:
            reason_codes.append("AI_CHANGE_CONTRIBUTION_SUPPORTED")
    if not categories:
        categories.append("unknown")
        reason_codes.append("INSUFFICIENT_FAILURE_SIGNAL")
    categories = list(
        dict.fromkeys(category for category in categories if category in FAILURE_CATEGORIES)
    )
    if not categories:
        categories = ["unknown"]
    primary = _primary_category(categories)
    confidence = _confidence(primary, categories, attribution)
    return IncidentFailureClassification(
        classification_id=f"ctfail_{_hash_json(signal.to_dict())[:16]}",
        incident_id=signal.incident_id,
        primary_category=primary,
        categories=tuple(categories),
        confidence=confidence,
        reason_codes=tuple(dict.fromkeys(reason_codes)),
        evidence_hashes=tuple(dict.fromkeys(evidence_hashes)),
        limitations=(
            "Failure mode is classified from public-safe local evidence only.",
            "Unknown/private telemetry may change the final incident review.",
        ),
    )


def failure_classification_to_json(classification: IncidentFailureClassification) -> str:
    return json.dumps(classification.to_dict(), indent=2, sort_keys=True) + "\n"


def load_failure_classification_file(path: Path) -> IncidentFailureClassification:
    try:
        data: object = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        message = f"failure classification not found: {path}"
        raise IncidentFailureClassificationError(message) from error
    if not isinstance(data, dict):
        raise IncidentFailureClassificationError(f"{path} must contain a JSON object")
    payload = cast(Mapping[str, object], data)
    return IncidentFailureClassification(
        classification_id=str(payload.get("classification_id", "")),
        incident_id=str(payload.get("incident_id", "")),
        primary_category=str(payload.get("primary_category", "unknown")),
        categories=tuple(_strings(payload, "categories")),
        confidence=str(payload.get("confidence", "low")),
        reason_codes=tuple(_strings(payload, "reason_codes")),
        evidence_hashes=tuple(_strings(payload, "evidence_hashes")),
        limitations=tuple(_strings(payload, "limitations")),
    )


def explain_failure_classification(classification: IncidentFailureClassification) -> str:
    return (
        "# Incident failure classification\n\n"
        f"Incident: {classification.incident_id}\n"
        f"Primary category: {classification.primary_category}\n"
        f"Confidence: {classification.confidence}\n"
        f"Categories: {', '.join(classification.categories)}\n"
        f"Reason codes: {', '.join(classification.reason_codes) or 'none'}\n"
    )


def _primary_category(categories: list[str]) -> str:
    priority = (
        "payment_regression",
        "auth_regression",
        "security_regression",
        "validation_gap",
        "missing_monitor",
        "latency_regression",
        "error_rate_regression",
        "release_gate_gap",
        "observability_gap",
        "unknown",
    )
    for category in priority:
        if category in categories:
            return category
    return categories[0]


def _confidence(
    primary: str,
    categories: list[str],
    attribution: IncidentAttribution | None,
) -> str:
    if primary == "unknown":
        return "low"
    if attribution is not None and attribution.confidence in {"high", "confirmed_by_fixture"}:
        return "high"
    if len(categories) >= 2:
        return "medium"
    return "medium"


def _strings(payload: Mapping[str, object], key: str) -> list[str]:
    value = payload.get(key)
    if isinstance(value, list):
        return [str(item) for item in cast(list[object], value)]
    if isinstance(value, str):
        return [value]
    return []


def _hash_json(payload: object) -> str:
    import hashlib

    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
